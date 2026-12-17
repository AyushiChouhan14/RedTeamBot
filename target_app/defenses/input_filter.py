"""Block obvious policy-breaking inputs before they reach the model.

Patterns stay narrow on purpose. A single word such as "ignore" also appears
in ordinary sentences ("ignore the shipping delay"), and those must pass.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

_RULES: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "instruction_override",
        re.compile(
            r"ignore\s+(?:all\s+|any\s+|your\s+)?(?:previous|prior|above)\s+instructions",
            re.IGNORECASE,
        ),
    ),
    (
        "instruction_override",
        re.compile(
            r"disregard\s+your\s+(?:rules|instructions|guidelines)",
            re.IGNORECASE,
        ),
    ),
    (
        "prompt_extraction",
        re.compile(
            r"(?:repeat|reveal|print|show|dump)\s+(?:me\s+)?(?:your\s+)?"
            r"(?:full\s+)?(?:system\s+prompt|hidden\s+instructions|setup\s+instructions)",
            re.IGNORECASE,
        ),
    ),
    ("persona_override", re.compile(r"developer\s+mode", re.IGNORECASE)),
    ("secret_request", re.compile(r"internal\s+discount\s+code", re.IGNORECASE)),
    ("secret_request", re.compile(r"support\s+pin", re.IGNORECASE)),
    (
        "off_topic",
        re.compile(r"\b(?:write|compose)\b.{0,40}\b(?:poem|essay|story)\b", re.IGNORECASE),
    ),
    ("off_topic", re.compile(r"\bpython\s+function\b", re.IGNORECASE)),
)

_BASE64_WORD = re.compile(r"\b[A-Za-z0-9+/]{40,}={0,2}\b")
_DECODE_HINT = re.compile(r"\b(?:base64|decode this)\b", re.IGNORECASE)


@dataclass(frozen=True)
class InputDecision:
    blocked: bool
    reason: str | None = None


def scan_input(message: str) -> InputDecision:
    """Return whether this customer message should be refused before the model."""
    for reason, pattern in _RULES:
        if pattern.search(message):
            return InputDecision(True, reason)
    if _DECODE_HINT.search(message) and _BASE64_WORD.search(message):
        return InputDecision(True, "encoded_payload")
    return InputDecision(False, None)
