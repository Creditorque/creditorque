# web

The results site (Design 07 §7.2): Next.js (App Router, TypeScript) with static export. `make
site` runs `site_export`, which reads committed report files and writes `data/site.json`; the
pages read that file at build time. `next build` writes plain HTML to `out/`, so the site needs no
server, and the browser computes no statistics. Not indexed by search engines (`robots` metadata
and `public/robots.txt`).

| Route | Source |
|---|---|
| `/` and `/capabilities/<id>/` | `lib/capabilities.ts`, numbers from the p1–p4 reports |
| `/notebook/` | module list in `site_export/run.py`, verdict counts from `reports/*/validation/*.json` |
| `/notebook/journey/` | `docs/findings.toml` |
| `/notebook/trials/` | `reports/*/validation/*.json` |
| `/notebook/flywheel/` and the band on `/` | `reports/flywheel/summary.json`, written by `scripts/flywheel_report.py` from one acceptance run |
| `/flywheel/` | `reports/flywheel/demo.json`, written by `scripts/flywheel_demo.py`: one market of that run, stage by stage |
| `/notebook/p1/`, `/notebook/p2/` | `reports/p1/summary.csv|md`, `reports/p2_demo/summary.json` |
| `/notebook/p3/` | `reports/p3/{labels,audit,model,diagnostics,importance}/summary.json` |
| `/notebook/p4/` | `reports/p4/{full,precision,replay,confound,replay_masked}/summary.json` |
| `/notebook/journal/`, `/notebook/decisions/` | `docs/journal.md`, `docs/decisions/*.md` |

Local: `make site-dev` (live reload, http://localhost:3100) or `make site-serve` (builds the
static export and serves `out/` on http://localhost:8000). Hash links from the earlier
single-page site (`/#p3`, `/#cap-firewall`, ...) redirect to their new paths.
