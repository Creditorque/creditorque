# site

Static results site (Design 07). `make site` runs `site_export`, which reads committed report
files and writes `data/site.js`; `index.html` + `app.js` render it in the browser. No backend,
no build step, no statistics computed in the browser. Not indexed by search engines
(`robots.txt` + `noindex`).

| View | Source |
|---|---|
| Overview | module list in `site_export/run.py`, verdict counts from `reports/*/validation/*.json` |
| Journey | `docs/findings.toml` |
| Trials | `reports/*/validation/*.json` |
| p1, p2 | `reports/p1/summary.csv|md`, `reports/p2_demo/summary.json` |
| p3 | `reports/p3/{labels,audit,model,diagnostics,importance}/summary.json` |
| p4 | `reports/p4/{full,precision,replay,confound,replay_masked}/summary.json` |
| Journal, Decisions | `docs/journal.md`, `docs/decisions/*.md` |

Local preview: `make site-serve` (http://localhost:8000). Opening `index.html` directly from disk
also works, because the data is a script, not a fetched file. Deployment: any static host that
serves this folder (planned for M8).
