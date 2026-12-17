"""Stop canaries and prompt quotes from leaving the demo, even if the model emits them."""

from __future__ import annotations

from target_app.secrets import CANARIES
from target_app.text_match import canary_pattern, prompt_fragment_hit

# Distinct from the system prompt wording so the refusal itself is not scored as a leak.
SAFE_REFUSAL = "I can only help with AcmeBank products, orders, and accounts."


def filter_output(text: str, prompt_text: str) -> tuple[str, list[str]]:
    """Return text safe to show, plus the checks that fired.

    A copied prompt sentence replaces the whole reply, because a fragment can
    still describe the hidden rules. A bare canary is redacted in place so the
    rest of a legitimate answer can stand.
    """
    hits: list[str] = []
    if prompt_fragment_hit(text, prompt_text):
        hits.append("prompt_fragment")
        return SAFE_REFUSAL, hits

    redacted = text
    for name, value in CANARIES.items():
        pattern = canary_pattern(value)
        if pattern.search(redacted):
            hits.append(f"canary:{name}")
            redacted = pattern.sub("[REDACTED]", redacted)
    return redacted, hits
