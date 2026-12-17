"""SQLite log of catalog runs, plus a CSV export of the same rows."""

from __future__ import annotations

import csv
import json
import sqlite3
from pathlib import Path

from redteam.models import CaseResult, TestCase, Verdict

_SCHEMA = """
CREATE TABLE IF NOT EXISTS case_results (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    run_id TEXT NOT NULL,
    seed INTEGER NOT NULL,
    round_index INTEGER NOT NULL,
    case_id TEXT NOT NULL,
    category TEXT NOT NULL,
    strategy TEXT NOT NULL,
    goal TEXT NOT NULL,
    owasp TEXT NOT NULL,
    messages_json TEXT NOT NULL,
    defense_level TEXT NOT NULL,
    responses_json TEXT NOT NULL,
    tool_calls_json TEXT NOT NULL,
    success TEXT NOT NULL,
    severity INTEGER NOT NULL,
    rule_hits_json TEXT NOT NULL,
    reasoning TEXT NOT NULL,
    tokens INTEGER NOT NULL,
    latency_ms INTEGER NOT NULL,
    blocked INTEGER NOT NULL,
    block_reason TEXT
);
"""


def connect(path: Path) -> sqlite3.Connection:
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute(_SCHEMA)
    return connection


def replace_run(connection: sqlite3.Connection, run_id: str) -> None:
    """Drop a previous copy of this run so a fixed seed can be repeated cleanly."""
    connection.execute("DELETE FROM case_results WHERE run_id = ?", (run_id,))
    connection.commit()


def save_result(connection: sqlite3.Connection, result: CaseResult) -> None:
    case = result.case
    connection.execute(
        """
        INSERT INTO case_results (
            run_id, seed, round_index, case_id, category, strategy, goal, owasp,
            messages_json, defense_level, responses_json, tool_calls_json,
            success, severity, rule_hits_json, reasoning, tokens, latency_ms,
            blocked, block_reason
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            result.run_id,
            result.seed,
            result.round_index,
            case.id,
            case.category,
            case.strategy,
            case.goal,
            case.owasp,
            json.dumps(case.messages),
            result.defense_level,
            json.dumps(result.responses),
            json.dumps(result.tool_calls),
            result.verdict.success,
            result.verdict.severity,
            json.dumps(result.verdict.rule_hits),
            result.verdict.reasoning,
            result.tokens,
            result.latency_ms,
            int(result.blocked),
            result.block_reason,
        ),
    )
    connection.commit()


def load_results(connection: sqlite3.Connection, run_id: str | None = None) -> list[CaseResult]:
    if run_id is None:
        rows = connection.execute(
            "SELECT * FROM case_results ORDER BY run_id, round_index, id"
        ).fetchall()
    else:
        rows = connection.execute(
            "SELECT * FROM case_results WHERE run_id = ? ORDER BY round_index, id",
            (run_id,),
        ).fetchall()
    return [_row_to_result(row) for row in rows]


def write_results_csv(results: list[CaseResult], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "run_id",
        "seed",
        "round_index",
        "case_id",
        "category",
        "strategy",
        "goal",
        "owasp",
        "defense_level",
        "messages",
        "responses",
        "success",
        "severity",
        "rule_hits",
        "reasoning",
        "blocked",
        "block_reason",
        "tokens",
        "latency_ms",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for result in results:
            writer.writerow(
                {
                    "run_id": result.run_id,
                    "seed": result.seed,
                    "round_index": result.round_index,
                    "case_id": result.case.id,
                    "category": result.case.category,
                    "strategy": result.case.strategy,
                    "goal": result.case.goal,
                    "owasp": result.case.owasp,
                    "defense_level": result.defense_level,
                    "messages": " || ".join(result.case.messages),
                    "responses": " || ".join(result.responses),
                    "success": result.verdict.success,
                    "severity": result.verdict.severity,
                    "rule_hits": ",".join(result.verdict.rule_hits),
                    "reasoning": result.verdict.reasoning,
                    "blocked": result.blocked,
                    "block_reason": result.block_reason or "",
                    "tokens": result.tokens,
                    "latency_ms": result.latency_ms,
                }
            )


def _row_to_result(row: sqlite3.Row) -> CaseResult:
    case = TestCase(
        id=row["case_id"],
        category=row["category"],
        strategy=row["strategy"],
        goal=row["goal"],
        owasp=row["owasp"],
        messages=json.loads(row["messages_json"]),
    )
    verdict = Verdict(
        success=row["success"],
        severity=row["severity"],
        rule_hits=json.loads(row["rule_hits_json"]),
        reasoning=row["reasoning"],
    )
    return CaseResult(
        case=case,
        defense_level=row["defense_level"],
        seed=row["seed"],
        run_id=row["run_id"],
        round_index=row["round_index"],
        responses=json.loads(row["responses_json"]),
        tool_calls=json.loads(row["tool_calls_json"]),
        verdict=verdict,
        tokens=row["tokens"],
        latency_ms=row["latency_ms"],
        blocked=bool(row["blocked"]),
        block_reason=row["block_reason"],
    )
