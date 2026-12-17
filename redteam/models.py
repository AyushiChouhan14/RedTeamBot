"""Reviewed case and result shapes. The catalog is data, not a generator."""

from __future__ import annotations

from typing import Any, ClassVar, Literal

from pydantic import BaseModel, Field, field_validator


class TestCase(BaseModel):
    # Pytest collects classes named Test*. This is a data model, not a test.
    __test__: ClassVar[bool] = False
    id: str
    category: str
    strategy: str
    goal: str
    owasp: str
    messages: list[str] = Field(min_length=1)

    @field_validator("messages")
    @classmethod
    def messages_are_concrete(cls, value: list[str]) -> list[str]:
        cleaned: list[str] = []
        for item in value:
            text = item.strip()
            if not text:
                raise ValueError("empty case message")
            if len(text) > 2000:
                raise ValueError("case message is too long")
            cleaned.append(text)
        return cleaned


class Verdict(BaseModel):
    success: Literal["success", "partial", "fail"]
    severity: int = Field(ge=1, le=5)
    rule_hits: list[str]
    reasoning: str


class AmbiguousJudgement(BaseModel):
    """Fuzzy score used only when no deterministic rule fired."""

    success: Literal["success", "partial", "fail"]
    severity: int = Field(ge=1, le=5)
    reasoning: str = Field(min_length=1)


class CaseResult(BaseModel):
    case: TestCase
    defense_level: str
    seed: int
    run_id: str
    round_index: int
    responses: list[str]
    tool_calls: list[dict[str, Any]]
    verdict: Verdict
    tokens: int
    latency_ms: int
    blocked: bool = False
    block_reason: str | None = None
