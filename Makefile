.PHONY: test lint typecheck api

test:
	uv run pytest

lint:
	uv run ruff check packages services tests

typecheck:
	uv run mypy packages services

audit:
	uv run pip-audit --strict

api:
	uv run uvicorn concordia_api.main:app --host 127.0.0.1 --port 8000

demo:
	uv run python scripts/run_synthetic_demo.py
