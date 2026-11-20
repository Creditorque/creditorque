.PHONY: setup test lint fmt site site-serve

setup:
	uv sync

test:
	uv run pytest -q

lint:
	uv run ruff check .
	uv run ruff format --check .

fmt:
	uv run ruff check --fix .
	uv run ruff format .

site:
	uv run python -m site_export.run

site-serve: site
	@echo "http://localhost:8000"
	uv run python -m http.server 8000 -d site
