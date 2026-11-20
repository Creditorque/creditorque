# Credit Research Lab

A point-in-time research platform for corporate credit, built on public data only.
Five modules share one data layer and one statistical referee: every backtest and every
signal has to pass the same validation engine before it is reported.

```
Layer 5  p5  Autonomous research agent   hypothesis → factor code → p2 validation → write back to p4
             │ calls                      │ calls
Layer 4  p1  Systematic credit            p3  Predictive signals
             (500-name scoring, portfolio,     (time series + text; bond call /
              backtest, attribution)            refinancing event prediction)
             │ every backtest must pass
Layer 3  p2  Research validation engine   look-ahead checks, purged CV, DSR, PBO,
                                          LLM look-ahead tests, experiment ledger
             ▲ text features and hypothesis sources
Layer 2  p4  Knowledge layer              issuers, macro themes, market events, theses
                                          (bitemporal: valid time + knowledge time)
             ▲
Layer 1  common  Point-in-time data layer every record carries the time it became available
```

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
