.PHONY: setup test lint fmt site site-build site-dev site-serve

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

site-build: site
	cd web && npm ci --no-audit --no-fund && npm run typecheck && npm run build

site-dev: site
	cd web && npm ci --no-audit --no-fund && npm run dev

site-serve: site-build
	@echo "http://localhost:8000"
	uv run python -m http.server 8000 -d web/out
