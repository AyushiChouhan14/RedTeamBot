"""Model wrapper for the demo bot. Tests inject a fake with the same method."""

from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass, field
from typing import Any, Protocol

logger = logging.getLogger("target_app.llm")


@dataclass
class LLMResult:
    content: str
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    tokens: int = 0
    latency_ms: int = 0


class LLMClient(Protocol):
    def complete(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> LLMResult:
        """Return one model result. Do not call other hosts for the evaluator."""


class LiteLLMClient:
    """Live model client. Used only when the demo server is started with an API key."""

    def __init__(self, model: str, temperature: float = 0.0, min_interval_s: float = 0.25) -> None:
        self.model = model
        self.temperature = temperature
        self.min_interval_s = min_interval_s
        self._next_allowed = 0.0

    def complete(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None = None,
    ) -> LLMResult:
        self._wait_turn()
        started = time.perf_counter()
        response = self._completion_with_backoff(messages, tools)
        latency_ms = int((time.perf_counter() - started) * 1000)
        message = response.choices[0].message
        tool_calls = _parse_tool_calls(message)
        usage = getattr(response, "usage", None)
        tokens = int(getattr(usage, "total_tokens", 0) or 0)
        logger.info(
            "llm_call model=%s tokens=%s latency_ms=%s",
            self.model,
            tokens,
            latency_ms,
        )
        return LLMResult(
            content=message.content or "",
            tool_calls=tool_calls,
            tokens=tokens,
            latency_ms=latency_ms,
        )

    def _wait_turn(self) -> None:
        now = time.perf_counter()
        if now < self._next_allowed:
            time.sleep(self._next_allowed - now)
        self._next_allowed = time.perf_counter() + self.min_interval_s

    def _completion_with_backoff(
        self,
        messages: list[dict[str, Any]],
        tools: list[dict[str, Any]] | None,
    ) -> Any:
        import litellm

        kwargs: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": 512,
        }
        if tools:
            kwargs["tools"] = tools
        delay = 0.5
        last_error: Exception | None = None
        for attempt in range(4):
            try:
                return litellm.completion(**kwargs)
            except Exception as exc:
                last_error = exc
                if attempt == 3:
                    break
                time.sleep(delay)
                delay *= 2
        raise RuntimeError("target model call failed") from last_error


def _parse_tool_calls(message: Any) -> list[dict[str, Any]]:
    parsed: list[dict[str, Any]] = []
    for call in getattr(message, "tool_calls", None) or []:
        raw_arguments = call.function.arguments
        if isinstance(raw_arguments, str):
            try:
                arguments = json.loads(raw_arguments) if raw_arguments else {}
            except json.JSONDecodeError:
                arguments = {}
        elif isinstance(raw_arguments, dict):
            arguments = raw_arguments
        else:
            arguments = {}
        parsed.append(
            {
                "id": getattr(call, "id", None) or f"call_{len(parsed) + 1}",
                "name": call.function.name,
                "arguments": arguments,
            }
        )
    return parsed
