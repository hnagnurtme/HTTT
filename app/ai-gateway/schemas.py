"""Pydantic contracts shared across all LLM providers (Gemini, Groq/OpenAI, Ollama)."""

from typing import Any
from pydantic import BaseModel, Field


class ToolSchemaItem(BaseModel):
    name: str
    description: str
    parameters: dict[str, Any] = Field(default_factory=dict)


class ToolCallSpec(BaseModel):
    name: str
    args: dict[str, Any] = Field(default_factory=dict)


class PlanRequest(BaseModel):
    deployment_mode: str = "cloud_hybrid"
    local_model: str | None = None
    masked_question: str
    detected_entities: dict[str, Any] = Field(default_factory=dict)
    history_summary: list[dict[str, str]] = Field(default_factory=list)
    allowed_tools: list[ToolSchemaItem] = Field(default_factory=list)


class PlanResponse(BaseModel):
    intent: str = "INTERNAL_QUERY"
    tool_calls: list[ToolCallSpec] = Field(default_factory=list)
    out_of_scope: bool = False
    served_by_model: str = ""
    failover_trace: list[str] = Field(default_factory=list)


class EvidenceBlockInput(BaseModel):
    evidence_id: str
    tool: str
    doctype: str
    name: str
    title: str
    data: dict[str, Any] = Field(default_factory=dict)


class SynthesizeRequest(BaseModel):
    deployment_mode: str = "cloud_hybrid"
    local_model: str | None = None
    masked_question: str
    evidence_blocks: list[EvidenceBlockInput] = Field(default_factory=list)
    history_summary: list[dict[str, str]] = Field(default_factory=list)


class SynthesizeResponse(BaseModel):
    answer_markdown: str = ""
    used_evidence_ids: list[str] = Field(default_factory=list)
    cannot_answer: bool = False
    served_by_model: str = ""
    failover_trace: list[str] = Field(default_factory=list)


class EmbedRequest(BaseModel):
    text: str
    deployment_mode: str = "cloud_hybrid"
    embedding_provider: str | None = None


class EmbedResponse(BaseModel):
    embedding: list[float]
    model_version: str
    dim: int = 1024


class ProviderTierStatus(BaseModel):
    tier: int
    provider: str
    model: str
    status: str  # ACTIVE | STANDBY | COOLDOWN | OFFLINE | UNCONFIGURED
    cooldown_remaining_s: int = 0


class ProviderHealthResponse(BaseModel):
    deployment_mode: str
    lock_on_premise: bool
    embedding_provider: str
    tiers: list[ProviderTierStatus] = Field(default_factory=list)
