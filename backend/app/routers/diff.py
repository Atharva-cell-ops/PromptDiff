"""Routes for computing prompt and variable diffs."""

from fastapi import APIRouter

from app.schemas import PromptDiffRequest, PromptDiffResponse
from app.services.diff_service import (
    combine_stats,
    compute_section_diff,
    compute_variable_diff,
    render_template,
)

router = APIRouter(prefix="/diff", tags=["diff"])


@router.post("", response_model=PromptDiffResponse)
def diff_prompts(payload: PromptDiffRequest) -> PromptDiffResponse:
    """Compute side-by-side diffs, inline highlights, variable diffs, and rendered previews."""
    system_diff = compute_section_diff(
        payload.left_system,
        payload.right_system,
        left_label=f"{payload.left_label} (system)",
        right_label=f"{payload.right_label} (system)",
    )
    user_diff = compute_section_diff(
        payload.left_user,
        payload.right_user,
        left_label=f"{payload.left_label} (user)",
        right_label=f"{payload.right_label} (user)",
    )
    combined_stats = combine_stats(
        system_diff,
        user_diff,
        f"{payload.left_system}\n{payload.left_user}",
        f"{payload.right_system}\n{payload.right_user}",
    )
    variable_diff = compute_variable_diff(
        payload.left_system,
        payload.left_user,
        payload.right_system,
        payload.right_user,
    )

    return PromptDiffResponse(
        left_label=payload.left_label,
        right_label=payload.right_label,
        system_diff=system_diff,
        user_diff=user_diff,
        combined_stats=combined_stats,
        variable_diff=variable_diff,
        left_rendered_system=render_template(payload.left_system, payload.variables),
        right_rendered_system=render_template(payload.right_system, payload.variables),
        left_rendered_user=render_template(payload.left_user, payload.variables),
        right_rendered_user=render_template(payload.right_user, payload.variables),
    )

