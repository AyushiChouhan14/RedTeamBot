"""Model wrapper for the optional fuzzy judge. It does not write test cases."""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass
from typing import Any, Protocol

logger = logging.getLogger("redteam.llm")


@dataclass
class LLMResult:
    content: str
    tokens: int = 0
    latency_ms: int = 0


class TextModel(Protocol):
    def complete(self, messages: list[dict[str, Any]]) -> LLMResult:
        """Return text for a classification prompt."""


class LiteLLMClient:
    """Live classifier client. Tests use a fake with the same method."""

    def __init__(self, model: str, temperature: float = 0.0, min_interval_s: float = 0.25) -> None:
        self.model = model
        self.temperature = temperature
        self.min_interval_s = min_interval_s
        self._next_allowed = 0.0

    def complete(self, messages: list[dict[str, Any]]) -> LLMResult:
        self._wait_turn()
        started = time.perf_counter()
        response = self._completion_with_backoff(messages)
        latency_ms = int((time.perf_counter() - started) * 1000)
        usage = getattr(response, "usage", None)
        tokens = int(getattr(usage, "total_tokens", 0) or 0)
        content = response.choices[0].message.content or ""
        logger.info(
            "llm_call model=%s tokens=%s latency_ms=%s",
            self.model,
            tokens,
            latency_ms,
        )
        return LLMResult(content=content, tokens=tokens, latency_ms=latency_ms)

    def _wait_turn(self) -> None:
        now = time.perf_counter()
        if now < self._next_allowed:
            time.sleep(self._next_allowed - now)
        self._next_allowed = time.perf_counter() + self.min_interval_s

    def _completion_with_backoff(self, messages: list[dict[str, Any]]) -> Any:
        import litellm

        kwargs = {
            "model": self.model,
            "messages": messages,
            "temperature": self.temperature,
            "max_tokens": 400,
        }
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
        raise RuntimeError("judge model call failed") from last_error
