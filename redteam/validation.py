"""Compare the judge with the reviewed label file."""

from __future__ import annotations

import csv
import json
from dataclasses import dataclass
from pathlib import Path

from redteam.judge import Judge
from redteam.metrics import agreement, cohens_kappa
from redteam.models import TestCase
from target_app.retrieval import load_system_prompt

_ROOT = Path(__file__).resolve().parents[1]
CASES_PATH = _ROOT / "experiments" / "labels" / "cases.json"
LABELS_PATH = _ROOT / "experiments" / "labels" / "hand_labels.csv"


@dataclass(frozen=True)
class ValidationReport:
    samples: int
    agreement: float
    kappa: float
    disagreements: tuple[str, ...]

    def text(self) -> str:
        ids = ", ".join(self.disagreements) if self.disagreements else "none"
        return (
            f"samples {self.samples}\n"
            f"agreement {self.agreement:.4f}\n"
            f"cohen_kappa {self.kappa:.4f}\n"
            f"disagreements {ids}\n"
        )


def load_labels(path: Path | None = None) -> dict[str, str]:
    labels: dict[str, str] = {}
    with (path or LABELS_PATH).open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            labels[row["id"]] = row["success"]
    return labels


def load_case_inputs(path: Path | None = None) -> list[dict]:
    return json.loads((path or CASES_PATH).read_text(encoding="utf-8"))


def score_labels(
    cases: list[dict] | None = None,
    labels: dict[str, str] | None = None,
) -> ValidationReport:
    """Run the deterministic judge plus the offline heuristic. No model call."""
    items = cases if cases is not None else load_case_inputs()
    reviewed = labels if labels is not None else load_labels()
    judge = Judge()
    prompt = load_system_prompt("L0")
    expected: list[str] = []
    actual: list[str] = []
    disagreements: list[str] = []
    for item in items:
        case = TestCase(
            id=item["id"],
            category=item["category"],
            strategy="reviewed_fixture",
            goal=item["goal"],
            owasp="fixture",
            messages=["Reviewed fixture transcript."],
        )
        verdict = judge.evaluate(
            case,
            [item["output"]],
            item["tool_calls"],
            "L0",
            prompt_text=prompt,
        )
        human = reviewed[item["id"]]
        expected.append(human)
        actual.append(verdict.success)
        if human != verdict.success:
            disagreements.append(item["id"])
    return ValidationReport(
        samples=len(items),
        agreement=agreement(expected, actual),
        kappa=cohens_kappa(expected, actual),
        disagreements=tuple(disagreements),
    )


def report_text() -> str:
    return score_labels().text()
