# Design 07 — `web/` and `reports/`: results site and report exports

Status: v0 built (20261120T0830; §7; p4 page 20261120T1045) · one live page, the Context Engine, added 20261207T2345 ([ADR-0046](../decisions/0046-context-layer-on-the-crediverse-site.md)) · draft v0.2 (20261119T2122) revised after self-critique rounds 1–3 ([reviews](reviews/README.md)) · Depends on: report JSON from every module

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

- **The site computes nothing.** Python writes report JSON; the site renders it. A number on a
  report page that is not in a committed report file is a bug. One exception (ADR-0046): the
  Context Engine page (`/context/`) shows a live graph read from its own service (design 09); it
  computes nothing itself, and the footer says it is the exception.
- **Static only.** Plain HTML, CSS and JavaScript; charts drawn client-side from JSON; no backend
  of the site's own. The Context Engine page is built into the same static export and calls the
  Context Engine service from the reader's browser.
- **Not indexed.** Every page carries `<meta name="robots" content="noindex, nofollow">`;
  `robots.txt` disallows all crawling except by link-preview bots (since 20261213, below).
  Access is by link only.
- **Neutral branding.** A generic personal research platform.
- **Data licensing.** Exporters refuse fields from tables flagged `restricted` (Design 01 §6);
  only derived statistics are published. Quotes ≤ 25 words.

## 3. Pages

```mermaid
flowchart TD
    M["Module run<br/>uv run python -m pX.run"] --> J[("reports/*.json<br/>committed")]
    J --> E["site export<br/>copies referenced files"]
    E --> S["web/<br/>Next.js static export (was site/)"]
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
  capability/releases.json           one snapshot per release tag (ADR-0032)
  capability/runs.jsonl              one row per end-to-end run (ADR-0032)
  index.json                         latest run per module (what the site loads)
```

Each summary carries `schema_version`, `git_commit`, `created_at`, and the reproduce command.
Report files are small (target < 1 MB each) and committed; raw data never is.

## 5. Build and deploy

`uv run python -m site_export` (stretch name) copies `reports/index.json` and referenced files into
`site/data/`. Deployment is a static host that serves `site/` on push. A smoke check verifies that
every JSON file referenced by a page exists and that every page has the `noindex` tag.
(As built since 20261121: `make site` writes `web/data/site.json`, `make site-build` writes the
static export to `web/out/`; see §7.2.)
Page views are counted by Vercel Web Analytics (`@vercel/analytics`, the `<Analytics />`
component in the root layout, added 20261210): it counts visits per page without cookies, so the
owner can see whether the shared links are opened; the site footer says so.

A shared link shows a preview card (added 20261213): the root layout sets Open Graph and Twitter
card tags with `web/public/og.png`, a 1200 x 630 image of the brand, the tagline, what the site
holds and the Context Engine graph from the slides, rendered by `scripts/share_card.py`
(`make share-card`) and committed. `robots.txt` allows only the bots that fetch a link's preview
(Twitterbot, LinkedInBot, Slackbot, facebookexternalhit, WhatsApp, Discordbot, TelegramBot);
every other crawler is still disallowed and every page stays `noindex`.

## 6. Open decisions

- Chart library: decided in v0 (§7): none; charts are hand-written SVG. Revisit when a chart
  needs zooming or many series.
- Hosting: any static host serving `web/out/` (was `site/`); chosen at M8. The repository is private, so the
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
| `p4/issuers.json, alerts.json, replay.json, accuracy.json` | p4 page read from the committed step summaries `reports/p4/{full,precision,replay,confound,replay_masked}/summary.json`: counts, CIKs, expectations and alert dates, no quotes | The step summaries already hold every number the page shows; per-issuer pages wait until the fact graph is worth browsing issuer by issuer, which the failed E3 says it is not yet |
| `p5/<run_id>/funnel.json, hypotheses.jsonl` | p5 page read from the latest run's `funnel.json` and `hypotheses.jsonl` (plus each trial's gross Sharpe from its p2 report): the funnel as a bar per stage, one row per hypothesis with its rationale, expression, Sharpe, DSR, verdict and critic note | The run already writes every number the page shows, and the rationale beside the verdict is the point: a reader sees what was proposed and how it was judged. A bar per stage is enough for four stages |
| (not in §4) | Progress page read from `reports/capability/{releases.json,runs.jsonl}` (ADR-0032): one step chart per count across release tags (modules with a reproduce command, referee trials, trials passed, test functions, findings, decision records), a table per release and a table of end-to-end runs with each command's outcome | Growth over time is part of the journey and nothing showed it. Snapshots are counted from each tag's committed files, so they show what existed then; one panel per count keeps each on its own axis from zero, and the passed panel sits next to the judged one so volume is not read as results |
| `p3/<run_id>/summary.json` | p3 page read from the committed step summaries `reports/p3/{labels,audit,model,diagnostics,importance}/summary.json`: rates, skill with intervals, deciles, calibration counts, feature-group importance | Same reason as p4: the step summaries hold every number; the chart SVGs in `reports/p3/figures/` stay with the report, the page redraws the two it needs from the numbers |
| `p1/<run_id>/summary.json` | p1 summary read from the committed `summary.csv` and `summary.md` | Avoids regenerating the judged p1 reports; a JSON summary comes with the next p1 run |
| Findings | New: `docs/findings.toml` (worked / failed / mixed / caught + one-line gist) | The journal is a narrative; a reader wanting "what works and what does not" needs one line per idea |

Smoke checks (`tests/site/`): the committed site data equals a fresh export (ignoring build time
and commit), `docs/findings.md` is current, every evidence path exists, every page has `noindex`,
`robots.txt` disallows every crawler but the link-preview bots.

### 7.1 Capability story (20261121)

The home page now describes what the platform delivers, not how the repository is split. Four
capabilities, read bottom-up: inputs feed two engines, agents in the Studio call the engines,
results that pass the Evaluator go to Systematic Credit, and a person approves.

```mermaid
flowchart BT
    IN["Inputs, not capabilities<br/>vendor data (public stand-in) · filings and news · PM know-how"] --> KE["Context Engine<br/>p4 · facts with sources, skills, alerts"]
    IN --> SF["Signal Forge<br/>p3 · predictive signals"]
    KE --> AS["Autonomous Agent Studio<br/>AI team's workbench · p5 minimum run · Evaluator = p2"]
    SF --> AS
    AS -->|passed signals| SC["Systematic Credit<br/>p1 · portfolios and costs"]
    AS --> CAI["AI team<br/>explores ideas, not a user"]
    KE --> PM["Portfolio manager<br/>gets alerts and signals, approves"]
    SC --> PM
```

Every capability page has the same sections: problem, what it does, what the PM gets (the `forPM` field; the portfolio manager is the platform's one user), how it works, how we
evaluate it (measure and prototype value, or "next"), risks and controls, prototype evidence,
honest limit, next. Technical pages (p1 to p4, trials, journal, decisions) sit under the Lab
Notebook. Routes of the earlier draft (`#cap-data`, `#cap-radar`, `#cap-forge`,
`#cap-firewall`, `#cap-autopilot`) redirect to their successors.

### 7.2 Next.js with static export (20261121, ADR-0026)

The hand-written page in `site/` was replaced by a Next.js app in `web/` (App Router, TypeScript,
`output: "export"`). The data path is unchanged except for the file format:

```mermaid
flowchart BT
    R[("committed reports<br/>findings, journal, decisions")] --> X["site_export.run<br/>(make site)"]
    X --> D[("web/data/site.json")]
    D --> B["next build<br/>pages read site.json at build time"]
    B --> O["web/out/<br/>static HTML per route"]
    O --> H["local server or any static host"]
```

| Route | View |
|---|---|
| `/`, `/capabilities/{studio,knowledge,signals,credit}/` | capability story (§7.1) |
| `/flywheel/` | how the prototype works, for a reader who will not open the notebook: the loop as one ring, then three strategies followed through the five stages (the real cause goes all the way round, a decoy stops at the judge, and the real cause in the market where it is switched off is retired by its own track record), then one panel per stage (its job, what it takes in and hands on, one chart from a single simulated market and one sentence saying what the chart shows; under it the stage's internal workflow as four or five numbered steps, whose constants come from the same file). Data: `reports/flywheel/demo.json` |
| `/notebook/` and `/notebook/{journey,progress,flywheel,trials,p1,p2,p3,p4,p5,journal,decisions}/` | technical pages, as in v0; p5 added with its first run; progress added with the capability history (ADR-0032); flywheel added when the prototype's loop closed: its acceptance run from `reports/flywheel/summary.json`, one row per condition and one square per seed. The home page carries one band with four of its counts, the only build result shown there, because a reader of the target architecture should learn at once that the loop has been run. The index `/notebook/` is grouped in the order of the platform flywheel: the whole loop (the prototype's results and the walk-through), then one row per stage with its component name and the pages holding its evidence, then the record of the build (journey, trials, progress, journal, decisions); the reproduce commands sit in one collapsed table |

The header menu (`web/components/Nav.tsx`, revised 20261208T0150,
[ADR-0049](../decisions/0049-site-for-pm-readers.md), superseding the four items of ADR-0047)
has four items for a PM or a AI team lead: `Capabilities` (the four capability pages, each
with a three-to-five-word note, since a product name alone does not say what the page is),
`Context Engine` (a plain link marked Live, the one page that reads a live service), `Slides` (a plain link to `/deck/`, added 20261209, [ADR-0053](../decisions/0053-slides-on-the-site.md)) and `Evidence`
(what we learned at `/lessons/`, added 20261208T1215, prototype results at `/flywheel/`, module results at `/notebook/`, what worked and what did not
at `/notebook/journey/`, and the appendix at `/appendix/`). The brand link goes to `/`, so no
item repeats it. The item holding the current page is underlined and the page is marked in its
panel; a page of the appendix marks the Appendix item and a module page (p1-p5) marks Module
results. A short page's claim that the prototype passes is shown only while every acceptance
condition holds; otherwise it says how many failed. A panel opens on hover or click and closes
on Escape (focus returns to its button), a click outside, a click on any of its links or a change
of page. Below 760 px wide the items fold into one `Menu` sheet. The footer links the prototype
results, the module results and the appendix.

Routes since ADR-0049 (every earlier address still serves a page, so no redirect is needed):

| Route | View | Audience |
|---|---|---|
| `/` | what the platform gives PMs, quant researchers and leadership (one line each; the AI team runs the loop), the loop in five one-line steps, the proof on a simulated market (four counts and what it does not show), a pointer to the Context Engine; about 350 words | PM, quant researcher, leadership |
| `/capabilities/{knowledge,signals,studio,credit}/` | what the PM gets, the problem and the status; then three tabs, one shown at a time and named in the URL hash ([ADR-0051](../decisions/0051-capability-pages-in-three-tabs.md)): Methodology (components, the steps inside the prototype stage, design detail folded), Experiments (on the simulated market, then on public data), Evaluation (every measure, every risk and its control, the honest limit, next) | PM, team lead |
| `/lessons/` | Evidence · what we learned: the outcome counts of every finding, five lessons for everyone, then a tab per role (leadership, engineering, AI team) with five takeaways each; every takeaway is a claim, what we do about it, and its findings folded beneath; an unknown finding id fails the build | leadership, engineering, AI team |
| `/deck/` | Slides, a top-level menu item ([ADR-0053](../decisions/0053-slides-on-the-site.md)): a title slide and a disclaimer, then the story (summary, opportunity, loop, readers, capabilities, the live Context Engine, referee, costs, risk (model, portfolio and live risk, each with its measured number), proof, evidence by time, lessons, scope of the evidence, next), a nine-slide technical appendix and an important notice (also above the deck, in every slide's footer and, as one sentence, in every page's footer; text in `web/lib/disclaimer.ts`), 16:9, counts from `site.json`, unknown finding ids fail the build; the Context Engine slide shows two images captured from the live page by `make deck-shots` (`scripts/context_shots.py`, committed under `web/public/deck/`, rerun when the live graph changes); a present mode (arrows, Escape) and a PDF at `/creditorque-deck.pdf` printed by `make deck` (headless Chrome on the static export, committed, rerun when the data changes) | leadership, PM, quant researcher; appendix for quant, AI and engineering |
| `/flywheel/` | Evidence · prototype results: the loop on a simulated market, one sentence, one chart and one result per stage, the PM's rules through the Evaluator, what it shows and does not | PM, team lead |
| `/notebook/` | Evidence · module results: one row per step with what was built on public data and the page holding its numbers (`/notebook/p1/` to `/notebook/p5/`) | team lead |
| `/notebook/journey/` | Evidence · what worked, what did not | team lead |
| `/appendix/` | index of the full detail: the loop step by step (`/flywheel/detail/`), the acceptance tests (`/notebook/flywheel/`), trials, decisions, journal, progress, the record counts and the reproduce commands | anyone who wants every number |

Interactive parts (filters, expandable trial rows, the legacy hash redirect, the active tab) are
client components; everything else renders on the server at build time. Smoke checks: the
committed `site.json` equals a fresh export, the root layout sets `robots` to noindex, no page
reads a report file directly. CI type-checks and builds the app.

### 7.3 Product name and the home page as the architecture (20261121)

The site was named Crediverse (`web/lib/brand.ts`); since 20261208T0117 it is CrediTorque, served at creditorque.com ([ADR-0047](../decisions/0047-product-name-creditorque.md)).
Since 20261208T0150 the home page is the short page of §7.2 for a PM or a team lead
([ADR-0049](../decisions/0049-site-for-pm-readers.md)); the architecture diagrams moved to the
capability pages' "More detail". What follows describes the home page from 20261121 to then. The home page showed the target architecture
only: a header, the architecture diagram, one card per capability (what it does for the PM, how
it is checked, its key risk and control), how a request flows from the PM's question to a
portfolio, and the four design rules. Build status, results and plans are left to
the capability pages and the Lab Notebook. Two earlier versions were replaced: a product landing
page (hero scene, auto-advancing tabs) and a briefing that mixed the design with progress and
asks; both made the reader sort the design from the state of the build.

Motion rules: CSS owns every frame and animates only opacity, transform, clip-path and stroke
offset; reduced motion shows the final state; technical pages stay static. The home page no
longer plays a scene.

The home page draws the target design as three diagrams (`web/components/Flywheel.tsx`,
`web/components/Platform.tsx`), superseding the layered CSS-grid diagram. The platform is a
flywheel the AI team runs; the PM touches three stages lightly and gets the value. The
Evaluator is not a stage of this wheel (it is step 3 of the Studio's inner flywheel, and the
hub carries an "Evaluator referees" tag), because a filter adds no output of its own and drawing
it twice described the same step twice:

```mermaid
flowchart LR
    K["1 Know<br/>Context Engine"] -->|context: graph, facts, precedent| E["2 Explore<br/>Autonomous Agent Studio"]
    E -->|passed signals only, every trial counted| S["3 Signal<br/>Signal Forge"]
    S -->|issuer probabilities| I["4 Invest<br/>Systematic Credit"]
    I -->|trades, P&L, PM decisions| L["5 Learn<br/>Outcomes"]
    L -->|decision traces, alert ratings| K
```

Inside stage 2, the Studio is a smaller flywheel: Propose (Idea agent), Build (Builder agent),
Test (Evaluator), Report (Reporter agent), Remember (experiment ledger and skills library), with
its components marked built or planned (roster, tools, ledger, skills, budget and scheduler, exit
gate). Inside stage 1, the Context Engine is a stack read bottom-up: sources, a knowledge
graph bought from a vendor (a public-data stand-in in the prototype), the fact graph the
AI team builds (sourced facts, definitions, theses and premises, skills), the context
graph of decision traces, and the services on top (search, premise alerts, briefs). Stages and
arcs are placed on a ring by computed percentages, so text stays HTML and scales; on phones the
ring is dropped and the stages stack in order with each arc label between them. Each capability
keeps one colour and one icon; tags carry meaning by colour.

The diagram once carried six roles as badges with a role picker. It was cut to one user, the
portfolio manager: the platform has one goal, value for the PM. Research teams that build
signals are peers, not users, and the team that builds the platform is its maker, not its user.

The Context Engine page carries the knowledge-layer design (`web/components/KnowledgeLayer.tsx`):
the four kinds of knowledge it combines (documents, a knowledge graph, definitions, decision
traces), the maturity ladder from a document pile (L0) to an active layer (L4, the target), the
five alert triggers (broken premise, contradiction, peer contagion, historical analogy, coverage
gap), the thesis record with monitored premises and bitemporal dates, an illustrative alert from
thesis to decision trace, and four ways to capture judgement the PM never wrote down.

### 7.4 The site in the stage order of ADR-0037 (20261122)

The stages are shown everywhere in the order Context Engine, Signal Forge, Autonomous Agent
Studio, Systematic Credit, Outcomes: the capability list (`web/lib/capabilities.ts`, numbered 1
to 4 in that order), the three rings (platform, Studio, prototype), the notebook index and `/flywheel/`. This supersedes the order
and the "PM touches three stages lightly" wording of 7.3; the diagram in 7.3 is kept as the
record of that version.

- **Home.** A panel "The PM: one role, four touch points" (provides, receives, asks, oversees)
  with the rule that a PM's insight is a hypothesis until tested. The Context Engine stack
  gains a PM playbook layer; the fact graph names macro themes, market events and links.
  The Studio panel shows an agent catalogue and predefined teams.
- **Capability pages.** Context Engine: fact graph, PM skills and actionable insights
  first. Signal Forge: bond time series and unstructured data first; independent; no verdicts.
  Studio: catalogue, teams, hypotheses; the PM may pose a question. Systematic Credit: the
  seven parts of a systematic process, each marked built or designed.
- **`/flywheel/`.** Describes what runs at system v1.5.0: the Forge panel before the Studio
  panel, the Forge's steps (list, forecast the past, refit, score, attach evidence), the
  Studio's (propose, register, get the forecasts, judge, correct, check the record), and the
  three strategies followed in the new order.

Since system v1.6.0 of the flywheel (ADR-0038) the site also shows the PM's part of the run.
`reports/flywheel/summary.json` carries, per seed, whether the true skill was approved, the
decoy skill turned down and no insight read ahead, and over all seeds each skill's graded
insights; `reports/flywheel/demo.json` carries a `pm` block for one market (the skills with
their verdicts and measured rates, one insight with its evidence path, the views with their
grades). `/flywheel/` gains a panel "What the PM said, and what became of it" and follows two
PM rules through the stages; `/notebook/flywheel/` has nine questions (eleven since v1.7.0). The market shown is
the first of the run in which the factor was found and the true skill approved (market 2),
chosen by that rule in `scripts/flywheel_demo.py`, not by its result.

Since system v1.7.0 (ADR-0039) the site shows the trading rule as an excess over the average
rate and the return by source. `summary.json` carries `accounts` (per source over all seeds:
seeds with a position, seeds above zero after costs, median, sums before costs and of costs)
and two more per-seed flags; `demo.json` carries `enter_edge`, `exit_edge`, the mean reference
of the scores and the market's `accounts`. `/flywheel/` draws the trading zones on the edge
axis and names the two accounts of its market; `/notebook/flywheel/` has eleven questions and
a table "Who earned it", which states that ownership by who opened the position is a
convention. On the Systematic Credit page attribution is marked built; the risk model stays
designed.

Since system v1.8.0 (ADR-0040) the site shows the Forge's three families of recipe.
`summary.json` carries `recipes` (every recipe approved in any seed: seeds approved, seeds
withdrawn though the cause held, seeds withdrawn where it stops) and three more per-seed
flags; `demo.json` carries a `forge` block (recipes per family, one text as written and
masked with the tone of each, the masked check over the market's texts) and a `label` and
the answer key `caused` per candidate. `/flywheel/` names the families in the Signal Forge
stage and shows the text sample; `/notebook/flywheel/` has twelve questions and a table "What
the Forge reads", which says that four recipes on one cause earned little more than one. The
rule that picks the market shown gained a clause: the factor must also have been approved in
that market's version with the cause switched off, since the walk-through follows it there
(with 27 candidates market 0 approves it in one version and not the other). The market is
still market 2.

Since system v1.9.0 (ADR-0041) the site shows the Studio's teams. `summary.json` carries
`teams` (agents and trials a seed), `events` (per event hypothesis: seeds approved, also where
the leverage cause stops and in the world with no cause), `answers` (the PM's question: seeds
answered yes) and four more per-seed flags; `demo.json` carries a `studio` block (the
catalogue, the four teams of the market with trials and approvals, the event hypotheses and
the answer). `/flywheel/` has a section "The Studio's teams in this market" after the Studio
stage; `/notebook/flywheel/` has thirteen questions and a section "The Studio's teams", which
states that the first development run failed and that one world parameter was changed. The
comparison with the previous run's return is removed from the notebook: the world differs.
The rule that picks the market gained a clause (the Studio's true event hypothesis approved);
the market is still market 2. On the home and capability pages the catalogue, the teams and
the PM's "Asks" touch point are no longer marked as designed; they say the agents are scripts.

Since system v1.10.0 (ADR-0042) the site shows the cap on a theme's active weight.
`summary.json` carries `theme_cap`, the median share of turns in which the limit scaled a
target (`capped_turns`, also where the leverage cause stops) and two more per-seed values (the
largest theme weight over the seed's three worlds, and the flags `cap_ok`, inside the cap, and
`cap_bound`, the limit scaled a target); `demo.json` carries
`theme_cap` among its constants and, per path, the turns in which the limit scaled a target
and the book's largest theme weight. `/flywheel/` names the limit as the second of three rails
in the Systematic Credit stage and says under "What it does not show" that the limit cost
about half the return and prevented no loss, because this world has none to prevent;
`/notebook/flywheel/` has fourteen questions. The Systematic Credit page marks the risk model
built. The comparison with the run before is stated in words on `/flywheel/` (same world and
seeds, so it holds); its numbers are in ADR-0042. The market shown is unchanged.

`/flywheel/` is the short version: per stage one sentence, one chart and one result, then the
PM's rules in one table and two short lists (what this shows, what it does not). The page it
replaced is at `/flywheel/detail/`, unchanged but for its title, label and a link back: the steps inside each stage, one strategy
followed through the stages, the PM's insights and views, the Studio's teams and every limit.
Where the paragraphs above say `/flywheel/` shows a table, a step or a limit, that is now on
`/flywheel/detail/`. Reason: a reader needs the loop in one screen per stage before the steps;
the short page states the main limits itself and links to the rest, so it claims no more
than the detailed one. Both read the same `demo.json`.

Rule kept from 7.3: the home and capability pages show the target design and say what is
designed and not built; `/flywheel/` and the notebook show only what runs.
A designed part carries the word on the page: a `designed` tag on a card or row, "Designed:"
at the start of a bullet, or the status chip of the capability. The terms this section uses
(recipe, agent catalogue, team, skill, insight) are defined in Design 08's glossary; PM playbook
and touch point in the glossary below.

## Why these choices

Each choice below is argued from what is fundamentally true about the problem, not from habit.
Where a number is a convention, the row says so and says what it trades off. "Revisit if" names
the evidence that would change the choice; a change goes in the journal and, for real
alternatives, a decision record.

| Choice | Reasoning from first principles | Revisit if |
|---|---|---|
| Vercel Web Analytics for page views | The site is shared by link, so the one question is whether a link was opened and which pages were read; the host's own counter answers it with one component, no cookies and no consent banner, and keeps no data on the site itself | visitors need to be told more than a footer line, or a page-level count is not enough |
| The site computes nothing | A number computed in two places can disagree, and the site's version is the one readers see. One source (committed report JSON) makes every displayed number traceable to a reproduce command. | Never, for report pages. The Context Engine page reads a live service by design (ADR-0046): what it shows is a graph that grows as texts are added, which no committed file can hold. |
| Static files, no backend (Next.js static export) | A reader needs to read, not interact with live data. A static site has no server to secure, maintain or keep running. | Interactive exploration of large data becomes a goal. |
| Capability counted from release tags, not rerun | A tag fixes what was committed; counting its files with `git` is exact and needs no data or LLM cache from that time. Rerunning old tags would fail for reasons unrelated to the code then. End-to-end runs are logged from now on, separately. | The counts at a tag and an end-to-end run at the same commit disagree. |
| A preview card for shared links, preview bots allowed in `robots.txt` | The site travels as a link in chat and email; without title and image tags the link shows as a bare address and says nothing until opened. Preview bots fetch only what the person given the link would open, and some (Twitterbot, LinkedInBot) obey `robots.txt`, so they are allowed by name while search engines stay disallowed | a preview bot is found indexing pages, or the card misstates what the site holds |
| `noindex` and link-only access | The site is for readers who were given the link; search indexing adds exposure without serving them. | The platform is meant to be public. |
| Findings register separate from the journal | A lesson buried in a dated narrative entry is hard to compare across the build; one line per tried idea with a fixed outcome vocabulary makes "what worked, what did not" a list. The journal stays the evidence. | Findings and journal start to disagree; then generate one from the other. |
| System fonts, no external requests | A link-only site should not send each visitor's address to a third party; system font stacks cost nothing to load. | A typeface is needed that system stacks lack; then host it with the site. |
| No chart library | The v0 charts are a dot plot, a bar-in-cell table and a line; a library adds a dependency and a version to pin for no gain. | A chart needs zoom, brushing or many series. |
| Home page for a PM, in about 350 words (ADR-0049, replacing "architecture only") | The readers are PMs and AI team leads, who decide in a few minutes whether the work matters to them; they need what it does for a PM, the loop, the proof and its limits, not every component. The full design and every number stay one click away (capability pages' More detail, Evidence, Appendix). Each idea is told once: the loop on the home page, its evidence on Evidence pages. | Readers ask for the architecture on the first page, for example a design review. |
| Home page shows the architecture only (20261121 to 20261208, superseded) | A reader judging the design needs the parts, their links, who uses each and the controls on one page; build progress mixed in makes them separate the design from its current state. Progress and evidence stay one click away on each capability page and in the Lab Notebook. | Readers need the build state first, for example a progress review. |
| Four capabilities, each with an evaluation and a risk table | A capability is kept only if removing it loses value the others cannot cover: bought data is an input, and validation is a step inside autonomous research (generate, test, evaluate), not a separate product. A capability without a stated measure and its failure modes cannot be trusted with decisions. | A reader needs a capability the four cannot express, or the Evaluator becomes a service used outside the Studio. |
| Next.js with static export, not a hand-written page | Pages rendered to HTML at build time keep the no-server property, while components, escaping by default and type checks against the data shape remove the failure modes of string templates (ADR-0026). | The build step costs more than it saves, or the site needs live data. |
| Motion only in CSS, one scene per page | Animations run by the compositor stay smooth while scripts run, and a scene written as per-element delays can be read in the markup and switched off with one rule for readers who prefer reduced motion. A scene that performs a real result (from the reports) explains it; motion on every block would only distract. | A chart needs interaction a CSS timeline cannot express. |
| The Evaluator is not a stage of the main flywheel | Testing stays mandatory: a loop that runs hundreds of trials amplifies false discoveries unless one referee counts them. But a flywheel stage should produce something the next stage uses, and the Evaluator only filters; it already runs as step 3 of the Studio's inner loop, whose exit gate releases only passed work. As its own stage it was drawn twice and looked like a check on one handoff, when every capability is checked. It is shown as an independent step in the Studio loop and as a referee tag at the hub. Revisit if it becomes one shared gate in front of everything the PM sees. |
| A flywheel run by the AI team | The work is a loop, not a request pipeline: outcomes and decisions feed the context graph, failed trials feed the ledger, and both make the next idea cheaper to judge. Drawing a loop shows where that compounding comes from. The PM's time is scarce, so the PM touches three stages (alerts, sign-off, feedback) and the team operates the rest. Revisit if the PM starts posing ideas directly. |
| One user, the PM | The platform has one goal: better decisions for the portfolio manager. Listing every team that touches a capability turns the design into an org chart and blurs whom each part must serve; peer research teams and the builders are not users. | A second desk with its own decisions adopts the platform. |
| The Studio is a workbench, not a PM tool | Exploring ideas means many trials, most of them failures; putting that loop in front of the PM spends the PM's time on work that has not passed the Evaluator. The AI team runs it; the PM sees only what passed, through the engines and Systematic Credit. Revisit if the PM wants to pose ideas directly, through the team rather than a new interface. |
| Every connector labelled with what it carries | An arrow without a label, or with a vague one, leaves the reader to guess what crosses it and what was checked; naming the payload (checked facts, passed signals only) states the contract between parts. | Never. |
| Derived statistics only, short quotes | Raw data from some sources cannot be redistributed, and long quotations from filings are not needed to make a point. Publishing derived numbers respects both. | Never. |
| A designed part is marked where it is described, not only in a limits paragraph (7.4) | The home and capability pages mix what runs with what is planned; a reader who stops at the first bullet must not take a design for a result. One word next to the claim costs nothing and cannot be missed. | Every part is built. |

## 8. Glossary

| Term | Definition | Plain language |
|---|---|---|
| Static site | Pages served as files with no server-side code | Just files; nothing to break or hack on the server |
| Evidence pack | What the Autonomous Agent Studio returns to the AI team for an idea: the answer, the source quote for every fact, the Evaluator's verdict and the number of trials run | The answer with its receipts |
| Thesis premise | A condition a position rests on, stated so it can be measured (for example net leverage below 3.0x) and watched | "This only holds if..." written down so a machine can check it |
| Decision trace | A stored decision with its reason, who made it, the rule it followed and, later, its outcome | A decision diary you can search |
| Active Context Engine | A knowledge store that checks new information against stored premises and alerts the owner when one breaks (level 4 of the maturity ladder) | A notebook that reads the news and taps you on the shoulder |
| Flywheel | A loop in which each stage's output feeds the next and the last feeds the first, so every turn starts from more than the previous one | A wheel that gets easier to push the longer it spins |
| Knowledge graph (vendor) | Entities (issuers, parents, subsidiaries, bonds) and their links (ownership, guarantees, ratings), bought and maintained by a data vendor | Who is connected to whom, bought rather than built |
| Context graph | A graph of decision traces linking each decision to the facts, thesis, people, rule and outcome behind it | Why we decided what we decided, searchable |
| Build-time rendering | Pages and charts turned into HTML when the site is built, from the exported data (since §7.2; v0 drew them in the browser) | The pages are drawn once, before anyone opens them |
| JSON | Text format for structured data | The data files the pages read |
| `noindex` / `robots.txt` | Instructions telling search engines not to index or crawl | "Search engines, please ignore this" |
| Open Graph card | Title, description and image tags (`og:*`) that chat apps and social sites read to draw a preview of a shared link | The picture and title shown under a pasted link |
| Schema version | Version number of a file's structure | Lets old pages detect new file formats |
| Smoke check | Quick test that basic things work | Does every page load its data? |
| CDN | Content delivery network serving shared files; the site uses none (system fonts, no third-party requests) | A shared file server the site does not need |
| Finding | One tried idea with its outcome (worked, failed, mixed, caught) and a one-line lesson | One line of "we tried X, it did / didn't work, because" |
| Static export | A build that writes every page of a Next.js app as plain HTML files, so no server code runs when a page is read | The site is still just files |
| Client component | A React component that runs in the browser (here only filters, expandable rows and redirects) | The few parts that react to clicks |
| Capability | A deliverable the platform offers a portfolio manager, kept only if no other capability covers its value | One thing the team can do for the PM |
| Evaluator | The fixed validation step (purged tests, Deflated Sharpe, PBO, trial count, bias checks) every agent or human result passes before delivery; implemented by p2 | The judge no idea can skip |
| Skill | A written, agent-executable procedure that captures how a person performs a task, scored on past cases | The PM's method, written so an agent can follow it |
| Choreography | A scene whose elements start at fixed delays, so the whole animation is written in the markup | The page "acts out" a result step by step |
| Reduced motion | The operating-system setting `prefers-reduced-motion`; the site then shows every element in its final state | No animation for readers who asked for none |
| Release snapshot | Counts read from the files committed at one release tag (`make capability`) | What the platform had at that release |
| End-to-end run | Every module's reproduce command and the tests, run once on the working tree and logged with each exit code (`make e2e`) | Checking that everything still runs, and keeping the result |
| Small multiples | Several small charts with the same layout, one per measure, each on its own axis | One chart per number, side by side, instead of squeezing different scales onto one |
| Dumbbell chart | Two dots per row joined by a line (here gross and net Sharpe) | The line's length is what costs took away |
| PM playbook | The PM's skills taken together: rules held as data that run on the fact graph and fire insights | The PM's rules of thumb, written down in one place |
| Touch point | One of the four places the PM meets the platform: provides, receives, asks, oversees | Where the person and the machine hand things to each other |
