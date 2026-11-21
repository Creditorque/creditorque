# 0026 — Site: Next.js with static export replaces the hand-written single page

Status: accepted    Date: 20261121T1557

## Context
The results site was one `index.html` plus a 740-line `app.js` that built every view as HTML
strings and routed on the URL hash. It grew to four capability pages, nine notebook views, six
SVG charts and three interactive filters. String templates escape by hand, every view shares one
global state object, and nothing is type-checked against the shape of the exported data, so a
renamed report field fails silently as "—" or a blank chart. The site is also meant to keep
growing (the p5 page, per-issuer pages).

## Options
1. **Keep the hand-written page.** No build step and no dependency; works from `file://`. The
   cost above grows with each page.
2. **A component framework with a client-only bundle (React with Vite).** Components and types,
   but pages are empty until the script runs, and routing stays hand-made.
3. **Next.js (App Router, TypeScript) with static export.** Pages are rendered to HTML at build
   time from `web/data/site.json`; the output is still plain files for any static host. Adds Node
   and a build step.

## Decision
Option 3. The data contract is unchanged: `site_export` remains the only place that reads report
files, now writing JSON instead of a script; pages read that JSON at build time and derive nothing
beyond formatting. React escapes text by default (the two places that insert HTML take it from the
repository's own markdown, rendered at export). TypeScript checks the report shapes the pages use.
Each view has its own URL, and pre-rendered HTML shows content before any script runs.
Dependencies are pinned to exact versions older than two weeks; CI type-checks and builds the site.

## Consequences
- `site/` is removed; `web/` holds the app. `make site` writes the data, `make site-dev` and
  `make site-serve` run it locally. Opening a file from disk no longer works; a local server does.
- Hash links of the earlier page (`/#p3`, `/#cap-firewall`, ...) redirect to the new paths.
- Hosting is still undecided (Design 07 §6); any static host can serve `web/out/`.
- Revisit if the build step costs more than it saves, or if the site needs live data (then a
  server-rendered deployment replaces the static export).
