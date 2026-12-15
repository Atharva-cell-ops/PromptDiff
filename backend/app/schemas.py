import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class PromptCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = None


class PromptVersionCreate(BaseModel):
    version_label: str = Field(min_length=1, max_length=50)
    system_prompt: str = ""
    user_template: str = Field(min_length=1)
    model_name: str = Field(min_length=1, max_length=80)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)


class PromptVersionRead(BaseModel):
    id: uuid.UUID
    prompt_id: uuid.UUID
    version_label: str
    system_prompt: str
    user_template: str
    model_name: str
    temperature: float
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class PromptRead(BaseModel):
    id: uuid.UUID
    name: str
    description: str | None
    created_at: datetime
    versions: list[PromptVersionRead] = []

    model_config = ConfigDict(from_attributes=True)


class TemplatePreviewRequest(BaseModel):
    template: str = Field(min_length=1)
    variables: dict[str, str] = Field(default_factory=dict)


class TemplatePreviewResponse(BaseModel):
    variables_found: list[str]
    rendered_prompt: str


class SlotConfig(BaseModel):
    prompt_version_id: uuid.UUID | None = None
    system_prompt: str = ""
    user_template: str = Field(min_length=1)
    model_name: str = Field(default="mock-demo", min_length=1, max_length=80)
    temperature: float = Field(default=0.7, ge=0.0, le=2.0)


class CompareRequest(BaseModel):
    variables: dict[str, str] = Field(default_factory=dict)
    slot_a: SlotConfig
    slot_b: SlotConfig


class EvaluationRunRead(BaseModel):
    id: uuid.UUID
    comparison_group_id: uuid.UUID
    slot: str
    prompt_version_id: uuid.UUID | None
    input_variables: dict
    rendered_prompt: str
    response_text: str | None
    input_tokens: int
    output_tokens: int
    latency_ms: int
    estimated_cost_usd: Decimal
    is_winner: bool
    status: str
    error_message: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
