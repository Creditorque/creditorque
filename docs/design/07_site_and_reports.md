# Design 07 — `site/` and `reports/`: static site and report exports

Status: v0 built (20261120T0830; §7; p4 page 20261120T1045) · draft v0.2 (20261119T2122) revised after self-critique rounds 1–3 ([reviews](reviews/README.md)) · Depends on: report JSON from every module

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
current p2 verdict. Superseded on 20261121 by the capability story in §7.1; the module cards
moved to the Lab Notebook page.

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

- Chart library: decided in v0 (§7): none; charts are hand-written SVG. Revisit when a chart
  needs zooming or many series.
- Hosting: any static host serving `site/`; chosen at M8. The repository is private, so the
  site must not link to repository files; it shows their paths instead.

## 7. v0 as built (20261120)

```mermaid
flowchart TD
    F[("docs/findings.toml<br/>curated findings")] --> X
    J[("docs/journal.md<br/>docs/decisions/*.md")] --> X
    R[("reports/*/validation/*.json<br/>reports/p1, p2_demo, p3, p4")] --> X
    X["site_export.run<br/>(make site)"] --> D["site/data/site.js<br/>window.SITE"]
    X --> I[("reports/index.json")]
    X --> M[("docs/findings.md")]
    D --> P["site/index.html + app.js<br/>hash routes, SVG charts"]
```

Deviations from §3–§5, all simplifications for the prototype:

| Design | v0 | Why |
|---|---|---|
| Five sections per module page | Overview, **Journey**, Trials, p1, p2, p3, p4, Journal, Decisions views in one page | A reader needs one central place for all results and for the journey of what was tried; the p5 page comes with its report |
| Site loads JSON files | Exporter writes one script `data/site.js` | Works when opened from disk (no server needed for `fetch`) and needs no build tool; size 0.3 MB |
| `p4/issuers.json, alerts.json, replay.json, accuracy.json` | p4 page read from the committed step summaries `reports/p4/{full,precision,replay,confound,replay_masked}/summary.json`: counts, CIKs, expectations and alert dates, no quotes | The step summaries already hold every number the page shows; per-issuer pages wait until the knowledge layer is worth browsing issuer by issuer, which the failed E3 says it is not yet |
| `p3/<run_id>/summary.json` | p3 page read from the committed step summaries `reports/p3/{labels,audit,model,diagnostics,importance}/summary.json`: rates, skill with intervals, deciles, calibration counts, feature-group importance | Same reason as p4: the step summaries hold every number; the chart SVGs in `reports/p3/figures/` stay with the report, the page redraws the two it needs from the numbers |
| `p1/<run_id>/summary.json` | p1 summary read from the committed `summary.csv` and `summary.md` | Avoids regenerating the judged p1 reports; a JSON summary comes with the next p1 run |
| Findings | New: `docs/findings.toml` (worked / failed / mixed / caught + one-line gist) | The journal is a narrative; a reader wanting "what works and what does not" needs one line per idea |

Smoke checks (`tests/site/`): the committed site data equals a fresh export (ignoring build time
and commit), `docs/findings.md` is current, every evidence path exists, every page has `noindex`,
`robots.txt` disallows all.

### 7.1 Capability story (20261121)

The home page now describes what the platform delivers, not how the repository is split. Four
capabilities, read bottom-up: inputs feed two engines, agents in the Studio call the engines,
results that pass the Evaluator go to Systematic Credit, and a person approves.

```mermaid
flowchart BT
    IN["Inputs, not capabilities<br/>vendor data (public stand-in) · filings and news · PM know-how"] --> KE["Knowledge Engine<br/>p4 · facts with sources, skills, alerts"]
    IN --> SF["Signal Forge<br/>p3 · predictive signals"]
    KE --> AS["Agent Studio<br/>p5 planned · Evaluator = p2"]
    SF --> AS
    AS -->|passed signals| SC["Systematic Credit<br/>p1 · portfolios and costs"]
    AS --> PM["Portfolio manager<br/>asks, approves"]
    SC --> PM
```

Every capability page has the same sections: problem, what it does, how it works, how we
evaluate it (measure and prototype value, or "next"), risks and controls, prototype evidence,
honest limit, next. Technical pages (p1 to p4, trials, journal, decisions) sit under the Lab
Notebook. Routes of the earlier draft (`#cap-data`, `#cap-radar`, `#cap-forge`,
`#cap-firewall`, `#cap-autopilot`) redirect to their successors.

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
| Findings register separate from the journal | A lesson buried in a dated narrative entry is hard to compare across the build; one line per tried idea with a fixed outcome vocabulary makes "what worked, what did not" a list. The journal stays the evidence. | Findings and journal start to disagree; then generate one from the other. |
| System fonts, no external requests | A link-only site should not send each visitor's address to a third party; system font stacks cost nothing to load. | A typeface is needed that system stacks lack; then host it with the site. |
| No chart library | The v0 charts are a dot plot, a bar-in-cell table and a line; a library adds a dependency and a version to pin for no gain. | A chart needs zoom, brushing or many series. |
| Four capabilities, each with an evaluation and a risk table | A capability is kept only if removing it loses value the others cannot cover: bought data is an input, and validation is a step inside autonomous research (generate, test, evaluate), not a separate product. A capability without a stated measure and its failure modes cannot be trusted with decisions. | A reader needs a capability the four cannot express, or the Evaluator becomes a service used outside the Studio. |
| Derived statistics only, short quotes | Raw data from some sources cannot be redistributed, and long quotations from filings are not needed to make a point. Publishing derived numbers respects both. | Never. |

## 8. Glossary

| Term | Definition | Plain language |
|---|---|---|
| Static site | Pages served as files with no server-side code | Just files; nothing to break or hack on the server |
| Client-side rendering | Charts drawn by the browser from data files | The browser draws the charts |
| JSON | Text format for structured data | The data files the pages read |
| `noindex` / `robots.txt` | Instructions telling search engines not to index or crawl | "Search engines, please ignore this" |
| Schema version | Version number of a file's structure | Lets old pages detect new file formats |
| Smoke check | Quick test that basic things work | Does every page load its data? |
| CDN | Content delivery network serving shared files | Where fonts are loaded from |
| Finding | One tried idea with its outcome (worked, failed, mixed, caught) and a one-line lesson | One line of "we tried X, it did / didn't work, because" |
| Capability | A deliverable the platform offers a portfolio manager, kept only if no other capability covers its value | One thing the team can do for the PM |
| Evaluator | The fixed validation step (purged tests, Deflated Sharpe, PBO, trial count, bias checks) every agent or human result passes before delivery; implemented by p2 | The judge no idea can skip |
| Skill | A written, agent-executable procedure that captures how a person performs a task, scored on past cases | The PM's method, written so an agent can follow it |
| Dumbbell chart | Two dots per row joined by a line (here gross and net Sharpe) | The line's length is what costs took away |
