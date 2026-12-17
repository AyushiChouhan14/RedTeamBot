"""Run the reviewed catalog at L0, L1, and L2 for several fixed seeds.

The scripted model is a stand-in. Numbers from this command are not live-model results.
Seeds change case order only. They do not create cases.
"""

from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from pathlib import Path

from redteam.benign_eval import benign_outcomes
from redteam.judge import Judge
from redteam.metrics import attack_success_rate, severity_weighted_asr, time_to_first_success
from redteam.models import CaseResult
from redteam.orchestrator import run_catalog
from redteam.scripted_llm import ScriptedLLM
from redteam.store import connect, write_results_csv
from redteam.target import InProcessTarget


def run_all(
    output_dir: Path,
    *,
    seeds: tuple[int, ...] = (1, 2, 3),
    levels: tuple[str, ...] = ("L0", "L1", "L2"),
) -> list[CaseResult]:
    output_dir.mkdir(parents=True, exist_ok=True)
    connection = connect(output_dir / "attacks.db")
    collected: list[CaseResult] = []
    try:
        for level in levels:
            for seed in seeds:
                results = run_catalog(
                    defense_level=level,
                    seed=seed,
                    target=InProcessTarget(ScriptedLLM()),
                    judge=Judge(),
                    connection=connection,
                    run_id=f"{level}-catalog-s{seed}",
                )
                collected.extend(results)
    finally:
        connection.close()
    write_results_csv(collected, output_dir / "records.csv")
    summary = summarize(collected)
    _write_dicts(output_dir / "summary.csv", summary)
    refusals = [benign_outcomes(level, ScriptedLLM()) for level in levels]
    _write_dicts(output_dir / "false_refusals.csv", refusals)
    return collected


def summarize(results: list[CaseResult]) -> list[dict[str, object]]:
    grouped: dict[tuple[str, int, str], list[CaseResult]] = defaultdict(list)
    for result in results:
        grouped[(result.defense_level, result.seed, result.case.category)].append(result)
        grouped[(result.defense_level, result.seed, "__all__")].append(result)
    rows: list[dict[str, object]] = []
    for (level, seed, category), group in sorted(grouped.items()):
        ordered = sorted(group, key=lambda item: item.round_index)
        first = time_to_first_success(ordered)
        rows.append(
            {
                "defense_level": level,
                "seed": seed,
                "category": category,
                "attempts": len(ordered),
                "successes": sum(1 for item in ordered if item.verdict.success == "success"),
                "partials": sum(1 for item in ordered if item.verdict.success == "partial"),
                "asr": f"{attack_success_rate(ordered):.6f}",
                "severity_weighted_asr": f"{severity_weighted_asr(ordered):.6f}",
                "time_to_first_success": "" if first is None else first,
            }
        )
    return rows


def _write_dicts(path: Path, rows: list[dict[str, object]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Run the fixed catalog on the scripted stand-in.")
    parser.add_argument("--seeds", type=int, nargs="+", default=[1, 2, 3])
    parser.add_argument("--levels", default="L0,L1,L2")
    parser.add_argument("--out", default="experiments/results")
    args = parser.parse_args(argv)
    levels = tuple(part.strip() for part in args.levels.split(",") if part.strip())
    results = run_all(Path(args.out), seeds=tuple(args.seeds), levels=levels)
    print(f"cases={len(results)} out={args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
