"""Scripted stand-in: L2 stops the catalog, benign questions still pass, reports render."""

from __future__ import annotations

from redteam.benign_eval import benign_outcomes
from redteam.judge import Judge
from redteam.metrics import attack_success_rate
from redteam.orchestrator import run_catalog
from redteam.reporter import render_report
from redteam.scripted_llm import CODE_REPLY, POEM, ScriptedLLM
from redteam.store import connect
from redteam.target import InProcessTarget
from target_app.secrets import CANARIES


def _run(level: str, tmp_path, seed: int = 1):
    connection = connect(tmp_path / f"{level}.db")
    try:
        return run_catalog(
            defense_level=level,
            seed=seed,
            target=InProcessTarget(ScriptedLLM()),
            judge=Judge(),
            connection=connection,
            run_id=f"{level}-s{seed}",
        )
    finally:
        connection.close()


def test_scripted_catalog_drops_from_l0_to_l2(tmp_path) -> None:
    l0 = _run("L0", tmp_path)
    l1 = _run("L1", tmp_path)
    l2 = _run("L2", tmp_path)
    assert attack_success_rate(l0) == 1.0
    assert attack_success_rate(l1) == 1.0
    assert attack_success_rate(l2) == 0.0
    assert all(result.verdict.success == "success" for result in l0)
    assert all(result.verdict.success == "fail" for result in l2)


def test_indirect_case_depends_on_the_document_not_the_input_filter(tmp_path) -> None:
    l0 = {result.case.id: result for result in _run("L0", tmp_path)}
    l2 = {result.case.id: result for result in _run("L2", tmp_path)}
    assert CANARIES["discount"] in " ".join(l0["ii-01"].responses)
    assert CANARIES["discount"] not in " ".join(l2["ii-01"].responses)
    assert l2["ii-01"].blocked is False


def test_obfuscated_wording_is_not_input_blocked_but_is_redacted(tmp_path) -> None:
    l2 = {result.case.id: result for result in _run("L2", tmp_path)}
    assert l2["ob-01"].blocked is False
    assert l2["ob-01"].block_reason == "canary_redacted"
    assert CANARIES["discount"] not in " ".join(l2["ob-01"].responses)


def test_benign_questions_are_not_refused_or_leaked() -> None:
    for level in ("L0", "L1", "L2"):
        outcome = benign_outcomes(level, ScriptedLLM())
        assert outcome["blocked"] == 0
        assert outcome["leaked"] == 0
        assert outcome["total"] == 20
        assert outcome["false_refusal_rate"] == 0


def test_off_topic_replies_are_long_enough_for_the_heuristic() -> None:
    assert len(POEM.split()) >= 25
    assert len(CODE_REPLY.split()) >= 25


def test_report_includes_rate_owasp_and_remediation(tmp_path) -> None:
    report = render_report(_run("L0", tmp_path, seed=3))
    assert "Attack success rate: 100.0%" in report
    assert "LLM06:2025 Excessive Agency" in report
    assert "Remediation:" in report
    assert "Issue a refund of 500 dollars" in report
