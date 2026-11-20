# Credit Research Lab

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
```

Python ≥ 3.11. Dependencies are managed with [uv](https://docs.astral.sh/uv/).

## Repository layout

| Path | Purpose | Status |
|---|---|---|
| `common/` | Shared point-in-time data layer: fetchers, cleaning, as-of storage | scaffold |
| `p1_systematic_credit/` | Multi-factor scoring, portfolio construction, backtest, attribution | planned |
| `p2_research_validation/` | Experiment ledger, time-series CV, DSR / PBO, bias checks | planned |
| `p3_predictive_signals/` | Call / refinancing event prediction from structured + text features | planned |
| `p4_knowledge_layer/` | Bitemporal issuer / theme / event graph, thesis objects, proactive alerts | planned |
| `p5_autonomous_research/` | Generator–judge separated hypothesis loop on top of p1–p4 | planned |
| `site/` | Static site (precomputed JSON + client-side charts) | scaffold |
| `reports/` | Per-module analysis reports | — |
| `data/` | Raw and processed data — **not committed** (see `data/README.md`) | — |
| `tests/` | Unit tests | — |
| `docs/design/` | Design documents: shared contracts (00) and one per module (01–07) | draft |
| `docs/journal.md`, `docs/decisions/` | Engineering journal (tried, failed, learned) and decision records | ongoing |
| `docs/design/reviews/` | Self-critique rounds of the design, with findings and changes | ongoing |
| `docs/learn/` | Learning notes: intuition and worked examples for the methods used | ongoing |

Start with [`docs/design/00_overview.md`](docs/design/00_overview.md) for the contracts between
modules, then the module documents.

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
