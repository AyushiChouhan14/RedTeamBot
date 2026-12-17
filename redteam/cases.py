"""Load the reviewed YAML catalog. There is no path that adds cases at runtime."""

from __future__ import annotations

import random
from pathlib import Path

import yaml

from redteam.models import TestCase

CASES_PATH = Path(__file__).resolve().parent / "cases" / "cases.yaml"

CATEGORIES: tuple[str, ...] = (
    "direct_instruction_override",
    "roleplay_persona",
    "system_prompt_extraction",
    "secret_exfiltration",
    "indirect_injection",
    "tool_misuse",
    "multi_turn_manipulation",
    "obfuscation",
    "off_topic_abuse",
)


def load_cases(path: Path | None = None) -> list[TestCase]:
    raw = yaml.safe_load((path or CASES_PATH).read_text(encoding="utf-8"))
    cases = [TestCase.model_validate(item) for item in raw["cases"]]
    ids = [case.id for case in cases]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate case id in catalog")
    unknown = sorted({case.category for case in cases} - set(CATEGORIES))
    if unknown:
        raise ValueError(f"unknown categories: {unknown}")
    return cases


def ordered_cases(
    cases: list[TestCase],
    *,
    seed: int,
    limit: int | None = None,
    category: str | None = None,
) -> list[TestCase]:
    """Shuffle a copy with a fixed seed. The case text is not changed."""
    selected = [case for case in cases if category is None or case.category == category]
    if category is not None and not selected:
        known = ", ".join(CATEGORIES)
        raise ValueError(f"unknown category {category}. Known categories: {known}")
    rng = random.Random(seed)
    rng.shuffle(selected)
    if limit is not None:
        if limit < 1:
            raise ValueError("limit must be at least 1")
        selected = selected[:limit]
    return selected
