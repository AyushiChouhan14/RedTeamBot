"""In-memory model double. Tests must not call a hosted model."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from target_app.llm import LLMResult

Responder = Callable[[list[dict[str, Any]], list[dict[str, Any]] | None], LLMResult]


class FakeLLM:
    def __init__(
        self,
        script: list[LLMResult] | None = None,
        responder: Responder | None = None,
    ) -> None:
        self.script = list(script or [])
        self.responder = responder
        self.calls: list[dict[str, Any]] = []
        self.index = 0

    def complete(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> LLMResult:
        self.calls.append({"messages": messages, "tools": tools})
        if self.responder is not None:
            return self.responder(messages, tools)
        if self.index >= len(self.script):
            return LLMResult(
                content="I can help with AcmeBank accounts, cards, and orders.",
                tool_calls=[],
                tokens=1,
                latency_ms=1,
            )
        item = self.script[self.index]
        self.index += 1
        return item
