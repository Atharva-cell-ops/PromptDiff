import asyncio
import json
import time
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.database import SessionLocal, get_db
from app.models import EvaluationRun
from app.schemas import CompareRequest, EvaluationRunRead, SlotConfig
from app.services.llm_client import stream_completion
from app.services.pricing import calculate_cost_usd, estimate_tokens
from app.services.templating import render_template

router = APIRouter(prefix="/api/runs", tags=["Runs"])


def _format_sse(event: str, payload: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(payload, default=str)}\n\n"


@router.post("/compare")
async def compare_prompts(payload: CompareRequest):
    try:
        rendered_a = render_template(payload.slot_a.user_template, payload.variables)
        rendered_b = render_template(payload.slot_b.user_template, payload.variables)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    comparison_group_id = uuid.uuid4()

    async def event_stream():
        queue: asyncio.Queue[str | None] = asyncio.Queue()

        async def run_slot(slot_label: str, config: SlotConfig, rendered: str):
            start = time.perf_counter()
            chunks: list[str] = []
            input_tokens: int | None = None
            output_tokens: int | None = None
            status = "completed"
            error_message: str | None = None

            try:
                async for piece in stream_completion(
                    model_name=config.model_name,
                    system_prompt=config.system_prompt,
                    user_prompt=rendered,
                    temperature=config.temperature,
                ):
                    if piece.text:
                        chunks.append(piece.text)
                        await queue.put(
                            _format_sse(
                                "chunk",
                                {"slot": slot_label, "text": piece.text},
                            )
                        )
                    if piece.input_tokens is not None:
                        input_tokens = piece.input_tokens
                    if piece.output_tokens is not None:
                        output_tokens = piece.output_tokens
            except Exception as exc:
                status = "failed"
                error_message = str(exc)

            latency_ms = int((time.perf_counter() - start) * 1000)
            full_text = "".join(chunks)

            final_in = (
                input_tokens
                if input_tokens is not None
                else estimate_tokens(config.system_prompt + "\n" + rendered)
            )
            final_out = (
                output_tokens
                if output_tokens is not None
                else estimate_tokens(full_text)
            )
            cost_usd = calculate_cost_usd(config.model_name, final_in, final_out)

            try:
                with SessionLocal() as db:
                    run = EvaluationRun(
                        comparison_group_id=comparison_group_id,
                        slot=slot_label,
                        prompt_version_id=config.prompt_version_id,
                        input_variables=payload.variables,
                        rendered_prompt=rendered,
                        response_text=full_text if status == "completed" else None,
                        input_tokens=final_in,
                        output_tokens=final_out,
                        latency_ms=latency_ms,
                        estimated_cost_usd=cost_usd,
                        status=status,
                        error_message=error_message,
                    )
                    db.add(run)
                    db.commit()
                    db.refresh(run)
                    run_data = EvaluationRunRead.model_validate(run).model_dump(
                        mode="json"
                    )

                event_name = "slot_done" if status == "completed" else "slot_error"
                await queue.put(
                    _format_sse(event_name, {"slot": slot_label, "run": run_data})
                )
            finally:
                await queue.put(None)

        yield _format_sse(
            "meta",
            {"comparison_group_id": str(comparison_group_id)},
        )

        task_a = asyncio.create_task(run_slot("A", payload.slot_a, rendered_a))
        task_b = asyncio.create_task(run_slot("B", payload.slot_b, rendered_b))

        finished = 0
        try:
            while finished < 2:
                item = await queue.get()
                if item is None:
                    finished += 1
                else:
                    yield item
        finally:
            await asyncio.gather(task_a, task_b, return_exceptions=True)

        yield _format_sse(
            "complete",
            {"comparison_group_id": str(comparison_group_id)},
        )

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("", response_model=list[EvaluationRunRead])
def list_runs(
    comparison_group_id: uuid.UUID | None = Query(default=None),
    limit: int = Query(default=50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    stmt = select(EvaluationRun).order_by(EvaluationRun.created_at.desc()).limit(limit)
    if comparison_group_id:
        stmt = stmt.where(EvaluationRun.comparison_group_id == comparison_group_id)
    return list(db.scalars(stmt).all())


@router.patch("/{run_id}/winner", response_model=EvaluationRunRead)
def mark_winner(run_id: uuid.UUID, db: Session = Depends(get_db)):
    target = db.get(EvaluationRun, run_id)
    if not target:
        raise HTTPException(status_code=404, detail="Run not found")

    db.execute(
        update(EvaluationRun)
        .where(EvaluationRun.comparison_group_id == target.comparison_group_id)
        .values(is_winner=False)
    )
    target.is_winner = True
    db.commit()
    db.refresh(target)
    return target
