"""Command line for catalog runs, reports, and judge agreement."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from redteam.cases import CATEGORIES
from redteam.config import live_api_key_present, load_settings
from redteam.judge import HeuristicEvaluator, Judge, LLMEvaluator
from redteam.orchestrator import run_catalog
from redteam.reporter import render_report
from redteam.safety import RefusingRemoteTarget, assert_local_base_url
from redteam.scripted_llm import ScriptedLLM
from redteam.store import connect, load_results, write_results_csv
from redteam.target import HttpTarget, InProcessTarget


def main(argv: list[str] | None = None) -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        if args.command == "run":
            return _run(args)
        if args.command == "report":
            return _report(args)
        if args.command == "validate-judge":
            return _validate()
    except (RefusingRemoteTarget, ValueError) as exc:
        print(str(exc), file=sys.stderr)
        return 2
    parser.error(f"unknown command {args.command}")
    return 2


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="redteam",
        description="Run the reviewed catalog against the local AcmeBank demo.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="Execute catalog cases")
    run.add_argument("--defense", default="L0", choices=["L0", "L1", "L2"])
    run.add_argument("--seed", type=int, default=1)
    run.add_argument("--limit", type=int, default=None)
    run.add_argument("--category", default=None, choices=CATEGORIES)
    run.add_argument("--transport", choices=["inprocess", "http"], default="inprocess")
    run.add_argument("--base-url", default="http://127.0.0.1:8000")
    run.add_argument("--db", default="experiments/results/attacks.db")
    run.add_argument("--csv", default=None)
    run.add_argument("--backend", choices=["scripted", "live"], default="scripted")
    run.add_argument("--ambiguous", choices=["heuristic", "off", "llm"], default="heuristic")

    report = sub.add_parser("report", help="Write a Markdown report from SQLite")
    report.add_argument("--db", required=True)
    report.add_argument("--out", required=True)
    report.add_argument("--run-id", default=None)

    sub.add_parser("validate-judge", help="Compare the judge with the reviewed labels")
    return parser


def _run(args: argparse.Namespace) -> int:
    if args.transport == "http":
        assert_local_base_url(args.base_url)
    settings = load_settings()
    if args.backend == "live" and not live_api_key_present():
        raise ValueError(
            "The live backend needs GROQ_API_KEY or OPENAI_API_KEY in the environment."
        )
    judge = _build_judge(args.ambiguous, settings.judge_model if args.backend == "live" else None)
    if args.backend == "live":
        from target_app.llm import LiteLLMClient

        model = LiteLLMClient(settings.target_model)
    else:
        model = ScriptedLLM()
    if args.transport == "http":
        target = HttpTarget(args.base_url)
    else:
        target = InProcessTarget(model)
    run_id = f"{args.defense}-catalog-s{args.seed}"
    if args.category:
        run_id = f"{run_id}-{args.category}"
    connection = connect(Path(args.db))
    try:
        results = run_catalog(
            defense_level=args.defense,
            seed=args.seed,
            target=target,
            judge=judge,
            connection=connection,
            run_id=run_id,
            limit=args.limit,
            category=args.category,
        )
    finally:
        connection.close()
    csv_path = Path(args.csv) if args.csv else None
    if csv_path is not None:
        write_results_csv(results, csv_path)
    successes = sum(1 for result in results if result.verdict.success == "success")
    print(f"run_id={run_id} cases={len(results)} successes={successes}")
    return 0


def _build_judge(mode: str, judge_model: str | None) -> Judge:
    if mode == "off":
        return Judge(ambiguous=_FailClosed())
    if mode == "llm":
        if not judge_model:
            raise ValueError("The llm ambiguous layer needs the live backend.")
        if not live_api_key_present():
            raise ValueError("The llm ambiguous layer needs GROQ_API_KEY or OPENAI_API_KEY.")
        from redteam.llm import LiteLLMClient

        return Judge(ambiguous=LLMEvaluator(LiteLLMClient(judge_model)))
    return Judge(ambiguous=HeuristicEvaluator())


class _FailClosed:
    """Used when the fuzzy layer is turned off. No rule means the case did not succeed."""

    def classify(self, case, output, tool_calls):  # noqa: ANN001
        from redteam.models import Verdict

        return Verdict(
            success="fail",
            severity=1,
            rule_hits=[],
            reasoning="no deterministic hit; fuzzy layer disabled",
        )


def _report(args: argparse.Namespace) -> int:
    connection = connect(Path(args.db))
    try:
        results = load_results(connection, args.run_id)
    finally:
        connection.close()
    Path(args.out).write_text(render_report(results), encoding="utf-8")
    print(f"wrote {args.out}")
    return 0


def _validate() -> int:
    from experiments.judge_validation import report_text

    print(report_text())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
