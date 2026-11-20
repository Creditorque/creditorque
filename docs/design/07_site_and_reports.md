# Design 07 — `site/` and `reports/`: static site and report exports

Status: draft v0.2 (20261119T2122), revised after self-critique rounds 1–3 ([reviews](reviews/README.md)) · Depends on: report JSON from every module

## In plain words

**What it does:** a simple static website and report files, one page per module: the problem, the
method in one diagram, the results with the p2 verdict, and what did not work. The site computes
nothing; it only displays numbers already saved in committed report files.

**Why:** a reader should understand each module in a few minutes without running code, and every
number shown should trace back to a file and a command that reproduces it. The site is hidden
from search engines and reachable only by link.

## 1. Purpose

Let a reader understand each module in a few minutes without running anything, while keeping
every number traceable to a committed report file and a reproduce command.

## 2. Principles

- **The site computes nothing.** Python writes report JSON; the site renders it. A number on the
  site that is not in a committed report file is a bug.
- **Static only.** Plain HTML, CSS and JavaScript; charts drawn client-side from JSON; no backend.
- **Not indexed.** Every page carries `<meta name="robots" content="noindex, nofollow">`;
  `robots.txt` disallows all crawling. Access is by link only.
- **Neutral branding.** A generic personal research platform.
- **Data licensing.** Exporters refuse fields from tables flagged `restricted` (Design 01 §6);
  only derived statistics are published. Quotes ≤ 25 words.

## 3. Pages

```mermaid
flowchart TD
    M["Module run<br/>uv run python -m pX.run"] --> J[("reports/*.json<br/>committed")]
    J --> E["site export<br/>copies referenced files"]
    E --> S["site/<br/>static HTML + JS"]
    S --> H["Static host<br/>noindex, link-only"]
    J --> G["GitHub view<br/>(Markdown reports)"]
```

Overview page: the architecture diagram, the one-line story, and a card per module with its
current p2 verdict.

Each module page has the same five sections:

1. The problem it solves
2. Method (one flow diagram)
3. Results (charts with the p2 verdict and its reasons)
4. Limitations, next steps, and what did not work and why
5. Code location, reproduce command, data sources

## 4. Report files

```
reports/
  validation/<trial_id>.json|.md     p2 reports (Design 02 §6)
  p1/<run_id>/summary.json           yearly table, quintile returns, cost sensitivity
  p3/<run_id>/summary.json           calibration, deciles, regime split, label audit
  p4/issuers.json, alerts.json, replay.json, accuracy.json
  p5/<run_id>/funnel.json, hypotheses.jsonl
  index.json                         latest run per module (what the site loads)
```

Each summary carries `schema_version`, `git_commit`, `created_at`, and the reproduce command.
Report files are small (target < 1 MB each) and committed; raw data never is.

## 5. Build and deploy

`uv run python -m site_export` (stretch name) copies `reports/index.json` and referenced files into
`site/data/`. Deployment is a static host that serves `site/` on push. A smoke check verifies that
every JSON file referenced by a page exists and that every page has the `noindex` tag.

## 6. Open decisions

- Chart library: none (hand-written SVG) vs one small pinned library from a CDN (proposal: one
  pinned library, chosen when the first chart is built).

## Why these choices

Each choice below is argued from what is fundamentally true about the problem, not from habit.
Where a number is a convention, the row says so and says what it trades off. "Revisit if" names
the evidence that would change the choice; a change goes in the journal and, for real
alternatives, a decision record.

| Choice | Reasoning from first principles | Revisit if |
|---|---|---|
| The site computes nothing | A number computed in two places can disagree, and the site's version is the one readers see. One source (committed report JSON) makes every displayed number traceable to a reproduce command. | Never. |
| Static files, no backend | A reader needs to read, not interact with live data. A static site has no server to secure, maintain or keep running. | Interactive exploration of large data becomes a goal. |
| `noindex` and link-only access | The site is for readers who were given the link; search indexing adds exposure without serving them. | The platform is meant to be public. |
| Derived statistics only, short quotes | Raw data from some sources cannot be redistributed, and long quotations from filings are not needed to make a point. Publishing derived numbers respects both. | Never. |

## 7. Glossary

| Term | Definition | Plain language |
|---|---|---|
| Static site | Pages served as files with no server-side code | Just files; nothing to break or hack on the server |
| Client-side rendering | Charts drawn by the browser from data files | The browser draws the charts |
| JSON | Text format for structured data | The data files the pages read |
| `noindex` / `robots.txt` | Instructions telling search engines not to index or crawl | "Search engines, please ignore this" |
| Schema version | Version number of a file's structure | Lets old pages detect new file formats |
| Smoke check | Quick test that basic things work | Does every page load its data? |
| CDN | Content delivery network serving shared files | Where the chart library is loaded from |
