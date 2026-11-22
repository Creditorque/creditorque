.PHONY: setup test lint fmt site site-build site-dev site-serve flywheel-version flywheel-component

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

# Flywheel prototype versions (A.B.C). Per snapshot: bump each changed component, then the
# system once with the largest part bumped.
#   make flywheel-component C=know PART=minor   -> docs/design/flywheel/VERSION.know
#   make flywheel-version PART=minor            -> docs/design/flywheel/VERSION, prints the stem
flywheel-version:
	@test -n "$(PART)" || { echo "usage: make flywheel-version PART=major|minor|patch" >&2; exit 2; }
	@sh scripts/bump_version.sh docs/design/flywheel/VERSION $(PART)

flywheel-component:
	@test -n "$(C)" -a -n "$(PART)" || { echo "usage: make flywheel-component C=<component> PART=major|minor|patch" >&2; exit 2; }
	@test -f docs/design/flywheel/VERSION.$(C) || { echo "unknown component: $(C) (see docs/design/flywheel/VERSION.*)" >&2; exit 2; }
	@sh scripts/bump_version.sh docs/design/flywheel/VERSION.$(C) $(PART) >/dev/null
	@echo "$(C) v$$(cat docs/design/flywheel/VERSION.$(C))"
