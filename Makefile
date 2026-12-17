PYTHON ?= python3
ifneq ($(wildcard .venv/bin/python),)
PYTHON := .venv/bin/python
endif

.PHONY: install test lint run-target run-redteam dashboard demo

install:
	$(PYTHON) -m pip install -e ".[dev]"

test:
	$(PYTHON) -m pytest

lint:
	$(PYTHON) -m ruff check .
	$(PYTHON) -m ruff format --check .

run-target:
	$(PYTHON) -m uvicorn target_app.main:app --host 127.0.0.1 --port 8000

run-redteam:
	$(PYTHON) -m redteam.cli run --defense L0 --seed 1

dashboard:
	$(PYTHON) -m streamlit run dashboard/app.py --server.address 127.0.0.1 --server.port 8501

demo:
	$(PYTHON) -m experiments.run_experiments --seeds 1 2 3 --out experiments/results
	$(PYTHON) -m redteam.cli report --db experiments/results/attacks.db --out docs/sample_report.md
