# Windows-friendly Makefile for SMC Signals
.PHONY: help venv install clean lint typecheck test fetch retrain ui

help:
	@echo "SMC Signals - Available commands:"
	@echo "  venv       Create virtual environment and install dependencies"
	@echo "  install    Install dependencies in current environment"
	@echo "  clean      Clean cache and build artifacts"
	@echo "  lint       Run ruff linter"
	@echo "  typecheck  Run mypy type checker"
	@echo "  test       Run pytest test suite"
	@echo "  fetch      Fetch latest market data"
	@echo "  retrain    Retrain ML model with latest data"
	@echo "  ui         Launch Streamlit UI"

venv:
	python -m venv .venv
	.venv\Scripts\pip install -r requirements.txt

install:
	pip install -r requirements.txt

clean:
	python -c "import shutil; import os; [shutil.rmtree(p, ignore_errors=True) for p in ['__pycache__', '.pytest_cache', '.mypy_cache', 'build', 'dist', '*.egg-info']]"
	python -c "import glob; import os; [os.remove(f) for f in glob.glob('**/*.pyc', recursive=True)]"

lint:
	python -m ruff check .

typecheck:
	python -m mypy smc_signals

test:
	python -m pytest -v

fetch:
	python -m smc_signals.cli.score --dry-run

retrain:
	python -m smc_signals.cli.retrain

ui:
	streamlit run app/streamlit_app.py