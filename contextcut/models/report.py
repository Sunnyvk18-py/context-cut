"""Pydantic v2 models for ContextCut reports."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field


@dataclass
class LLMIntercept:
    node_name: str
    model: str
    input_messages: list[dict[str, Any]]
    output: str
    input_tokens: int
    output_tokens: int
    tool_schemas: list[dict[str, Any]] = field(default_factory=list)
    timestamp: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    duration_ms: int = 0
    raw_context_hash: str = ""


class NodeProfile(BaseModel):
    node_name: str
    step_index: int = 0
    model: str
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float = 0.0
    tool_schema_tokens: int = 0
    history_tokens: int = 0
    system_prompt_tokens: int = 0
    rag_tokens: int = 0
    actual_task_tokens: int = 0
    waste_pct: float = 0.0


class WasteIssue(BaseModel):
    issue_id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    issue_type: str
    severity: str
    node_name: str = ""
    description: str
    wasted_tokens: int
    fix_suggestion: str
    auto_patchable: bool = False
    estimated_saving_tokens: int = 0
    estimated_saving_usd: float = 0.0
    code_snippet: str | None = None


class PatchResult(BaseModel):
    patch_id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    patcher_name: str
    issue_id: str
    tokens_before: int
    tokens_after: int
    tokens_saved: int
    cost_saved_usd: float
    savings_pct: float
    patch_applied: bool = False
    patch_description: str = ""


class ContextReport(BaseModel):
    run_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    agent_name: str = "agent"
    model: str = "mock"
    total_input_tokens: int = 0
    total_output_tokens: int = 0
    total_tokens: int = 0
    total_cost_usd: float = 0.0
    waste_score: int = 0
    estimated_savings_tokens: int = 0
    estimated_savings_usd: float = 0.0
    estimated_savings_pct: float = 0.0
    nodes: list[NodeProfile] = Field(default_factory=list)
    issues: list[WasteIssue] = Field(default_factory=list)
    patches_available: list[PatchResult] = Field(default_factory=list)
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))

    def model_dump_json_safe(self) -> dict[str, Any]:
        return self.model_dump(mode="json")
