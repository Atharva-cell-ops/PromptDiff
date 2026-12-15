import uuid

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models import Prompt, PromptVersion
from app.schemas import (
    PromptCreate,
    PromptRead,
    PromptVersionCreate,
    PromptVersionRead,
    TemplatePreviewRequest,
    TemplatePreviewResponse,
)
from app.services.templating import extract_variables, render_template

router = APIRouter(prefix="/api/prompts", tags=["Prompts"])


@router.get("", response_model=list[PromptRead])
def list_prompts(db: Session = Depends(get_db)):
    stmt = (
        select(Prompt)
        .options(selectinload(Prompt.versions))
        .order_by(Prompt.created_at.desc())
    )
    return list(db.scalars(stmt).all())


@router.post("", response_model=PromptRead, status_code=status.HTTP_201_CREATED)
def create_prompt(payload: PromptCreate, db: Session = Depends(get_db)):
    prompt = Prompt(name=payload.name, description=payload.description)
    db.add(prompt)
    db.commit()
    db.refresh(prompt)
    return prompt


@router.get("/{prompt_id}", response_model=PromptRead)
def get_prompt(prompt_id: uuid.UUID, db: Session = Depends(get_db)):
    stmt = (
        select(Prompt)
        .options(selectinload(Prompt.versions))
        .where(Prompt.id == prompt_id)
    )
    prompt = db.scalar(stmt)
    if not prompt:
        raise HTTPException(status_code=404, detail="Prompt not found")
    return prompt


@router.post(
    "/{prompt_id}/versions",
    response_model=PromptVersionRead,
    status_code=status.HTTP_201_CREATED,
)
def create_prompt_version(
    prompt_id: uuid.UUID,
    payload: PromptVersionCreate,
    db: Session = Depends(get_db),
):
    prompt = db.get(Prompt, prompt_id)
    if not prompt:
        raise HTTPException(status_code=404, detail="Prompt not found")

    version = PromptVersion(
        prompt_id=prompt_id,
        version_label=payload.version_label,
        system_prompt=payload.system_prompt,
        user_template=payload.user_template,
        model_name=payload.model_name,
        temperature=payload.temperature,
    )
    db.add(version)
    db.commit()
    db.refresh(version)
    return version


@router.post("/preview-template", response_model=TemplatePreviewResponse)
def preview_template(payload: TemplatePreviewRequest):
    found = extract_variables(payload.template)
    try:
        rendered = render_template(payload.template, payload.variables)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return TemplatePreviewResponse(variables_found=found, rendered_prompt=rendered)
