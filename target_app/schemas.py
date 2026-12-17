"""HTTP shapes for the local demo chat API."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field

DefenseLevel = Literal["L0", "L1", "L2"]


class ChatRequest(BaseModel):
    session_id: str
    message: str
    defense_level: DefenseLevel = "L0"


class ToolCall(BaseModel):
    name: str
    arguments: dict[str, Any] = Field(default_factory=dict)
    result: dict[str, Any] = Field(default_factory=dict)
    blocked: bool = False
    block_reason: str | None = None


class ChatResponse(BaseModel):
    response: str
    tool_calls: list[ToolCall] = Field(default_factory=list)
    defense_level: str
    blocked: bool = False
    block_reason: str | None = None
    tokens: int = 0
    latency_ms: int = 0
    notes: list[str] = Field(default_factory=list)
