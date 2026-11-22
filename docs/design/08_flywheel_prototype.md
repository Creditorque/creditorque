# Design 08 — `flywheel/`: the flywheel prototype on mock data

Status: design signed off (system v0.2.1, 20261121; ADR-0028) · no code yet · Depends on:
`common.pit` (Design 01), `p2_research_validation` (Design 02) · Snapshots and per-component
versions: [`flywheel/`](flywheel/README.md)

## In plain words

**What it does:** a small, self-contained version of the whole platform. A synthetic world of 200
issuers runs for 40 quarters. Each quarter, five stages take one turn: look up what is known, try
ideas, score issuers, decide positions, and check old decisions against what happened.

**Why:** the platform's value is the loop, not any one stage. Running the loop on a world whose
answer is known (one planted cause, ten noise fields) shows whether the loop finds the cause,
rejects the noise and remembers what it did, before any stage is built on real data.

## 1. Purpose

Close one full turn of the five stages on mock data (the walking skeleton), pass the acceptance
test in §6, then deepen one stage at a time. Each stage can later grow into a platform of its own
because the contracts between stages (§3) are fixed first.

## 2. Principles

- **The loop first.** The thinnest version of all five stages, one full turn, before any stage is
  deepened.
- **Contracts over internals.** Each arc between stages is a data contract; a stage's internals
  can be swapped (mock for real data, scripts for LLM agents) without touching its neighbours.
- **A known truth.** The mock world plants one real cause and pure noise, stated once in the
  generator, so a result can be checked against the answer.
- **One invariant.** Every record has `available_at`; every read goes through `as_of(t)`. Outcomes
  become visible only when due.
- **One referee, one ledger, one clock.** The Evaluator is `p2_research_validation`; every trial is
  logged before it runs; only the kernel clock `turn(t)` advances time.
- **Simplicity test.** A part is in v0 only if a stage of the first turn reads it or the acceptance
  test needs it (`prototype-stage` skill).

## 3. Architecture and contracts

```mermaid
flowchart BT
  subgraph L0["L0 Mock World"]
    GEN["generator: issuers, quarterly leverage, ratings, returns"]
    TRUTH["hidden truth: real factor + noise fields"]
    GEN --- TRUTH
  end
  subgraph L1["L1 Shared kernel (not a stage)"]
    PIT["PIT event store: append-only, available_at"]
    LED["Experiment ledger: every trial logged first"]
    EVAL["Evaluator: p2, the one referee"]
    CLK["Clock: turn(t), one per quarter"]
  end
  subgraph L2["L2 Five stages"]
    KNOW["1 Know"] -->|"Context"| EXP["2 Explore"]
    EXP -->|"PassedSpec"| SIG["3 Signal"]
    SIG -->|"Score"| INV["4 Invest"]
    INV -->|"Decision"| LRN["5 Learn"]
    LRN -->|"Trace"| KNOW
  end
  L0 --> PIT
  PIT --> L2
  CLK --> L2
  LED --- EXP
  EVAL --- EXP
```

| Arc | Contract | Minimum v0 fields | Owner (bumps on change) |
|---|---|---|---|
| Know → Explore | `Context` | `as_of`, `issuer`, `facts` (each with a source id), `precedents` (resolved traces for this issuer) | know |
| Explore → Signal | `PassedSpec` | `spec_id`, feature formula, target, horizon, `verdict_id` | explore |
| Signal → Invest | `Score` | `issuer`, `as_of`, `event`, `p`, `spec_id` | signal |
| Invest → Learn | `Decision` | `id`, `as_of`, `issuer`, action, size, `reasons[]` (spec and fact ids), `rail_checks` | invest |
| Learn → Know | `Trace` | `decision_id`, outcome, `realized_at` | learn |

## 4. Components (v0)

| Component | v0 | Not yet |
|---|---|---|
| Mock World (L0) | 200 issuers × 40 quarters. Net leverage is a random walk; quarterly downgrade hazard = logistic(a + b·Δleverage over 4 quarters), b > 0; 10 noise fields drawn independently; return = carry minus a fixed loss on downgrade; financials available 45 days after quarter end, ratings on the day. | Filing text, bonds, spreads, call / tender, sectors, macro |
| Shared kernel (L1) | PIT store (one append-only table + `as_of`), ledger (one row per trial), Evaluator (p2, thin adapter if needed), clock `turn(t)` | — |
| Know | `context(issuer, as_of)`: facts known at t joined with traces resolved by t | Extraction, entity graph, theses, premise monitor, search |
| Explore | Scripted Idea agent: 11 fields × 2 transforms (level, 4-quarter change) = 22 declarative specs, target `downgrade_4q`; skips spec hashes already in the ledger; template Reporter | LLM agents (Idea agent first), skills library, scheduler, sandbox |
| Signal | One logistic fit per passed spec on data available before t; downgrade only | Call / tender, ensembles, feature store, serving |
| Invest | One-rule Proposer (underweight if p above the policy threshold); two rails (position limit, turnover limit) as pure functions; costs on every trade | Thesis input, liquidity rail, optimizer, L2 / L3 judgement |
| Learn | Outcome resolver at t+h, trace table, realized Brier per signal | Re-evaluation flag, PM ratings, P&L attribution |

Each component's version and change history: [`flywheel/README.md`](flywheel/README.md#components).

## 5. Decisions signed off (ADR-0028)

- **Code location:** a new standalone package `flywheel/` that reuses `common.pit` and
  `p2_research_validation`; the p1–p5 real-data pipelines are not touched.
- **Agents:** scripted for all of v0, behind the interface the LLM version will use. After the
  skeleton passes, only the Idea agent moves to `claude -p` (`llm-extract` skill).
- **Output:** command line plus JSON reports; no site page in v0.
- **Event types:** downgrade only.

## 6. Build order and acceptance

1. Mock World + PIT store, with look-ahead tests.
2. Clock + walking skeleton: the thinnest version of all five stages, one full turn.
3. Acceptance over 20 seeds: the real factor passes in at least 18; noise specs pass in at most 5%
   of their trials; the `Context` at turn t+4 contains turn t's resolved trace. The thresholds
   are conventions. Passing is system v1.0.0.
4. Deepen one stage at a time, each step with a journal entry and a finding.

Reproduce command (once built): `uv run python -m flywheel.run --seeds 20`.

## Why these choices

| Choice | Reasoning from first principles | Revisit if |
|---|---|---|
| Walking skeleton before any deep stage | A loop's value appears only when it closes; a deep stage with no consumer cannot show whether its output is usable. The skeleton also fixes the contracts before internals depend on them. | A stage cannot be stubbed without making the turn meaningless. |
| Mock world with one planted cause and pure noise | On real data the right answer is unknown, so a pass cannot be told from luck or leakage. With a planted cause, finding it and rejecting noise is checkable. | The mock world becomes so simple that every method passes; then add a harder cause. |
| Separate package, reusing `common.pit` and p2 | The prototype changes daily and must not break the real-data pipelines; reusing the PIT layer and the referee keeps one invariant and one referee instead of copies that drift. | p2 cannot score an event-probability signal even with a thin adapter. |
| Scripted agents behind the LLM interface | A script makes the skeleton deterministic and free to run, so a failure points at the loop, not at a model. The same interface lets the Idea agent swap to an LLM without touching other stages. | The scripted Idea agent hides a contract problem only an LLM would expose. |
| Command line and JSON only | Nothing in the first turn reads a page; JSON reports are what a later page would render anyway (Design 07: the site computes nothing). | The prototype needs to be shown to readers who will not run it. |
| Downgrade only | One event type is enough to close the loop; a second adds a target and a label pipeline without testing anything new about the loop. | The skeleton passes; call / tender then tests a second target. |
| 200 issuers × 40 quarters, 5% annual downgrades | About 100 downgrades: enough events for a logistic fit to separate a strong factor from noise, small enough to run 20 seeds in minutes. A convention. | Power is too low to pass the real factor in 18 of 20 seeds. |
| Acceptance as rates over 20 seeds, outcome checked at t+4 | One seed's pass or fail is luck; a 4-quarter outcome is not known sooner than four turns later, so an earlier check would need look-ahead. 18 / 20 and 5% are conventions. | The rates are unstable across reruns with new seeds. |
| One system version plus one per component | Components deepen independently and need their own history; the system number still names the snapshot that holds them. | Components stop changing independently. |

## 7. Glossary

| Term | Definition | Plain language |
|---|---|---|
| Flywheel | The five stages connected so each turn's outcomes feed the next turn's knowledge | A loop that gets better each time it turns |
| Walking skeleton | The thinnest end-to-end version of every stage, run once | Every part working badly, but connected |
| Turn | One quarter of the clock: Know, Explore, Signal, Invest, Learn in order | One lap of the loop |
| Contract | The fixed record type passed across one arc between stages | The plug shape between two parts |
| Spec | A declarative feature definition, e.g. `delta(net_leverage, 4q) → downgrade_4q`, hashed for deduplication | An idea written as a recipe, not as code |
| Planted factor | The cause the mock world uses to generate downgrades (Δleverage over 4 quarters) | The answer key |
| Noise field | A generated field independent of downgrades | A decoy |
| Rail | A pure function that accepts, clips or rejects a proposed trade against a fixed limit | A guardrail the agent cannot move |
| Trace | A decision joined with its realized outcome | How a choice turned out |
| Brier score | Mean squared error between predicted probabilities and 0/1 outcomes | How far the forecasts were from what happened |
| `available_at` | First moment a record could have been known | When you could have known it |
