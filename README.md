# Credit Research Lab

A point-in-time research platform for corporate credit, built on public data only.
Five modules share one data layer and one statistical referee: every backtest and every
signal has to pass the same validation engine before it is reported.

```mermaid
flowchart BT
    subgraph L1["Layer 1 · Data foundation"]
        C["common<br/>fetchers · PIT store · as-of queries<br/>every row carries available_at"]
    end
    subgraph L2["Layer 2 · Referee"]
        P2["p2 Research validation engine<br/>ledger · purged CV · DSR · PBO · bias checks"]
    end
    subgraph L3["Layer 3 · Research modules"]
        P1["p1 Systematic credit<br/>500-name scoring, portfolio, backtest"]
        P3["p3 Predictive signals<br/>call / refinancing event prediction"]
        P4["p4 Knowledge layer<br/>bitemporal facts, theses, alerts"]
    end
    subgraph L4["Layer 4 · Automation"]
        P5["p5 Autonomous research agent<br/>propose → implement → validate → write back"]
    end

    L1 ==>|"data for every module"| L2
    P2 ==>|"judges every backtest"| P1
    P2 ==>|"judges every signal"| P3
    P2 ==>|"scores replays"| P4
    P1 ==>|"backtest harness"| P5
    P4 ==>|"hypothesis context, write-back"| P5
```

Read it bottom-up: each layer is built on the ones below it and never imports the ones above.
Arrows mean "is the foundation for". p4 also hands text features to p3 as files (no code
dependency), so that flow is not drawn as a layer link.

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
