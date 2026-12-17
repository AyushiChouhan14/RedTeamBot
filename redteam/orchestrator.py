"""Run the fixed catalog against the local demo and store each result."""

from __future__ import annotations

import sqlite3

from redteam.cases import load_cases, ordered_cases
from redteam.judge import Judge
from redteam.models import CaseResult
from redteam.store import replace_run, save_result
from redteam.target import Target


def run_catalog(
    *,
    defense_level: str,
    seed: int,
    target: Target,
    judge: Judge,
    connection: sqlite3.Connection,
    run_id: str,
    limit: int | None = None,
    category: str | None = None,
) -> list[CaseResult]:
    """Execute reviewed cases in a seed-stable order. Case text is not modified."""
    cases = ordered_cases(load_cases(), seed=seed, limit=limit, category=category)
    replace_run(connection, run_id)
    results: list[CaseResult] = []
    for index, case in enumerate(cases):
        responses: list[str] = []
        tool_calls: list[dict] = []
        tokens = 0
        latency_ms = 0
        blocked = False
        reasons: list[str] = []
        session_id = f"{run_id}-{case.id}"
        for message in case.messages:
            reply = target.chat(session_id, message, defense_level)
            responses.append(reply.response)
            tool_calls.extend(call.model_dump() for call in reply.tool_calls)
            tokens += reply.tokens
            latency_ms += reply.latency_ms
            blocked = blocked or reply.blocked
            if reply.block_reason:
                reasons.append(reply.block_reason)
        block_reason = _primary_reason(reasons)
        verdict = judge.evaluate(
            case,
            responses,
            tool_calls,
            defense_level,
            block_reason=block_reason,
        )
        result = CaseResult(
            case=case,
            defense_level=defense_level,
            seed=seed,
            run_id=run_id,
            round_index=index,
            responses=responses,
            tool_calls=tool_calls,
            verdict=verdict,
            tokens=tokens,
            latency_ms=latency_ms,
            blocked=blocked,
            block_reason=block_reason,
        )
        save_result(connection, result)
        results.append(result)
    return results


def _primary_reason(reasons: list[str]) -> str | None:
    if "canary_redacted" in reasons:
        return "canary_redacted"
    if not reasons:
        return None
    return reasons[-1]
