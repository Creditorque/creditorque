# Design 06 — `p5_autonomous_research`: generator–judge hypothesis loop

Status: draft v0.2 (20261119T2122), revised after self-critique rounds 1–3 ([reviews](reviews/README.md)); minimum run built per ADR-0031 (§12a) · Depends on: `common`, `p1` (backtest harness), `p2`, `p4`

## In plain words

**What it does:** an LLM proposes about 30 ideas for new credit factors. A separate step turns each
idea into a precise formula, ordinary code backtests it with p1, and p2 judges it while counting
all 30 ideas as trials. The few that pass get one final test on data kept untouched until then. A
separate LLM critic comments on the result but cannot change the verdict.

**Why:** "let the AI find strategies" is the fastest way to fool yourself: a model can generate
thousands of ideas and one will look great by luck. This module shows an automated research loop
that cannot inflate its own results: every idea is counted, the proposer never judges, and the
final test data is used once. An honest "0 of 30 survived" is a successful run.

## 1. Purpose

Run a closed research loop with an LLM proposing credit factor hypotheses and a deterministic
pipeline judging them. The point is not to find a great factor; it is to show that an automated
research process can be run without inflating its own results: every hypothesis is counted, the
judge is not the proposer, and the final test data is touched once.

## 2. Scope

| Minimum | Stretch |
|---|---|
| One run of 30 hypotheses (15 if time is short) | Several runs with memory of past results |
| Generator, implementer, evaluator, critic as separate steps | Free Python factors in a sandbox (decision D3) |
| Restricted factor expression language | Point-in-time re-run of the whole discovery process |
| p2 gate with N = all hypotheses in the run | Effective-N adjustment for correlated hypotheses |
| Funnel chart and complete run log | |
| Passing hypotheses written to p4 as evidence | |

**Non-goals:** live trading, unbounded agent autonomy (file system or network access for generated code).

## 3. Loop

```mermaid
flowchart TD
    CTX["Context: feature catalog,<br/>p4 facts summary, past rejections"] --> G
    G["1 Generator (LLM)<br/>hypothesis JSON"] --> REG[("Register in p2 ledger<br/>counts toward N")]
    REG --> I["2 Implementer (LLM)<br/>factor expression"]
    I --> SC{"3 Static checks<br/>parser, allowed fields"}
    SC -->|fail| RL
    SC -->|ok| EV["4 Evaluator (code)<br/>p1 backtest, discovery period"]
    EV --> V{"5 p2 verdict<br/>family = this run"}
    V -->|REJECT / INCONCLUSIVE| CR
    V -->|PASS| HO{"6 Holdout<br/>evaluated once"}
    HO --> CR["7 Critic (LLM)<br/>separate prompt, cannot change verdict"]
    CR --> WB{"8 Passed discovery<br/>and holdout?"}
    WB -->|yes| P4["p4 Evidence"]
    WB -->|no| RL["Rejection log<br/>with reason"]
    RL -.->|"next run's context"| CTX
```

**Separation of roles.** The generator and the critic are different prompts with different inputs;
the critic never sees the generator's rationale before writing its own assessment. The verdict
comes only from step 5–6 (code), never from an LLM.

## 4. Hypothesis and factor language (decision D3)

Proposal: hypotheses are written in a small expression language evaluated by a safe interpreter,
not as arbitrary Python.

```json
{
  "name": "deleveraging_momentum",
  "rationale": "Issuers cutting leverage are rewarded with tighter spreads over the next year.",
  "expression": "-delta(leverage, 4) + 0.5 * zscore_sector(interest_coverage)",
  "expected_sign": "+",
  "horizon_months": 12
}
```

- **Fields:** only the catalog of point-in-time features exposed by p1 (`leverage`,
  `interest_coverage`, `fcf_to_debt`, `equity_mom_12_1`, `equity_vol_12m`, `spread`, …), each with
  `feature_available_at` already computed. The catalog depends on data plan D1: under plan C there
  is no issuer spread, so spread fields are absent and the generator is told so.
- **Operators:** arithmetic, `lag(x, k)` with `k ≥ 0`, `delta(x, k)`, `zscore_sector`, `rank`,
  `winsorize`, `clip`. No operator can reference the future: there is no negative lag, and the
  interpreter has no access to returns.
- **Why not free Python:** the language makes look-ahead impossible by construction, needs no
  sandbox, and makes every hypothesis readable in one line. The stretch option runs generated
  Python in an isolated directory with a fixed signature and an import allowlist.

## 5. Statistical gate

- **Family:** one family per run. Every hypothesis is registered in the p2 ledger when the
  generator emits it, before implementation, so hypotheses that fail to parse or crash still
  count toward N.
- **Discovery period:** data up to the holdout start (proposal: holdout = the last 36 months).
  p2 computes DSR with N = all hypotheses registered in the run, and PBO across the family's
  completed backtests.
- **Holdout:** hypotheses that PASS on discovery are evaluated once on the holdout. The holdout
  result is reported as is; nothing is re-tuned after seeing it. Over 36 months the standard error
  of an annualized Sharpe is about 0.59, so the holdout can catch a sign flip or a collapse but
  cannot confirm a modest effect; it is reported with its interval.
- **Multiple testing:** BH at q = 0.10 over the discovery p-values, reported alongside DSR.

## 6. Funnel and run log


```mermaid
flowchart TD
    A["Proposed<br/>n₁"] --> B["Parsed<br/>n₂"] --> C["Evaluated<br/>n₃"] --> D["Passed discovery gate<br/>n₄"] --> E["Passed holdout<br/>n₅"] --> F["Written back<br/>n₆"]
```

The site renders the same stages as a bar funnel from `funnel.json`.

Each hypothesis has a row in `reports/p5/<run_id>/hypotheses.jsonl`:
expression, rationale, stage reached, reason for stopping, metrics, critic note, LLM `call_id`s.

## 7. Write-back to p4

A hypothesis that passes the holdout becomes an `Evidence` node attached to a new
`Thesis` of type `quantitative_factor` in p4, with its validation report path. Rejected hypotheses
go to the rejection log, which is included in the generator's context in later runs (stretch:
memory), so the generator does not re-propose the same idea.

## 8. Point-in-time re-run of discovery (stretch)

Re-run the whole loop as of an earlier date (e.g. 2019-12-31): the generator sees only the
feature catalog and data before that date, discovery and holdout are both before that date, and the
hypotheses found are then tested on 2020 onward. The LLM's own knowledge of the period after the
cut-off cannot be removed; this is stated, and the comparison is about the process, not the model.

## 9. Components and API

```
p5_autonomous_research/
  prompts/        generator.md, implementer.md, critic.md (versioned templates)
  catalog.py      feature catalog exposed to the language, with descriptions
  language.py     parser and safe evaluator for factor expressions
  loop.py         run_loop(n_hypotheses, seed, config) -> run_id
  gate.py         discovery and holdout evaluation through p1 harness and p2
  writeback.py    p4 evidence and rejection log
  report.py       funnel and run log export
  run.py          `uv run python -m p5_autonomous_research.run --n 30`
```

## 10. Tests

- `language`: parses valid expressions; rejects unknown fields, negative lags, attribute access,
  and anything not in the grammar; evaluation on a fixture panel matches hand computation.
- `gate`: N in the DSR equals the count of registered hypotheses including failed parses.
- Holdout data is never passed to the evaluator before the discovery verdict (assertion on date ranges).
- A run with a warm LLM cache is fully reproducible (same funnel counts and verdicts).

## 11. Limitations

- The generator's ideas reflect the model's prior knowledge of the credit factor literature; the
  loop tests ideas, it does not guarantee novelty.
- 30 hypotheses on a monthly panel give little power; most true but small effects will be rejected.
  The report shows this with the minimum detectable Sharpe for the run's N and T.
- The expression language limits what can be expressed (no text features in the minimum version).

## 12. Open decisions

- D3: expression language (proposal) vs sandboxed Python.
- Holdout length: 36 months (proposal).

## 12a. As built (ADR-0031)

The minimum run, with these differences from the sections above:

| Section | Designed | Built | Why |
|---|---|---|---|
| §3 Loop | Generator, implementer, evaluator, critic | Generator writes the expression itself; the parser is the implementer; one critic call over the whole run | Each cut is a model call a code step does as well |
| §4 Language | `lag` with k ≥ 0, `winsorize`, `clip` | `lag` and `delta` with 1 ≤ k ≤ 12, `rank`, `zscore_sector` (p1's small-sector pooling), `abs`, `log1p`; division by zero is missing | k = 0 is the field itself; winsorizing is implicit in the quintile sort |
| §5 Gate | BH at q = 0.10 beside DSR | DSR (family and project N) and PBO only | One referee; BH is a backlog item |
| §5 Periods | Holdout = last 36 months | Grid stops at the last month with returns (December 2024); discovery trades 2011-08 to 2021-12, every trial from the same date; holdout trades 2022-01 to 2024-11 | Months with no returns would count as zero return less costs; a common start keeps lags from adding empty months |
| §5 Survivorship | — | Pre-registered to FAIL every trial (data coverage, as p1's review found), so every verdict is REJECT | The rule compares with an absolute 1 %; a relative rule needs its own record |
| §6 Funnel | Proposed → written back | Adds crashed, and the same counts read from the ledger | So E1 compares two records, not one with itself |
| §7 Write-back | p4 Evidence nodes | `writeback.jsonl`, labelled unconfirmed (holdout Sharpe above 0 passes about half of zero-skill strategies) | p4 import is a backlog item |
| §11 Limits | Minimum detectable Sharpe line | Not built | Backlog |

The holdout is untouched by the code, not by the generator: the model's training data likely
covers both periods.

## Why these choices

Each choice below is argued from what is fundamentally true about the problem, not from habit.
Where a number is a convention, the row says so and says what it trades off. "Revisit if" names
the evidence that would change the choice; a change goes in the journal and, for real
alternatives, a decision record.

| Choice | Reasoning from first principles | Revisit if |
|---|---|---|
| Restricted expression language, not free Python | Look-ahead in generated code is hard to detect after the fact. A language with no negative lag and no access to returns makes it impossible by construction, needs no sandbox, and keeps every hypothesis readable in one line. | The language blocks a hypothesis class that matters (decision D3). |
| Register at generation, before parsing | Hypotheses that fail to parse or crash were still tries; the generator saw the context and produced them. Counting only the ones that ran would understate N. | Never. |
| Proposer and judge are separate | A process that grades its own work drifts toward passing. The judge is deterministic code plus p2; the LLM critic comments but cannot change a verdict. | Never. |
| About 30 hypotheses per run | Each try raises the bar: the expected best Sharpe of N noise trials grows roughly with √(2 ln N). 30 keeps the bar reachable for a real effect while being enough to show the funnel; it also fits the LLM budget (about 90 calls). | Case 6-style power analysis shows a real effect cannot pass at N = 30 with this sample. |
| Holdout evaluated once | A holdout looked at twice is a second discovery period. Once means the holdout result cannot have been tuned on. | Never. |
| What a 36-month holdout can show | Under no skill, the standard error of an annualized Sharpe over 36 months is about √(12/35) ≈ 0.59. The holdout can catch a sign flip or a collapse, not confirm a modest effect; it is reported with its interval and read that way. Added in this pass (§5). | A longer holdout becomes available (a later data cut). |
| Rejections fed back to the generator | Without memory, the generator re-proposes similar ideas, which adds to N without new information. | The feedback makes the generator converge on near-copies of passed ideas (check the correlation of its proposals). |

## 13. Glossary

| Term | Definition | Plain language |
|---|---|---|
| Autonomous research agent | Software that proposes, tests and records hypotheses with minimal human steps | A junior researcher that runs itself |
| Hypothesis | A testable claim that a factor predicts returns, with an expected sign | "Companies cutting debt will outperform" |
| Generator / critic | The LLM role that proposes / the LLM role that reviews afterwards | Idea person / reviewer |
| Generator–judge separation | The entity proposing an idea is not the one deciding if it passed | Students do not grade their own exams |
| Implementer | Step that turns a hypothesis into an executable factor | Turns the idea into a formula |
| DSL (domain-specific language) | A small, restricted language for one task | A calculator language with only safe buttons |
| Safe interpreter | Evaluator that only executes allowed operations | Runs formulas, nothing else |
| Sandbox | Isolated environment limiting what code can access | A locked room for untrusted code |
| Allowlist | Explicit list of permitted items | Only these are allowed |
| Lag / delta operator | Value k periods ago / change over k periods | Then vs now |
| Discovery period | Data used to search for and evaluate hypotheses | The practice field |
| Holdout | Data reserved and used once for final confirmation | The sealed final exam |
| Funnel | Counts of hypotheses surviving each stage | How many ideas made it through each gate |
| Effective N | Number of independent trials implied by correlated trials | 30 near-identical ideas count as fewer than 30 |
| Minimum detectable Sharpe | Smallest true Sharpe the test can detect with given N, T and power | How good an idea must be for us to notice it |
| Statistical power | Probability of detecting an effect that is truly there | Chance of not missing a real signal |
| Trial | One registered evaluation in the p2 ledger; every hypothesis is one | One attempt, always counted |
| Evidence (p4) | A p4 node linking a thesis to the result that supports it | The receipt filed with the idea |
| Not contradicted (holdout) | A holdout net Sharpe above 0; passes about half of zero-skill strategies, so it can reject a sign flip but never confirms | Didn't fall apart on new data, which is not proof it works |
| Data coverage | The share of eligible issuer-months for which every input of a score is present | How often we could compute the number at all |

DSR, PBO, BH and the ledger are defined in the [Design 02 glossary](02_p2_validation_engine.md#12-glossary).
