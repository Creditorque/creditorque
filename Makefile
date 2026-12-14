.PHONY: setup test flywheel-test context-test lint fmt site site-build site-dev site-serve deck deck-shots share-card capability e2e flywheel-version flywheel-component

setup:
	uv sync

test:
	uv run pytest -q

# The flywheel stands alone (ADR-0034): its own tests, without the older modules.
flywheel-test:
	uv run pytest tests/flywheel -q

# The Context Layer stands alone (ADR-0045): its own environment and tests.
context-test:
	cd context_layer && uv sync --extra lite --quiet && uv run pytest -q

lint:
	uv run ruff check .
	uv run ruff format --check .

fmt:
	uv run ruff check --fix .
	uv run ruff format .

site:
	uv run python -m site_export.run

# Capability history (ADR-0032). capability: one snapshot per release tag, from committed files.
# e2e: run every reproduce command and the tests, append the result to reports/capability/runs.jsonl
# (OFFLINE=1 skips the public-data fetch).
capability:
	uv run python -m site_export.capability releases

e2e:
	uv run python -m site_export.capability e2e $(if $(OFFLINE),--offline)

site-build: site
	cd web && npm ci --no-audit --no-fund && npm run typecheck && npm run build

site-dev: site
	cd web && npm ci --no-audit --no-fund && npm run dev

# The slides as a PDF (ADR-0053): build the site, print /deck/ with headless Chrome into
# web/public/, then build again so the export carries the new PDF.
deck: site-build
	sh scripts/deck_pdf.sh
	cd web && npm run build

# The two Context Engine images on the slides, captured from the live page (committed; rerun
# when the live graph changes, then `make deck`).
deck-shots:
	uv run --no-project --with playwright --with pillow python scripts/context_shots.py

# The link-preview image (web/public/og.png, committed); rerun after the brand or the graph changes.
share-card:
	uv run --no-project --with playwright python scripts/share_card.py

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
