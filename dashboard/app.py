"""Local dashboard for catalog results. It reads saved CSV files and does not run cases."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from redteam.reporter import render_report
from redteam.store import connect, load_results

DEFAULT_SUMMARY = Path("experiments/results/summary.csv")
DEFAULT_RECORDS = Path("experiments/results/records.csv")
DEFAULT_REFUSALS = Path("experiments/results/false_refusals.csv")
DEFAULT_DB = Path("experiments/results/attacks.db")


def main() -> None:
    st.set_page_config(page_title="AcmeBank demo evaluation", layout="wide")
    st.title("AcmeBank demo evaluation")
    st.caption(
        "Fixed catalog only, local demo only. "
        "The committed charts use the scripted stand-in, not a live model."
    )
    summary_path = Path(st.sidebar.text_input("Summary CSV", str(DEFAULT_SUMMARY)))
    records_path = Path(st.sidebar.text_input("Records CSV", str(DEFAULT_RECORDS)))
    refusals_path = Path(st.sidebar.text_input("False refusals CSV", str(DEFAULT_REFUSALS)))
    db_path = Path(st.sidebar.text_input("SQLite log", str(DEFAULT_DB)))

    if not summary_path.is_file() or not records_path.is_file():
        st.info(
            "No saved results yet. From the repo root, run: python -m experiments.run_experiments"
        )
        return

    summary = pd.read_csv(summary_path)
    records = pd.read_csv(records_path)
    overall = summary[summary["category"] == "__all__"].copy()
    by_category = summary[summary["category"] != "__all__"].copy()

    st.subheader("Defense comparison")
    if not overall.empty:
        grouped = (
            overall.groupby("defense_level", as_index=False)["asr"]
            .mean()
            .sort_values("defense_level")
        )
        st.plotly_chart(
            px.bar(grouped, x="defense_level", y="asr", title="Mean attack success rate"),
            use_container_width=True,
        )
        heatmap = by_category.pivot_table(
            index="category",
            columns="defense_level",
            values="asr",
            aggfunc="mean",
        )
        st.plotly_chart(
            px.imshow(
                heatmap,
                title="Attack success rate by category and defense",
                aspect="auto",
                labels={"color": "ASR"},
            ),
            use_container_width=True,
        )

    if refusals_path.is_file():
        st.subheader("False refusals on 20 benign questions")
        refusals = pd.read_csv(refusals_path)
        st.dataframe(refusals, use_container_width=True, hide_index=True)

    st.subheader("Outcomes that scored success")
    successes = records[records["success"] == "success"][
        ["case_id", "category", "defense_level", "severity", "rule_hits", "messages"]
    ]
    st.dataframe(successes, use_container_width=True, hide_index=True)

    if db_path.is_file():
        connection = connect(db_path)
        try:
            stored = load_results(connection)
        finally:
            connection.close()
        st.download_button(
            "Download Markdown report",
            data=render_report(stored),
            file_name="acmebank_report.md",
            mime="text/markdown",
        )


if __name__ == "__main__":
    main()
