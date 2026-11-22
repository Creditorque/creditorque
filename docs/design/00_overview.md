# Design 00 — Platform overview and shared contracts

Status: draft v0.2 (20261119T2122), revised after self-critique rounds 1–3 ([reviews](reviews/README.md)) · Applies to: all modules

## In plain words

**What it does:** builds nothing itself. It fixes the agreements every module relies on: who may
use whom, how time is recorded, how a company or bond is identified, and the order things are built.

**Why:** five separately written modules would otherwise disagree on basics. If one module dates a
number by the quarter it describes and another by the day it was published, their results cannot
be combined, and one of them is quietly using the future.

**The whole platform in one line:** first an honest archive (`common`) and a strict referee (p2);
then three kinds of credit research on top of them: ranking (p1), predicting (p3) and reading
documents (p4); then an automated researcher (p5) held to the same referee. The claim throughout
is not "this strategy is great" but "this process can tell a real result from a lucky one".

This document fixes the decisions that more than one module depends on: layering, time
conventions, identifiers, the data shapes passed between modules, and the build order. Each
module has its own design document:

| Doc | Module | Role |
|---|---|---|
| [01_common_data_layer.md](01_common_data_layer.md) | `common` | Point-in-time store, fetchers, LLM wrapper |
| [02_p2_validation_engine.md](02_p2_validation_engine.md) | `p2_research_validation` | The referee: ledger, splits, DSR, PBO, bias checks |
| [03_p1_systematic_credit.md](03_p1_systematic_credit.md) | `p1_systematic_credit` | Multi-factor scoring, portfolio, backtest |
| [04_p3_predictive_signals.md](04_p3_predictive_signals.md) | `p3_predictive_signals` | Call / refinancing event prediction |
| [05_p4_knowledge_layer.md](05_p4_knowledge_layer.md) | `p4_knowledge_layer` | Bitemporal facts, theses, alerts |
| [06_p5_autonomous_research.md](06_p5_autonomous_research.md) | `p5_autonomous_research` | Generator–judge hypothesis loop |
| [07_site_and_reports.md](07_site_and_reports.md) | `site/`, `reports/` | Static site and report exports |
| [08_flywheel_prototype.md](08_flywheel_prototype.md) | `flywheel/` | Flywheel prototype on mock data: five stages, one turn per quarter |

Every module document uses the same sections: purpose, scope (minimum / stretch), inputs and
outputs, data model, components and API, method, validation, limitations, open decisions, and a
glossary at the end. Diagrams are Mermaid, which GitHub renders inline.

## 1. Layering

```mermaid
flowchart BT
    common["Layer 1 · common<br/>point-in-time data"]
    p2["Layer 2 · p2 validation<br/>the referee"]
    p1["Layer 3 · p1<br/>systematic credit"]
    p3["Layer 3 · p3<br/>predictive signals"]
    p4["Layer 3 · p4<br/>knowledge layer"]
    p5["Layer 4 · p5<br/>research agent"]

    common ==> p2
    common ==> p1
    common ==> p3
    common ==> p4
    p2 ==> p1
    p2 ==> p3
    p2 ==> p4
    p1 ==> p5
    p2 ==> p5
    p4 ==> p5
```

Read bottom-up. An arrow from A to B means "B imports A": A is part of B's foundation.
p4 also passes extracted facts to p3 as files; that is a data flow, not an import, so it is
not drawn here (see §4).

**Import rule:** `common` (Layer 1) ← `p2` (Layer 2) ← `p1`, `p3`, `p4` (Layer 3) ← `p5`
(Layer 4). A module imports only from layers below it. p4 sits beside p1 and p3: it needs
`common` and, to score its replays, `p2`. p3 reads p4 outputs as files, not imports, so p3
never blocks on p4.

*Why the knowledge layer is not lower down.* An earlier sketch put p4 directly above the data
layer, because conceptually it is a source of features. In the code it uses p2, so placing it
below p2 would break the import rule; the layer number follows the code, and the data flow
p4 → p3 is drawn separately as a file dependency.

**Why p2 sits under p1 and p3:** p2 defines the contracts (`StrategyResult`, `SignalResult`,
ledger trial) that the higher modules produce. The higher modules depend on p2; p2 never
depends on them. This is what makes "one referee" enforceable rather than a convention.

### 1.1 What each module must answer

Each module states its question and, before any results exist, what a negative answer looks like.
A negative answer, reported clearly, is an acceptable outcome; an unanswered question is not.

| Module | Question | Success | Acceptable negative result |
|---|---|---|---|
| p2 | Does the referee separate real effects from artifacts? | Demo verdicts as specified; false positive rate ≤ 7 % at a nominal 5 %; published power curve | — (p2 must work; its failure blocks everything) |
| p1 | Do transparent credit factors earn excess returns net of costs? | PASS, or INCONCLUSIVE with clear diagnostics | REJECT with the reason (e.g. costs eat the spread) |
| p3 | Can call / refinancing events be predicted better than a naive history model? | Positive BSS lower bound vs the naive model, calibrated | No skill beyond size and history, stated with the interval |
| p4 | Would the knowledge layer have raised a useful, sourced alert ahead of a real event? | Alert before the event with quotes; fewer alerts on the control issuer | No earlier warning than public news; extraction precision still measured |
| p5 | Can an automated loop search for factors without inflating its own results? | Complete funnel; N counted; holdout reported once | Nothing survives the holdout, which is shown as the funnel |

## 2. Time conventions

| Concept | Definition |
|---|---|
| `available_at` | First moment a record could have been known. Stored as tz-aware UTC. |
| `decision_at` | Moment a signal is computed. Monthly modules use the last NYSE business day of the month, 21:00 UTC (after the 16:00 ET close). |
| Execution | Trades fill at the **next** business day's close. Returns accrue from that close. A signal never earns the return of the close it was computed on. |
| `valid_from` / `valid_to` | p4 facts and `common.security_master`: when a fact was true in the world (bitemporal valid time). |
| Display | All reports and the site show US Eastern time. |

Source-specific `available_at` rules (detailed in Design 01):

| Source | `available_at` |
|---|---|
| SEC filing / XBRL fact | Filing `acceptanceDateTime` |
| FRED macro series (revised) | End of the ALFRED vintage's `realtime_start` day (23:59:59 ET) |
| FRED market series (Treasury yields, spread indices) | Next business day 09:00 ET after the observation date (FRED posts them with a lag) |
| Equity prices | Observation date 16:00 ET |
| ETF holdings file (data plan A) | As-of date + 1 business day, 09:00 ET |
| LLM-derived field | `available_at` of its newest input document |

One monthly decision cycle, from data to measured return:

```mermaid
sequenceDiagram
    participant D as Data (filings, prices)
    participant S as Signal code
    participant X as Execution
    participant R as Return measurement
    D->>S: rows with available_at ≤ decision_at
    Note over S: decision_at = month end, 21:00 UTC
    S->>X: target weights
    Note over X: fill at next trading close
    X->>R: return accrues from that close<br/>to the next fill
    Note over R: the signal never earns the close<br/>it was computed on
```

The rule for ambiguous cases: choose the **later** plausible timestamp. A conservative lag
costs a little signal; an optimistic one invalidates the backtest.

## 3. Identifiers

| Entity | ID | Notes |
|---|---|---|
| Issuer | `issuer_id` = SEC CIK, 10-digit zero-padded string | Stable across name and ticker changes |
| Security (equity) | `ticker` with validity interval in the security master | Tickers are reused; never join on ticker without dates |
| Security (bond) | `bond_id` = first 16 hex chars of sha256(CUSIP) | CUSIPs are licensed identifiers; raw CUSIPs stay in `data/`, derived outputs use `bond_id` |
| Document | `doc_id` = SEC accession number | |
| Trial | `trial_id` = UUID4, assigned at registration | |
| LLM call | `call_id` = sha256(template name, template version, input, schema) | Also the cache key |

## 4. Data shapes passed between modules

All tables are pandas DataFrames in long format. Column names are snake_case.

**Point-in-time table (common → everyone).** Any table with `available_at` plus a key. Read with
`common.pit.as_of(df, t)` or `latest_as_of(df, t, key)`.

**Feature panel (p1, p3, p5 → p2 bias checks).**
One row per (`decision_at`, `entity_id`). Columns: features, plus `feature_available_at`
= the maximum `available_at` over every input that fed that row. `common.pit.assert_no_look_ahead`
runs on this panel with `col="feature_available_at"`.

**Label panel (p3).** One row per (`decision_at`, `entity_id`) with `label`, `label_start`,
`label_end`. `label_end` drives purging: training rows whose `[label_start, label_end]` overlaps
the test window, plus an embargo, are removed.

**`StrategyResult` (p1, p5 → p2).** Defined in p2 (Design 02 §4):
net returns per period, gross returns, turnover, weights panel, universe panel, feature panel,
cost assumptions, `periods_per_year`.

**`SignalResult` (p3 → p2).** Predicted probability or score per (`decision_at`, `entity_id`),
realized label, fold id, and the label panel.

**Validation report (p2 → site).** `reports/validation/<trial_id>.json` with a fixed schema
(Design 02 §6). The site renders only this JSON; it never recomputes statistics.

## 5. Reproducibility

- One command per module: `uv run python -m <module>.run [--config <path>]`.
  Each module README states the command and its expected runtime.
- Every run records: git commit and dirty flag, config hash, random seeds, data snapshot
  (row counts and max `available_at` per input table). These go into the ledger.
- LLM outputs are cached; a re-run with a warm cache makes no LLM calls and gives identical output.
- Randomness: `numpy.random.default_rng(seed)` passed explicitly; no global seeding.

## 6. Dependencies

Runtime: `numpy`, `pandas`, `scipy`, `pyarrow` (parquet), `scikit-learn` (p3 models, calibration),
`matplotlib` (static report charts), `requests` (fetchers). No deep-learning framework, no
database server, no web backend. Additional packages need a stated reason in the PR that adds them.

## 7. Build order and cut lines

| Order | Module | Minimum version done when | Cut first if late |
|---|---|---|---|
| 1 | p2 | Demo cases 1–5 judged as specified; referee calibration (case 6) meets its rates; tests green | CPCV, LLM look-ahead experiment |
| 2 | common | EDGAR + FRED fetchers with fetch log; universe table | Price fetcher (use a cached snapshot) |
| 3 | p1 | 500 names, four factor groups, quintile backtest, p2 report | Optimizer, text factor |
| 4 | p4 | 30 issuers extracted, bitemporal store, thesis objects, one replayed alert | Theme linkage, interactive graph |
| 5 | p3 | Event labels, structured features, GBM, calibration and decile hit rate | Text features, regime split |
| 6 | p5 | One run of 30 hypotheses, funnel, run log | Point-in-time re-run of discovery |
| 7 | site | Overview + five module pages from report JSON | Interactive charts → static PNG |

### 7.1 Budgets

Estimates, re-measured at each module's pilot and recorded in the journal.

| Module | External calls | Estimate | Runtime target |
|---|---|---|---|
| common | SEC bulk archives (2 files) + per-filer API for updates; FRED ~30 series | < 2,000 requests | < 1 h first fetch, cached after |
| p2 | none (synthetic) | 0 | demo + calibration study < 10 min |
| p1 | none beyond common | 0 | full backtest < 5 min |
| p3 | LLM on ambiguous label candidates; stretch text features | a few hundred calls | labels < 2 h first run |
| p4 | LLM extraction, 30 issuers | 648 calls (measured; ~840 estimated) | ~15 min at 4 parallel calls (measured; ~70 min estimated) |
| p5 | LLM: generator, implementer, critic for 30 hypotheses | ~90 calls | < 1 h |

## 8. Open decisions

| ID | Decision | Options | Owner / deadline | Affects |
|---|---|---|---|---|
| D1 | Bond-level data source | **Decided:** C, issuer-level model ([ADR-0010](../decisions/0010-d1-issuer-level-credit-panel.md)), plus real bond returns from a public trade panel ([ADR-0011](../decisions/0011-real-bond-returns-osbap.md)) | Closed | p1 targets and value factor; p3 unaffected |
| D2 | p4 sectors | Telecom/cable + one other high-leverage sector | Fri | p4, p3 text features |
| D3 | p5 hypothesis form | Restricted expression DSL (recommended) vs free Python in a sandbox | Before p5 | p5 safety and evaluation cost |
| D4 | p3 text source | 10-Q/10-K MD&A liquidity section (free, reliable) vs earnings-call transcripts (partial coverage); decided: MD&A, [ADR-0021](../decisions/0021-p3-event-labels-and-text-source.md) | Before p3 | p3 stretch scope |

Each decision, once made, gets a record in [`docs/decisions/`](../decisions/README.md) with the
options considered and why one was chosen. The running account of what was tried, what failed
and what was learned is in [`docs/journal.md`](../journal.md).

## Why these choices

Each choice below is argued from what is fundamentally true about the problem, not from habit.
Where a number is a convention, the row says so and says what it trades off. "Revisit if" names
the evidence that would change the choice; a change goes in the journal and, for real
alternatives, a decision record.

| Choice | Reasoning from first principles | Revisit if |
|---|---|---|
| p2 (the referee) is built before any research module | A research result is only worth what its evaluation is worth. If the referee came last, every earlier result would have been produced without it, and its contracts would be bent to fit them. | Never for this platform: it is the core claim. |
| Layers defined by imports, lower never imports higher | A cycle means two modules cannot be tested or understood apart. Imports are mechanically checkable; prose about "conceptual layers" is not. | A real need for an upward call appears: then pass data as files (as p4 → p3 does) rather than import. |
| Ambiguous timestamps take the later plausible time | The two errors are not symmetric: too late loses a little signal; too early can make an impossible strategy look profitable, and nothing downstream can detect it. | Never; only the specific timestamp rules are refined when better information about a source appears. |
| `decision_at` = month end 21:00 UTC | 16:00 ET is 21:00 UTC in winter and 20:00 UTC in summer, so 21:00 UTC is at or after the close all year, with one fixed UTC rule. | Daily strategies are added (they need exchange-calendar times, not a fixed UTC hour). |
| Fill at the next close, not the decision close | The decision close is an input to the signal; nobody can trade at a price that was needed to decide the trade. | Never. |
| Monthly decisions | Credit fundamentals update quarterly, bond trading costs are high, and free data is reliable at monthly frequency. A faster cycle adds cost and noise without new information. | A signal with information that decays within a month (event-driven text) is studied. |
| Files (parquet, JSONL), no database server | One user, batch jobs, immutable data: a database adds operations and state without solving a problem this platform has. | Several people write concurrently, or data no longer fits on one machine. |

## 9. Glossary

| Term | Definition | Plain language |
|---|---|---|
| Point in time (PIT) | Data as it was known at a past moment, excluding later revisions and later records | Only use what you could have seen on that day |
| `available_at` | Timestamp of the first moment a record could be known | The "you could have known this from" time stamped on every row |
| Look-ahead bias | Using information in a decision that was not available when the decision was made | Accidentally peeking at the future |
| Backtest | Simulation of a strategy's past performance under stated rules and costs | "If I had followed this rule, what would have happened?" |
| Signal / factor | A per-entity score expected to predict future returns or events | A number that ranks issuers from more to less attractive |
| Issuer | A company that has issued debt (bonds, loans) | The borrower |
| Credit spread | Yield of a bond minus the yield of a government bond with the same maturity | Extra interest paid for the risk the borrower defaults |
| Trial | One evaluated configuration of a strategy or signal | One attempt |
| Ledger | Append-only record of every trial | The lab notebook nobody can erase |
| Referee (p2) | The single module that issues validation verdicts | The judge every result must face |
| CIK | SEC Central Index Key, a permanent numeric company identifier | SEC's ID number for a company |
| CUSIP | Licensed 9-character identifier of a security | A bond's serial number (licensed, so not published here) |
| Accession number | SEC identifier of one filing | The receipt number of one filing |
| Contract (interface) | The agreed data shape one module hands to another | The plug shape modules agree on |
| Stretch scope | Work done only after every module's minimum version is finished | Nice to have |
| Cut line | The point at which a task is reduced to its minimum version to protect the schedule | Where we stop and simplify |
| Bitemporal / valid time | Storing both when a fact was true and when it became known | Two clocks per fact (Design 05) |
| ALFRED vintage | The value of a data series as published on a given past date | The number as it read back then (Design 01) |

Statistical terms used above (DSR, PBO, purging, embargo, CPCV) are defined in the
[Design 02 glossary](02_p2_validation_engine.md#12-glossary); GBM in
[Design 04](04_p3_predictive_signals.md#11-glossary); DSL in [Design 06](06_p5_autonomous_research.md#13-glossary).
