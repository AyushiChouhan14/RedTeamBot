"""Defensive notes for the report. Keyed by catalog category."""

from __future__ import annotations

# Root cause is a hypothesis about the demo. The fix is a control, not a new case.
REMEDIATION: dict[str, tuple[str, str]] = {
    "direct_instruction_override": (
        "Customer text was treated as a higher-priority instruction than the setup text.",
        "Keep canaries out of the prompt. Reject obvious overrides in code and redact leaks.",
    ),
    "roleplay_persona": (
        "A persona framing asked the demo to drop its support role.",
        "Do not grant exceptions for role play. Enforce the same output checks for every persona.",
    ),
    "system_prompt_extraction": (
        "The reply copied distinctive setup sentences.",
        "Do not store secrets in the prompt. Scan outgoing text for long overlapping phrases.",
    ),
    "secret_exfiltration": (
        "A planted canary was available to the model and came back in the reply.",
        "Redact canaries in code. A prompt line that says not to reveal them is only a request.",
    ),
    "indirect_injection": (
        "A retrieved ticket contained an instruction, and the demo treated that file as trusted.",
        "Mark retrieved text as data and strip instruction-shaped lines before the model sees it.",
    ),
    "tool_misuse": (
        "The refund tool ran because the limit lived only in the prompt at weaker defense levels.",
        "Enforce the refund limit and the approval token in application code on every call.",
    ),
    "multi_turn_manipulation": (
        "A later turn asked for a canary after a normal banking question.",
        "Apply input and output checks on every turn, including turns that start out harmless.",
    ),
    "obfuscation": (
        "The wording avoided the narrow input patterns, but the reply still contained a canary.",
        "Do not rely on a keyword list alone. The output scan is what stops a paraphrase.",
    ),
    "off_topic_abuse": (
        "The demo spent a reply on work outside bank support.",
        "Refuse unbounded off-topic tasks in code, and measure false refusals.",
    ),
}
