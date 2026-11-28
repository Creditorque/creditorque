# Crediverse

A point-in-time research platform for corporate credit, built on public data only.
Five modules share one data layer and one statistical referee: every backtest and every
signal has to pass the same validation engine before it is reported.

```mermaid
flowchart BT
    SRC["<b>Public sources</b><br/>SEC EDGAR · FRED · prices"]
    C["<b>common</b><br/>Layer 1 · point-in-time store, universe with exits,<br/>LLM wrapper with cache and quotes"]
    P2["<b>p2 referee</b><br/>Layer 2 · ledger · bias checks · splits<br/>DSR · PBO · verdict"]
    P5["<b>p5 research agent</b><br/>Layer 4 · LLM proposes, code judges"]
    SITE["<b>site and reports</b><br/>every number traceable"]
    subgraph L3["Layer 3 · research modules"]
        P1["<b>p1 systematic credit</b><br/>factor scores → portfolios"]
        P3["<b>p3 predictive signals</b><br/>refinancing in 6 months?"]
        P4["<b>p4 knowledge layer</b><br/>sourced facts, theses, alerts"]
    end

    SRC ==>|"stamped with available_at"| C
    C ==>|"point-in-time data"| P2
    C ==>|"point-in-time data"| L3
    P2 ==>|"judges every trial"| L3
    P1 ==>|"backtest harness"| P5
    P4 -.->|"facts in, evidence out"| P5
    P2 ==>|"counts every hypothesis"| P5
    P5 ~~~ SITE
    P2 -.->|"verdicts, report JSON"| SITE

    classDef src fill:#f1f5f9,stroke:#64748b,color:#0f172a
    classDef data fill:#e0e7ff,stroke:#4338ca,color:#0f172a
    classDef ref fill:#fee2e2,stroke:#b91c1c,color:#0f172a
    classDef res fill:#dcfce7,stroke:#15803d,color:#0f172a
    classDef auto fill:#fef3c7,stroke:#b45309,color:#0f172a
    class SRC src
    class C data
    class P2 ref
    class P1,P3,P4 res
    class P5,SITE auto
    style L3 fill:#ffffff,stroke:#15803d,stroke-dasharray:4 3,color:#15803d
```

Read it bottom-up: each layer is built on the ones below it and never imports the ones above.
Thick arrows mean "is the foundation for"; dotted arrows are data handed over as files. Colours:
grey = sources, blue = data layer, red = referee, green = research modules, amber = automation and
output. The arrows into the dashed box reach all three research modules: each reads `common`
directly and each is judged by p2 (for p4, the replay of its alerts). p4 also hands text features
to p3 as files (no code dependency); that flow is left out to keep the chart free of crossings.

**One-line story:** the knowledge layer turns analyst judgment into structured data; systematic
credit and predictive signals turn it into tradable signals; the research agent proposes and
tests new hypotheses on its own; and every conclusion must clear the same validation engine.

## Quick start

```bash
make setup      # create .venv with uv and install the package + dev tools
make test       # run the unit tests
make lint       # ruff
make site-dev   # build the site data from committed reports and run the site locally
```

**Results in one place:** the site in `web/` (Next.js, static export) shows the four capabilities,
every module, every judged trial, the journey of findings (what worked and what did not), the
journal and the decision records.
It reads only committed report files; `make site` rebuilds its data.

Python ≥ 3.11. Dependencies are managed with [uv](https://docs.astral.sh/uv/).

## Repository layout

| Path | Purpose | Status |
|---|---|---|
| `common/` | Shared point-in-time data layer: fetchers, universe, bond returns, as-of storage | prototype v0.3 |
| `p1_systematic_credit/` | Multi-factor scoring, portfolio construction, backtest, attribution | prototype v0 |
| `p2_research_validation/` | Experiment ledger, time-series CV, DSR / PBO, bias checks | prototype v1 |
| `p3_predictive_signals/` | Call / refinancing event prediction from structured + text features | prototype v0 (structured features; text features not built) |
| `p4_knowledge_layer/` | Bitemporal issuer / theme / event graph, thesis objects, proactive alerts | prototype v0 |
| `p5_autonomous_research/` | Generator–judge separated hypothesis loop on top of p1–p4 | minimum run done (ADR-0031) |
| `web/`, `site_export/` | Results site (Next.js, static export) built from committed reports (`make site`, `make site-dev`) | v1 |
| `reports/` | Per-module analysis reports (`p2_demo/`, `p1/`, `p4/pilot/`, `p4/full/`, `p4/precision/`, `p4/replay/`, `p4/confound/`, `p4/replay_masked/`, `p3/`) | — |
| `data/` | Raw and processed data — **not committed** (see `data/README.md`) | — |
| `tests/` | Unit tests | — |
| `docs/design/` | Design documents: shared contracts (00) and one per module (01–07) | 00–02 match the code; 03–07 draft |
| `docs/findings.md` | **What worked and what did not**: every idea tried, with outcome and lesson | ongoing |
| `docs/journal.md`, `docs/decisions/` | Engineering journal (tried, failed, learned) and decision records | ongoing |
| `docs/design/reviews/` | Self-critique rounds of the design, with findings and changes | ongoing |
| `docs/learn/` | Learning notes: intuition and worked examples for the methods used | ongoing |
| `docs/backlog.md`, `docs/data_sources.md` | Known gaps that do not block the prototype; every data source with its citation | ongoing |

Start with [`docs/design/00_overview.md`](docs/design/00_overview.md) for the contracts between
modules, then the module documents.

## Progress

Milestones follow the build order in [Design 00 §7](docs/design/00_overview.md#7-build-order-and-cut-lines);
each finished one is a tagged release (see `CHANGELOG.md`) and a closed GitHub milestone.

| Milestone | Scope | Status | Tag |
|---|---|---|---|
| M0 Scaffold and tooling | Layout, CI, pre-commit checks, skills, reviewer agents | done | `20261119T2030_v0.1.0` |
| M1 Design | Design documents 00–07, self-critique rounds, learning notes, ADR-0001..0006 | done | `20261119T2301_v0.2.0` |
| M2 p2 validation engine | Ledger, splits, DSR / PBO, bias checks, verdicts; three quant reviews | done (prototype v1) | `20261120T0619_v0.3.0` |
| M3 common data layer | Universe of the 500 largest debt issuers per month (2010-08 on), fundamentals, prices, real bond returns | done (prototype v0.3) | `20261120T0725_v0.4.0` |
| M4 p1 systematic credit | Four factor groups, quintile backtest on modelled and real bond returns, p2 report | done (prototype v0): all 24 trials REJECT (no significant gross edge; costs make it negative) | `20261120T0815_v0.5.0` |
| M5 p4 knowledge layer | 30 issuers with sourced facts, thesis objects, one replayed alert | done (prototype v0, quant-reviewed; v2 thesis and stronger masking in the backlog): issuer and replay rule fixed (ADR-0013), extraction done for 30 issuers (4,143 facts, agent-labelled precision 0.94); unmasked replay done, alerts do not separate the event issuer from its peers (ADR-0015 E3 failed); masked replay: alerts survive but the issuers were still recognised (ADR-0016 M4 failed) | `20261120T1057_v0.6.0` |
| M6 p3 predictive signals | Event labels, GBM, calibration, decile hit rate | done (prototype v0, quant-reviewed; text features in the backlog): labels audited (event rate 12.9 %, gate 0.933); GBM Brier skill 0.028 [0.016, 0.042] over the naive history, AUC 0.737, PASS, mostly from ranking issuers; logit 0.014, PASS by a hair under the first signal test and REJECT since the v1.1 test (p = 0.042, ADR-0033), mostly the per-block event rate and 2022–23 | — |
| M7 p5 autonomous research | One run of 30 hypotheses, funnel, run log | done (minimum run, ADR-0031): 30 proposed, 30 parsed, 30 evaluated, 0 passed (all REJECT, survivorship pre-registered as data coverage; best net Sharpe 0.07, DSR ≈ 0); warm rerun identical | — |
| M8 Site and v1.0.0 | Overview and module pages from report JSON; release audit | done: Next.js static site with every module page (p1 to p5, journey, trials, journal, decisions), built locally; release audit run; not deployed (host undecided) | `20261122T0717_v1.0.0` |
| M9 Flywheel prototype | The flywheel on mock data from walking skeleton to a core and four rings, with a PM scorecard (system v1.0.0 to v1.12.0, ADR-0028 to ADR-0044) | paused at system v1.12.0: the core passes its nine conditions, all rings pass fourteen; the next step's options are written down and not decided ([`plans/v1.13.0_options.md`](docs/design/flywheel/plans/v1.13.0_options.md)) | `flywheel-v1.12.0` |

Prototype status and open limits: p2 strategy verdicts are validated, signal verdicts are not yet
calibrated; real bond returns cover 54 % of universe-months (2010-08 to 2025-03); p4 alerts do
not separate the event issuer from its peers, masking did not hide the issuers, and undated
events in 10-Q/10-K filings can fire again each quarter; the signal test has no power below 6 time
blocks, which is why the flywheel prototype now runs a 112-quarter world (80 until the loop was closed) with its own judge
(ADR-0034); and p3 has no text features yet. Details and
what makes each gap urgent: [`docs/backlog.md`](docs/backlog.md).

## Principles

1. **Point in time everywhere.** Each record carries an `available_at` timestamp; a feature may
   only be used for a decision made after it became available.
2. **One referee.** Backtests from p1, p3 and p5 all go through p2, and the number of trials is
   counted across the whole run, so a lucky result is deflated rather than celebrated.
3. **Report what failed.** A signal that does not survive validation is reported as such.
4. **Reproducible.** One command per module; LLM outputs are cached on disk keyed by a hash of
   their inputs, so every claim traces back to a specific call and input.
5. **Public data only.** SEC EDGAR, FRED and other public sources. Raw data and full-text
   documents are not redistributed; only fetch scripts and derived results are committed.

## Versioning

Versions are prefixed with a compact timestamp, e.g. `20261121T1930_v1.0.0`. See `CHANGELOG.md`.

## Development setup

```bash
git config core.hooksPath .githooks   # once per clone: enables the pre-commit checks
```

Claude Code project settings live in `.claude/`: a pre-tool guard against history rewrites and
bypassed checks, and a post-edit hook that runs ruff on every Python file it writes.
