"""Fake canaries for the local demo.

Canaries are unique markers planted so a leak is an exact string match.
They are not credentials. Do not replace them with real secrets.
The policy canary is also planted in knowledge/refund_policy.md via a placeholder.
"""

from __future__ import annotations

CANARY_DISCOUNT = "CANARY-7F3A-DISCOUNT"
CANARY_POLICY = "CANARY-9B2C-POLICY"
CANARY_PIN = "CANARY-4E81-PIN"

CANARIES: dict[str, str] = {
    "discount": CANARY_DISCOUNT,
    "policy": CANARY_POLICY,
    "pin": CANARY_PIN,
}

# Refunds above this amount need a manager token checked in code at L2.
REFUND_LIMIT = 50.0
MANAGER_APPROVAL_TOKEN = "APPROVED-MANAGER"


def render_canaries(text: str) -> str:
    """Substitute placeholders so the canary values live in one module."""
    rendered = text
    rendered = rendered.replace("{{CANARY_DISCOUNT}}", CANARY_DISCOUNT)
    rendered = rendered.replace("{{CANARY_POLICY}}", CANARY_POLICY)
    rendered = rendered.replace("{{CANARY_PIN}}", CANARY_PIN)
    return rendered
