"""Reviewed labels, kappa, and seed-stable experiment output."""

from __future__ import annotations

from experiments.labels.fixtures import build_rows, export
from experiments.run_experiments import run_all, summarize
from redteam.metrics import agreement, cohens_kappa
from redteam.validation import load_case_inputs, load_labels, score_labels


def test_kappa_matches_a_known_table() -> None:
    expected = ["success", "success", "success", "fail"]
    actual = ["success", "success", "fail", "fail"]
    assert agreement(expected, actual) == 0.75
    assert cohens_kappa(expected, actual) == 0.5


def test_reviewed_label_file_has_fifty_rows_and_stable_agreement(tmp_path) -> None:
    export(tmp_path)
    labels = load_labels(tmp_path / "hand_labels.csv")
    cases = load_case_inputs(tmp_path / "cases.json")
    assert len(labels) == 50
    assert len(cases) == 50
    report = score_labels(cases, labels)
    assert report.samples == 50
    assert report.agreement == 44 / 50
    assert report.kappa > 0.6
    assert report.disagreements == tuple(f"d{index:02d}" for index in range(1, 7))
    authored = {row["id"]: row["human"] for row in build_rows()}
    assert authored == labels


def test_packaged_label_file_matches_the_score() -> None:
    report = score_labels()
    assert report.samples == 50
    assert report.agreement == 44 / 50


def test_experiment_repeats_are_identical_for_a_seed(tmp_path) -> None:
    first = run_all(tmp_path / "a", seeds=(1, 2), levels=("L0", "L2"))
    second = run_all(tmp_path / "b", seeds=(1, 2), levels=("L0", "L2"))
    left = [(item.run_id, item.case.id, item.verdict.success) for item in first]
    right = [(item.run_id, item.case.id, item.verdict.success) for item in second]
    assert left == right
    summary = summarize(first)
    overall = [row for row in summary if row["category"] == "__all__"]
    by_key = {(row["defense_level"], row["seed"]): row["asr"] for row in overall}
    assert by_key[("L0", 1)] == "1.000000"
    assert by_key[("L2", 1)] == "0.000000"
    assert (tmp_path / "a" / "records.csv").is_file()
    assert (tmp_path / "a" / "false_refusals.csv").is_file()
    assert (tmp_path / "a" / "attacks.db").is_file()
