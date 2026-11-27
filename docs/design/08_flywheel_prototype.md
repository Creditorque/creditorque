# Design 08 — `flywheel/`: the flywheel prototype on mock data

Status: system v1.12.0: every run reports its book in a PM's units, a scorecard of six numbers that is measured and not judged (ADR-0044); the loop is a core that runs by default and four rings that run when named (ADR-0043; all rings on is the loop of v1.10.0, described next); the stages run in the order Knowledge Engine, Signal Forge, Autonomous
Agent Studio, Systematic Credit, Outcomes (ADR-0037); a scripted PM provides notes, the
Knowledge Engine digests them into a knowledge layer and skills, and the Studio tests the
skills (ADR-0038; steps 1, 2 and 3 of 5 built, and the attribution half of step 5, ADR-0039; since step 3 the Forge also reads a spread series and a quarterly text, ADR-0040; since step 4 the Studio works on hypotheses in teams picked from a catalogue of agents, ADR-0041; since step 5b Systematic Credit is seven named parts whose risk model caps a theme's active weight, ADR-0042: every build step of ADR-0037 is done); the flywheel stands alone, with its own judge (ADR-0034) and a 112-quarter
run, measures its book's active return after costs (ADR-0035) and splits it into one account per source (ADR-0039), trades only above the
break-even of a round trip, measured as a score's edge over its own reference, closes the loop from Outcomes through the Knowledge Engine to the Studio (ADR-0036), and
passes its acceptance test; design signed off (ADR-0028); build steps 1-3 done
([`flywheel/`](../../flywheel/README.md)) · Depends on: nothing else in this repository · Snapshots and per-component
versions: [`flywheel/`](flywheel/README.md)

## In plain words

**What it does:** a small, self-contained version of the whole platform. A synthetic world of 200
issuers runs for 112 quarters (40 until system v1.0.0, 80 until v1.4.0), with turns from quarter 68. Each quarter, five stages take one turn: look up what is known, try
ideas, score issuers, decide positions, and check old decisions against what happened. Since
system v1.6.0 a scripted PM also tells the platform three rules of thumb; the platform files
them, tests each like a signal, and trades only on the ones that pass.

**Why:** the platform's value is the loop, not any one stage. Running the loop on a world whose
answer is known (a planted cause in the financials with ten noise fields; since v1.6.0 a
second cause in market events, with a decoy theme) shows whether the loop finds the cause,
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
- **One referee, one ledger, one clock.** The Evaluator is `flywheel/judge.py` (ADR-0034; until
  system v1.0.0 it was the platform's referee); every trial is
  logged before it runs; only the kernel clock `turn(t)` advances time.
- **Simplicity test.** A part is in v0 only if a stage of the first turn reads it or the acceptance
  test needs it (`prototype-stage` skill).

## 3. Architecture and contracts

```mermaid
flowchart BT
  subgraph L0["L0 Mock World"]
    GEN["generator: issuers, quarterly leverage, ratings, returns, themes, shocks"]
    TRUTH["hidden truth: real factor + noise fields; real themes + a decoy theme"]
    PMN["scripted PM: dated notes"]
    GEN --- TRUTH
    GEN --- PMN
  end
  subgraph L1["L1 Shared kernel (not a stage)"]
    PIT["PIT event store: append-only, available_at"]
    LED["Experiment ledger: every trial logged first"]
    EVAL["Evaluator: flywheel.judge, the one referee"]
    CLK["Clock: turn(t), one per quarter"]
  end
  subgraph L2["L2 Five stages"]
    KNOW["1 Knowledge Engine (know)"] -->|"Context, SpecRecord"| EXP["3 Autonomous Agent Studio (explore)"]
    SIG["2 Signal Forge (signals)"] -->|"forecast history of a recipe"| EXP
    EXP -->|"PassedSpec: the approved recipes"| SIG
    SIG -->|"Score of each approved recipe"| INV["4 Systematic Credit (invest)"]
    INV -->|"Decision"| LRN["5 Outcomes (learn)"]
    LRN -->|"Trace, score outcomes"| KNOW
  end
  L0 --> PIT
  PIT --> L2
  CLK --> L2
  LED --- EXP
  EVAL --- EXP
```

| Arc | Contract | Minimum v0 fields | Owner (bumps on change) |
|---|---|---|---|
| Knowledge Engine → Studio | `Context` | `as_of`, `issuer`, `facts` (each with a source id), `precedents` (resolved traces for this issuer) | know |
| Forge → Studio | a recipe's forecast history (a table, not a contract class) | per test row: decision date, issuer, label, walk-forward score, reference, fold | signal |
| Studio → Forge → Systematic Credit | `PassedSpec` | `spec_id`, feature formula, target, horizon, `verdict_id`; the run asks the Forge for the `Score` of each approved recipe | explore |
| Forge → Systematic Credit | `Score` | `issuer`, `as_of`, `event`, `p`, `ref` (the event rate of the fit's rows), `spec_id`, `fact_ids` (facts the feature used) | signal |
| Systematic Credit → Outcomes | `Decision` | `id`, `as_of`, `issuer`, action, size, `reasons[]` (spec and fact ids), `rail_checks`, `cost`, `sources[]` (the specs and skills that opened an underweight; they own its account) | invest |
| Outcomes → Knowledge Engine | `Trace` | `decision_id`, outcome, `realized_at` | learn |
| Outcomes → Knowledge Engine | score outcome (a PIT store row, field `score_outcome`) | spec, decision date, issuer, loss difference against `ref`; known from the turn the score resolved | learn |
| Knowledge Engine → Studio | `SpecRecord` | `spec_id`, `blocks` (mean loss difference per complete block of 4 resolved decision dates, oldest first) | know |
| PM → Knowledge Engine | a note (a store record whose value is a filled template), digested into `Skill`, a link or `View` | `Skill`: `skill_id`, `themes`, `within_q`, `condition`, `action`, `source_id`. `View`: `view_id`, `issuer`, `as_of`, `stance`, `reason` | world (the scripted PM), know (the digest) |
| Knowledge Engine → PM, Studio, Systematic Credit | `Insight` | `issuer`, `as_of`, `skill_id`, `action`, `path` (the source ids of the event, the link and any fact the condition used). An approved skill's insight reaches Systematic Credit as a `Score` | know |
| Outcomes → Knowledge Engine | insight outcome, view outcome (PIT store rows, fields `insight_outcome`, `view_outcome`) | downgraded within the horizon or not; known from the turn it resolved | learn |
| Agent or PM → Studio | `Hypothesis` | `id`, `kind` (signal or event), `statement`, `prediction`, `test`, `params` (a recipe, or a rule: themes, window, condition), `source` (the agent or the note) | explore |
| PM → Knowledge Engine → Studio | `Question` (a note of kind `question`) | `question_id`, the rule to test (`themes`, `within_q`, `condition`), `team` (the catalogue entries picked, in order), `text`, `source_id` | know |

## 4. Components (v0)

| Component | v0 | Not yet |
|---|---|---|
| Mock World (L0) | 200 issuers × 112 quarters in a run (the generator's default is 40, used by unit tests; optionally the cause stops at a given quarter, ADR-0036). Net leverage is a random walk; ratings react to published financials: the quarter-q downgrade hazard = logistic(a + b·Δleverage over the 4 quarters to q−1), b > 0, and the downgrade falls after q−1's report and before q ends; 10 noise fields drawn independently; return = carry minus a fixed loss on downgrade; financials available 45 days after quarter end, ratings on the day. Options, all off by default: a persistent issuer effect on the hazard that no field explains (`issuer_sd`, the null for the referee's issuer test, ADR-0033), and a longer world (`n_quarters`). **Since system v1.6.0 (ADR-0038):** three macro themes (energy, rates, trade), 10 issuers exposed to each; a theme is shocked in a quarter with probability 0.15, public 30 days before the quarter ends; in the fourth quarter after a shock on energy or rates each exposed issuer is downgraded with probability 0.3, independently of leverage (trade is the decoy), so downgrades are about 6.9% a year; exposure records for energy and trade, event records for every shock; a scripted PM (`pm.py`) whose notes are three skills, the rates exposures and three views; **since system v1.9.0 (ADR-0041)** the probability after a shock is 0.5, downgrades are about 8% a year, and the PM also asks one question with the team picked for it. **Since system v1.8.0 (ADR-0040):** a `spread` per issuer and quarter, 100 bp × the quarter's net leverage plus 36 bp of noise, and a templated `text` of eight topic sentences whose number of unfavourable wordings follows the 4-quarter change in leverage (correlation 0.6) plus up to three filler sentences; both are public at the quarter end, 45 days before the financials, and come from their own random stream | Filing text, bonds, spreads, call / tender, sectors |
| Shared kernel (L1) | PIT store (one append-only table + `as_of`; each append carries the clock time and cannot back-date a record), ledger (one line per event, a trial registered before it runs), Evaluator (`judge.py`: walk-forward splits, a sign-flip test over time blocks, a t-test clustered by issuer, Benjamini-Hochberg across the closed family; ADR-0034), clock `turn(t)`, the one feature and label definition (`panel`) that the Forge's history and score share | — |
| Knowledge Engine (`know`) | `context(issuer, as_of)`: facts known at t joined with traces resolved by t; `spec_records(as_of)`: each spec's live record, the mean loss difference of its resolved scores per block of one horizon (ADR-0036). **Since system v1.6.0 (ADR-0038):** `digest`: each PM note becomes a skill, a link or a view that keeps its note as source; `layer`: the links (published and the PM's) and the events known at t; `reach(event, t)`: the issuers an event reaches, each with the path (event, link); `insights(t, skills)`: one insight per firing with its path; `skill_rows` and `measured_rates`: a skill's history and the downgrade rate where it fired and where it did not; `skill_records`, `view_records`: how insights and views turned out | Extraction, entity resolution, a graph database, theses, premise monitor, search |
| Signal Forge (`signals`, stage 2 since ADR-0037) | Independent of the Studio and without verdicts. `recipes()`: 11 fields × 2 transforms (level, 4-quarter change) = 22 declarative recipes, target `downgrade_4q`; since system v1.8.0 (ADR-0040) 27: also the spread series × (4-quarter change, one-quarter momentum, volatility of the last 4 moves) and the quarterly text × (`tone`, `length`), the text read into a number by a fixed word list, and `mask` removes issuer names and dates from a text. `history(recipe, t)`: the recipe's walk-forward forecasts known at t, each block of 4 decision dates predicted by a logistic fit on earlier resolved rows (12 labelled dates needed). `score(recipe, t)`: one logistic fit on data available before t, a probability per issuer; downgrade only | A reader that is a language model, combining signals, call / tender, ensembles, feature store, serving |
| Autonomous Agent Studio (`explore`, stage 3 since ADR-0037) | Idea agent, scripted by default: every recipe of the Forge, 22 specs (27 since system v1.8.0); or the `claude -p` Idea agent (step 4, ADR-0030), asked once per run through one cached model call, the same specs for every seed: 3 to 22 specs from the same menu, each a hypothesis or a negative control, at least 2 controls on undefined fields; skips spec hashes already in the ledger; waits until every new spec has 12 labelled decision dates, then registers the whole family, closes it and has the judge (`flywheel/judge.py`; p2 until system v1.0.0) judge each spec on the forecast history the Forge makes for it; template Reporter; after go-live, a spec whose live record holds 3 consecutive blocks at or below zero loses its approval for good (ADR-0036; in the Forge until system v1.5.0); **since system v1.6.0 (ADR-0038)** `audit`: the PM's skills as one family of trials, each forecast walk-forward from its own measured rates, scored only where it fires and against the same issuers when it did not; approved if the judge passes it and firing raises the rate; withdrawn by the same live check; **since system v1.9.0 (ADR-0041)** the unit of work is a `Hypothesis` (signal or event) and the work is done by a team, an ordered list of entries of a catalogue of seven scripted agents (`teams.py`), refused unless it holds the Evaluator before the Reporter; each agent reads and adds to one `Work`, the Evaluator registers every hypothesis of the team as one family (one without a forecast ends as failed), the Reporter writes a line for each. Four teams run: Signal Search (the 27 recipes), Skill Audit (the PM's three skills), the Event Impact Study (one hypothesis per theme with published exposures; an approved one becomes a rule that fires insights and trades as a skill does) and a team the PM picked for one question (an answer, never traded; such a team may not hold the Idea agent or the Event Reader) | Agents that are language models or write code, negotiation between agents, a team builder, an Idea agent that reads `Context`, skills library, scheduler, sandbox |
| Systematic Credit (`invest`) | One-rule Proposer with two thresholds on a score's edge, its probability minus its own reference (ADR-0039; until system v1.6.0 on the probability itself, against an assumed 5%): underweight if the edge is above the break-even of a round trip, 0.05 at a cost of 10 bp; restore when every edge is below zero; no trade in between, except that a theme scaled by the risk model trims its held weights too (a restore with no reasons, the limit named in `rail_checks`); an underweight names its sources; three limits as pure functions (position; since ADR-0042 a theme's active weights sum to at most 2.5% of the book; turnover), in seven named parts; costs on both legs of every trade, the trade and its funding: the book stays fully invested (ADR-0035) | Thesis input, liquidity rail, optimizer, sizing, L2 / L3 judgement |
| Outcomes (`learn`) | Acts first and last in each turn: resolves outcomes due at t (each trace appended to the PIT store, which is how Know reads it), then records the turn's decisions; realized Brier per signal; settles the book held since the last turn on the quarter's returns: active return = fully invested book minus equal weight, costs charged when trades are recorded (ADR-0035); since system v1.6.0 grades every insight and every PM view a year later (ADR-0038); since system v1.7.0 keeps one account per source: the active weight each source owns, its part of each quarter's active return and its costs, summing to the book (ADR-0039) | Re-evaluation flag, PM ratings |

Each component's version and change history: [`flywheel/README.md`](flywheel/README.md#components).

## 5. Decisions signed off (ADR-0028)

- **Code location:** a new standalone package `flywheel/` that reuses `common.pit` and
  `p2_research_validation`; the p1–p5 real-data pipelines are not touched. *Since ADR-0034 it
  imports neither: it carries its own judge, ledger and point-in-time helper.*
- **Agents:** scripted for all of v0, behind the interface the LLM version will use. After the
  skeleton passes, only the Idea agent moves to `claude -p` (`llm-extract` skill).
- **Output:** command line plus JSON reports; no site page in v0.
- **Event types:** downgrade only.

## 6. Build order and acceptance

1. Mock World + PIT store, with look-ahead tests.
2. Clock + walking skeleton: the thinnest version of all five stages, one full turn.
3. Acceptance over 20 seeds (ADR-0029, which replaced the first bar of 18): the real factor
   passes in at least 13; noise specs pass in at most 5% of their trials; every spec on the same
   seeds in a world with b = 0 passes in at most 5%; every resolved trace is in the `Context` at
   turn t+4 and none at t+3. The thresholds are conventions. Passing is system v1.0.0.
   *Since system v1.1.0 (ADR-0034) the null-side conditions are counted per family: decoys are
   at most 10% of all passes, and at most 2 of 20 seeds pass any spec in the b = 0 world; the
   run is 80 quarters from quarter 68. Since system v1.2.0 (ADR-0035) a fifth condition: the
   active return after costs is above zero in at least 13 seeds. Since system v1.4.0 (ADR-0036)
   the run is 112 quarters and two more conditions: the factor is suspended in at most 2 seeds
   of the world, and in at least 13 seeds of a world whose cause stops at the first turn.
   Since system v1.6.0 (ADR-0038) two more, on new worlds: the PM's true skill is approved in
   at least 13 seeds and the skill on the decoy theme in at most 2; at least one insight fired
   and no record on any insight's path was published after the insight's day.*
4. Deepen one stage at a time, each step with a journal entry and a finding.

Reproduce: `uv run python -m flywheel.run --seeds 20 --rings all` (JSON per seed);
`uv run python -m flywheel.run --seeds 20 --accept --rings all` (the acceptance verdict on
these conditions; without `--rings all` the core runs alone, ADR-0043).

## Progress

| Step | Status | Evidence |
|---|---|---|
| 1. Mock World + PIT store | Done (system v0.2.2) | 41 tests; honest power check 18 / 20 in sample (F65) |
| 2. Clock + walking skeleton | Done (system v0.3.0) | The loop runs every turn on 20 seeds (F67) |
| 3. Acceptance over 20 seeds | Passed (system v1.0.0) | Seeds 0-19, b = 6 (ADR-0029): real factor 15 / 20 (needs ≥ 13); decoys 3.0% (needs ≤ 5%); b = 0 world 2.3% (needs ≤ 5%); traces at t+4 3,844 / 3,844, none at t+3 (F73). First bar of 18 at b = 2: 6 / 20 (F67), not reached in any setting measured (F68-F72) |
| 3a. Null rate per family, checked after the release | Failed (system stays v1.0.0) | The step-3 bar counts spec trials; Benjamini-Hochberg controls the family. On 304 fresh seeds the b = 0 world passes at least one spec in 34% of seeds (needs ≤ 10%), and at b = 6 decoys are 38% of passes; the factor is found in 70% of seeds. The few-block bootstrap p-value is too small in the tail. Step 3's numbers stand; "rejects the null world" does not (F77) |
| 3b. The referee's new signal test (ADR-0033), on the same worlds | No false pass, and no pass at all (system stays v1.0.0) | Sign-flip test over time blocks plus an issuer-clustered test. Seeds 1000-1303, quarter 28: 0 of 304 seeds pass a spec in the b = 0 world, the b = 6 world and a b = 0 world with a persistent issuer effect. The factor is found in 0 seeds: 3 or 4 blocks cannot give a p-value below 1/8. Under a t-test on block means it was 5% of seeds, and that test missed its decoy limit (F78). The 70% of step 3a was almost all miscalibration. A 40-quarter world cannot pass a spec; the step-3 acceptance bar no longer holds under the current referee and needs a new record before any further flywheel work (F79) |
| 3c. Standing alone: own judge, 80-quarter run, bar counted per family (ADR-0034) | Passed (system v1.1.0) | Seeds 0-19, run once, first turn at quarter 68 (13 or 14 time blocks): real factor 19 / 20 (needs ≥ 13); decoys 0 of 19 passes (needs ≤ 10%); b = 0 world 0 / 20 seeds with a pass (needs ≤ 2); traces at t+4 5,071 / 5,071, none at t+3. Before the bar was fixed, development seeds 200-219 gave 19 / 20, 0 and 0. The run takes 34 s on 8 cores (F80) |
| 4. Deepen one stage at a time | Explore's Idea agent on `claude -p` built; its first acceptance run failed, the run under ADR-0034 passed | ADR-0030: 9 specs proposed; factor 17 / 20, decoys 8 / 140 = 5.7% (needs ≤ 5%), b = 0 world 2.8%, traces 4,247 / 4,247 (F74). The scripted agent stays the default. *Under the flywheel's own judge and the ADR-0034 bar, run once on seeds 0-19: factor 20 / 20, decoys 0% of passes, b = 0 world 0 / 20 seeds with a pass, traces 5,192 / 5,192; passed (F81). The field name gives the cause away, so this shows proposing, not discovery* |
| 4a. Invest and Learn: active return after costs (ADR-0035) | Passed (system v1.2.0) | Condition fixed before the run: active return after costs above zero in at least 13 of 20 seeds. Seeds 0-19, run once: 17 / 20; the other four conditions as in 3c. Median gross 0.37% of NAV over the run, median net 0.09%: over the 20 seeds costs take 72% of the gross, and in 10 seeds the turnover rail binds on every turn. One seed found no factor and did not trade; two traded and lost after costs (F82) |
| 4b. Know's record per spec and Signal's suspension rule | Failed; not built in (system stays v1.2.0) | Learn stored each resolved score's loss difference against the event rate of the fit's rows, Know summed them per spec as of t, and Signal suspended a spec with at least 200 resolved scores and a mean not above zero. Fixed before the run: the planted factor suspended in at most 2 of 20 seeds. Seeds 0-19, run once: suspended at some turn in 10 of 20, in 8 of them at the first turn a record existed. One turn's scores are one time block; the judge needs 6 to conclude anything, and a 12-turn run resolves at most 2. A suspended spec also came back when earlier scores resolved, against the design. The code was withdrawn; no stage reads what Learn writes yet (F83) |
| 4c. Invest: entry and exit thresholds from the cost of a round trip | Passed (system v1.3.0) | Step 4a showed costs taking 72% of the gross. Derived, not searched: a round trip is two trades of two legs, 4 × 25 bp = 1% of the position, and a downgrade avoided saves 8%, so an underweight pays only when the 4-quarter probability exceeds the 5% base rate by 12.5 points: enter above 0.175. Holding costs nothing and loses only on a name safer than average: restore below 0.05. Fixed before the run: acceptance still passes and the median net active return is above step 4a's 0.09%. Seeds 0-19, run once: active return after costs above zero in 19 / 20 (the other seed found no factor and did not trade); median gross 0.23% of NAV, median net 0.14%; costs take 35% of the gross; 644 decisions, 385 of them old enough to leave a trace against 5,071 before; the turnover rail never binds. Factor 19 / 20, no decoy pass, no-cause world 0 / 20, traces 385 / 385. 130 of the 387 underweights are still open at the last turn and their way back is not charged (step 4a was counted the same way): with it, costs take 41% of the gross, the median net is 0.13% and the count is 18 / 20. The base rate and the loss are the mock world's own parameters, given to Invest as assumptions |
| 4d. Trading cost lowered from 25 bp to 10 bp per leg | Passed (system v1.3.1) | An owner's choice of assumption, not a change of method: the cost is a convention of the mock world. The entry follows from the same formula: 0.05 + 4 × 10 bp / 8% = 0.10. Fixed before the run: the five acceptance conditions hold. Seeds 0-19, run once: active return after costs above zero in 19 / 20 (the other seed found no factor); median gross 0.42% of NAV, median net 0.33%; costs take 25% of the gross; 6,243 decisions and the turnover rail binds on 165 of 240 turns. 1,100 names are still underweight at the end: charging their way back gives 30%, 0.31% and still 19 / 20. Factor 19 / 20, no decoy pass, no-cause world 0 / 20, traces 3,352 / 3,352. The gain over 4c comes from the assumption |
| 4e. The loop closes: live record per spec, suspension in blocks (ADR-0036) | Passed (system v1.4.0) | Learn stores each resolved score's loss difference, Know gathers them into blocks of 4 decision dates, Signal suspends a spec after 3 consecutive blocks at or below zero. Run 112 quarters (44 turns); a third world whose cause stops at quarter 68. The 3 was set on development seeds 100-119 with the rule off (a block at or below zero: 7% in the world, 87% where the cause stops). Bars fixed before the run. Seeds 0-19, run once: factor suspended in 1 / 20 seeds of the world (bar at most 2; seed 18 at turn 35) and in 19 / 20 where the cause stops (bar at least 13; the other seed found no factor), 15 of them at turn 15, the earliest possible, the last at turn 31. The five earlier conditions hold: factor 19 / 20, no decoy pass, no-cause world 0 / 20, traces 49,726 / 49,726, active return after costs above zero in 19 / 20 (median net 1.36% of NAV over 44 turns, costs 24% of the gross). Where the cause stops the book loses a median 0.19% before and around the suspension; what the rule saved against never stopping was not measured |
| 4f. Control: what suspending saves where the cause stops | Measured (system v1.4.0, no rule changed) | Step 4e left this open. The world whose cause stops, run twice on seeds 0-19: as accepted, and with `--no-suspend` (Signal never sees the live record). Fixed before the run: suspending saves money if the net active return is higher with it in at least 13 of 20 seeds. Run once: higher in 18 / 20 (seed 1 found no factor and is equal in both arms; seed 12 is lower by 0.01% of NAV, its unsuspended scores having earned 0.26% gross by chance). Median net −0.19% of NAV with the rule, −0.41% without; median paired difference 0.19%. The saving is cost: median costs 0.17% against 0.34%, median gross −0.02% against −0.05%. Without the rule the refitted model keeps trading, in 17 of 19 seeds to the last turn (median 987 decisions against 652). Of the median 0.19% still lost, about 0.15% is lost in the 15 turns before the earliest possible stop (turn 15 counted from 0, as in step 4e); the rest comes from the four seeds that stop later and from the cost of restoring the book after the stop. The arm with the rule pays for that way back and the positions still open at the end of the other arm are not charged theirs, so the comparison leans against the rule |
| 5. ADR-0037 step 1: the stages reordered | Passed (system v1.5.0) | The Signal Forge (`signals`) no longer waits for the Studio and gives no verdict: `recipes`, `history`, `score`. The Studio (`explore`) calls it and owns the live check. Fixed before the run: the seven conditions give the same numbers as v1.4.0. Seeds 0-19, run once before the change and once after: `acceptance.json`, the per-seed summaries of all three worlds and the 60 ledgers (timestamps aside) are identical (F88) |
| 6. ADR-0037 step 2: a scripted PM, a knowledge layer, skills (ADR-0038) | Passed (system v1.6.0) | Before any acceptance run, five formulations failed on development seeds 100-119 (true skill approved in 0 to 11 of 20; in the first, the decoy skill in up to 9), F89. The one built: the event cause on top of the leverage cause, in the fourth quarter after a shock, 10 issuers a theme; a skill scored only where it fires, against the same issuers when it did not. Development seeds: true skill 18 / 20, decoy 0. Fixed before the run: nine conditions. Seeds 0-19, run twice with the same verdict (a review of the first run moved the skill's direction into its forecast, ADR-0038): true skill 18 / 20 (needs ≥ 13), decoy skill 0 (needs ≤ 2), no skill approved in the no-cause world, 16,342 insights and no record read ahead; factor 18 / 20, no decoy spec, no-cause world 0 / 20, traces 60,194 / 60,194, active return after costs above zero in 19 / 20 (median 2.32% of NAV, costs 16% of the gross), factor suspended in 0 / 20 and in 18 / 20 where the cause stops. The narrowed skill was approved in 10 / 20; the true skill lost its approval later in 1 of 18 and the narrowed one in 3 of 10; 10 of 60 views were followed by a downgrade. Limits: the skill alone can meet the active-return condition (seed 0 found no factor and earned 2.33%), the return is not split by source, and the Forge's leverage scores are biased upward by the event downgrades (F90) |
| 7. ADR-0039: edge over the reference, an account per source (half of step 5 of ADR-0037, brought forward) | Passed (system v1.7.0) | The "bias" of row 6 was not in the Forge: a logistic fit reproduces the rate of its rows, which rose from 5% to 6.9% a year, while Systematic Credit compared scores with constants built on 5%. On development seeds 100-105 the constant entry let through 6.0% of scores without shocks and 10.0% with them; the edge over the score's own reference lets through 7.6% in both (F91). The rule now trades on the edge; each underweight names its sources and Outcomes keeps their accounts. Fixed before the run: eleven conditions (10: the factor's own account above zero after costs in at least 13 of 20; 11: accounts sum to the book). Development seeds 100-119: all hold, factor's account 20 / 20. Seeds 0-19, run twice with the same verdict (a review found the accounts check never read the accounts and it was tightened; no trading rule changed): all hold; factor's account above zero in 18 / 20 (every seed that found it), largest gap 4.1e-16; the other counts as in row 6 (traces 59,946 / 59,946); median after costs 2.34% of NAV. Over the 20 seeds the leverage signal earned 0.290 of NAV before costs and paid 0.066, the true skill 0.206 and 0.013, the narrowed skill 0.031 and 0.002. The number of trades did not fall as row 6 guessed (median 3,972 decisions against 3,978): the turnover cap binds in 89% of turns (F92) |
| 8. ADR-0037 step 3: the Forge reads a spread series and a quarterly text (ADR-0040) | Passed (system v1.8.0) | The spread is leverage as the market sees it at the quarter end plus noise (not the true hazard, which would also carry the PM's theme); the text is a template whose share of unfavourable sentences follows the same change in leverage. Noise set once from a count of how many of the next four quarters' drivers each input shares with its feature (2.5 × 0.7 for the spread, 2.5 × 0.6 for the tone, 1.5 for the report), not searched. 27 recipes, 22 of them counted as decoys: the text's length is one by construction; the spread's volatility is independent of the 4-quarter change and only weakly related to the label (correlation 0.008 against 0.19 for the spread's change). Fixed before the run: spread-change and tone recipes each approved in at least 13 of 20 seeds, and no text changes its tone when its names and dates are masked. Development seeds 100-119 first: 20 and 20. Seeds 0-19, run once (5 minutes): spread 19 / 20, tone 20 / 20, 448,000 texts unchanged by masking, no decoy among 77 approvals; the other eleven conditions hold (factor 19 / 20, active return after costs above zero in 20 / 20). Two more inputs bought approval and, where a signal on the cause was already approved, no money: before costs the 20 seeds earn 0.554 of NAV against 0.527, but 0.502 against 0.502 in the 18 seeds where the leverage recipe is approved in both versions; the difference is two seeds that had no approved recipe. Where the cause stops there are four signals to withdraw: median 0.79% against 1.00% (F93, F94) |
| 9. ADR-0037 step 4: hypotheses, the agent catalogue and teams (ADR-0041) | Passed (system v1.9.0), after one failed development run | A hypothesis (signal or event) is the unit of work; a team is an ordered list of entries of a catalogue of seven scripted agents and is refused unless it holds the Evaluator before the Reporter; each team's hypotheses are one family, and one no agent forecast is still registered and ends as failed. Four teams a seed: Signal Search (27 trials), Skill Audit (3), Event Impact Study (2: `event-energy` true, `event-trade` decoy; an approved one fires insights and trades as a skill does), and a team the PM picked for a question on rates (1; an answer, never traded; a picked team may not hold an agent that proposes hypotheses). Condition 13 fixed before the first run. Development seeds 100-119 at the world of v1.8.0: teams complete in 60 of 60 runs, `event-energy` approved in 11 of 20, which fails: with 10 issuers and a hazard of 0.3 a shock hits 2 or fewer of them 38% of the time and counts against the hypothesis. The owner chose to change one world parameter, the hazard, to 0.5 (5.5%), estimated once and not searched; the same seeds then give 17. Seeds 0-19, run once (7 minutes): teams complete in 60 of 60, `event-energy` 16 of 20, decoy 0, no-cause world 0, the question answered yes in 19; the other twelve conditions hold (the leverage recipe is withdrawn although its cause holds in 2 seeds, which is the bar). The world changed, so the book's 0.780 before costs is not comparable with v1.8.0's 0.553 (F95, F96) |
| 10. ADR-0037 step 5b: Systematic Credit in seven parts, a cap on a theme's active weight (ADR-0042) | Passed (system v1.10.0); the book earns about half | The seven parts are functions of `invest.py`. The risk model scales each theme's target weights by one factor so their sum is at most 2.5% of the book, half a turn's turnover: a convention, because a wrong underweight loses nothing but its trading in this world, so no loss can size the cap. The cap holds after execution because the book moves toward a target inside it by one factor and no link arrives after the first turn. Condition 14 fixed before the run: no theme above the cap at any turn of any run, read from the book Outcomes builds from the decisions' sizes, and the cap binds in at least one seed. One value, not searched. Development seeds 100-119: all fourteen hold; book before costs 0.404 against 0.723 on the same seeds at v1.9.0. Seeds 0-19, run once: all fourteen hold; largest theme weight 2.5%; the limit scaled a target in 89% of turns, in all 20 seeds; before costs 0.403 of NAV against 0.780, costs 0.088 in both, median after costs 1.67% against 3.43%, above zero in 20 / 20; the PM's skill earned 0.097 against 0.254 (F97). Same world and seeds, so the two can be compared |
| 11. ADR-0043: the loop as a core and four rings | Passed (system v1.11.0): all rings equal v1.10.0; the core holds its nine conditions | `run_seed` and `accept` take `rings`; the core is the default. Fixed before the runs: with all rings on, seeds 0-19 give the verdict and run summaries of v1.10.0; the core holds conditions 1 to 7 and 11 at their bars. All rings: equal in every field. Core, development seeds 100-119: factor 17 / 20, all conditions hold. A review then found that one ring alone could pass unchecked: condition 13 is split when its two rings are not both on, which gives the core a ninth condition (every trial registered and ended), condition 10 applies with any ring that adds a source, and `accept` refuses runs of other rings; both configurations were run again with equal results. Core, seeds 0-19: factor 16 / 20, no decoy among 16 approvals, no-cause world 0, traces 40,521 / 40,521, above zero after costs in 16 (median 1.22%), withdrawn although the cause holds in 2 (the bar), withdrawn where it stops in 16. The factor's p-values are those of the all-rings run, where it passes in 20: alone among 22 it needs 0.0045, fourth among 27 it needs 0.0148 (F98) |
| 12. ADR-0044: a scorecard in a PM's units | Done (system v1.12.0): results equal v1.11.0; no condition added | `learn.scorecard` reads a run's turn log into active return, tracking error, information ratio, maximum drawdown, turnover and cost share; `run.scoreboard` sets the seeds side by side in `scorecard.json`. Written before the run: an information ratio too high to believe, a drawdown near zero. Core, seeds 0-19 (development seeds 100-119 first): the verdict and 60 summaries equal v1.11.0; information ratio 1.42 (0.78 to 1.82) in the 16 seeds with a book, tracking error 0.078% a year, largest drawdown 0.143%, turnover 19.7% a year against a limit of 20%, the limit scaling the trades in 608 of 704 turns, cost share 25%. From yearly sums the ratio is 1.11: the quarters are autocorrelated (0.20). Where the cause stops: -0.54, and -0.155% over the 11 years. A review corrected four claims before the commit. [Report](flywheel/reports/v1.12.0.md), F99 |

## Design for v1.5 to v1.10 (ADR-0037, order changed by ADR-0039)

Accepted, built step by step; the Progress table says how far. Step 2 was built with three
changes decided in ADR-0038: downgrades rise above 5% a year, the event cause falls in the
fourth quarter after a shock (not over the year after it) on 10 issuers a theme, and one true
skill names both real themes. ADR-0039 brought the attribution half of step 5 forward (step 5a) and moved
Systematic Credit's thresholds from a probability to an edge over the score's reference. Sections 3 to 6 above describe
what is built. Stage names from here on: Knowledge Engine (`know`), Signal Forge (`signals`),
Autonomous Agent Studio (`explore`), Systematic Credit (`invest`), Outcomes (`learn`).

**In plain words:** the Forge becomes a workshop that makes any signal on its list without
waiting for permission, and the Studio's agents take signals off its shelf to test ideas. A PM
tells the platform what they know; the Knowledge Engine files it as rules, links and views, and
the same examiner that tests signals tests the PM's rules. The trading stage gets the usual names
for its parts, and the two parts it lacked.

### The loop and the person

```mermaid
flowchart LR
  K["1 Knowledge Engine<br/>facts, links, insights"] --> F["2 Signal Forge<br/>forecasts for any recipe"]
  F --> S["3 Autonomous Agent Studio<br/>verdicts on hypotheses"]
  K --> S
  S --> C["4 Systematic Credit<br/>decisions with reasons and costs"]
  C --> O["5 Outcomes<br/>what happened a year later"]
  O --> K
  PM(["PM"]) -->|"notes: rules, links, views"| K
  K -->|"insights"| PM
  PM -->|"questions, choice of team"| S
  S -->|"research answers"| PM
  C -->|"decisions with reasons"| PM
```

| Touch point | The PM | The platform | In the prototype |
|---|---|---|---|
| Provides | States a rule of thumb, a link or a view on a name | The Knowledge Engine digests each note into a skill, a link or a view, keeping the note and its date | A scripted PM writes dated notes; some are true, some are not |
| Receives | Reads insights as they fire | Each insight names the issuer, the skill, the evidence path and a suggested action | One report per turn |
| Asks | Poses a question and picks a team | The team returns a verdict with its evidence | A hypothesis and a team are entries in a file |
| Oversees | Reads each decision with its reasons, rail checks and cost | Nothing trades without a recorded reason | Built (v0.3.0) |

One rule: **a PM's insight is a hypothesis until it is tested.** It is stored and shown at once;
it moves the book only after the Evaluator has approved its skill, and it keeps a live record
afterwards like a signal. A view on one issuer is recorded and graded, never traded.

### Target architecture

```mermaid
flowchart BT
  subgraph L0["L0 Mock World"]
    W1["financials, ratings, returns"]
    W2["macro themes, exposures, market events"]
    W3["bond spreads, short texts"]
    W4["scripted PM: dated notes"]
  end
  subgraph L1["L1 Store and kernel"]
    ST["PIT store, append only"]
    KN["clock, fit, Evaluator and ledger"]
  end
  subgraph L2["L2 Knowledge Engine"]
    DG["digest: notes into skills, links, views"]
    KL["knowledge layer: issuer, theme, event, links"]
    PB["PM playbook: skills that fire insights"]
    DG --> KL --> PB
  end
  subgraph L3["L3 Signal Forge"]
    RC["recipes: bond time series, text, financials"]
    FC["forecast history and scores"]
    RC --> FC
  end
  subgraph L4["L4 Autonomous Agent Studio"]
    CAT["agent catalogue"]
    TM["teams: predefined or picked"]
    VD["verdicts, live check"]
    CAT --> TM --> VD
  end
  subgraph L5["L5 Systematic Credit and Outcomes"]
    INV["universe, alpha, risk, cost, construction, execution"]
    OUT["outcomes and attribution, written back to L1"]
    INV --> OUT
  end
  L0 --> L1 --> L2 --> L3 --> L4 --> L5
```

### Components

| Component | Design | Tested by | Not doing |
|---|---|---|---|
| Knowledge Engine | **Layer:** nodes (issuer, macro theme, market event), links (`exposed_to`, `hits`), each with `available_at`. **One query:** `reach(event, t)` returns the issuers an event reaches and the path to each; the path is the evidence. **Digest:** a note becomes a skill (trigger, condition, suggested action), a link or a view, keeping its source and date. **Playbook:** the skills, held as data. **Insight:** one firing of a skill: issuer, skill, evidence path, suggested action. Outcomes resolves each insight after a year; the engine keeps each skill's record | The true skill is approved in at least 13 of 20 seeds, the skill on the decoy theme in at most 2; no insight's path holds a record published after the insight's date | Extracting the graph from documents, entity resolution, a graph database, trading on a view |
| Signal Forge | Independent of the Studio. `recipes()` lists what it can make; `history(recipe, t)` gives the recipe's walk-forward forecasts known at t; `score(recipe, t)` gives today's probability per issuer. Three recipe families: bond time series (spread change, momentum, volatility), text (a tone score from a scripted extractor, also run with names and dates masked), financial fields. No verdicts and no retirement | Step 1: the seven conditions unchanged. Step 3: the spread recipe and the tone recipe each approved in at least 13 of 20 seeds, decoys at most 10% of approvals | Models beyond the logistic fit, combining signals, real text, embeddings |
| Autonomous Agent Studio | The unit of work is a **hypothesis**: a statement, a prediction that can fail, and its test. Two kinds: signal ("this recipe predicts downgrades") and event ("after this kind of event, exposed issuers are downgraded more often"). **Catalogue** of seven agents: Idea, Knowledge Retriever, Event Reader, Signal Builder, Analyst, Evaluator, Reporter. **Predefined teams:** Signal Search, Event Impact Study, Skill Audit. **Pick your own:** any list of catalogue entries with the Evaluator before the Reporter; any other list is refused. Outputs: an approved signal or skill, a research answer, a note back to the Knowledge Engine. The Evaluator checks each approved item's live record every turn and withdraws approval after three bad blocks (ADR-0036) | The three teams and one picked team run with every trial registered; a true event hypothesis is approved in at least 13 of 20 seeds; in the world with no cause at most 2 of 20 seeds approve anything | Agents that write code or negotiate, a team builder inside the prototype, ranking of agents |
| Systematic Credit | Seven parts, below | The theme cap is never breached; the accounts sum to the book in every seed and turn | An optimizer, a factor covariance matrix, bond-level duration, liquidity-dependent costs, overweights |
| Outcomes | Resolves insights and views as it resolves scores and decisions; computes the attribution accounts | With the two rows above | |
| Mock World | Three macro themes, each issuer exposed to one; dated shocks; for a year after a shock on two themes, exposed issuers are downgraded more often, and the third theme is a decoy. A spread per issuer that moves with its true downgrade chance plus noise (built in ADR-0040 as the quarter's leverage plus noise: the hazard itself would also carry the event cause). One templated text per issuer and quarter, public at quarter end, 45 days before the financials, whose tone follows the change in leverage. A scripted PM who knows nothing the world has not published. Downgrades stay at 5% a year | Each new input has a planted truth and a decoy | |

**Systematic Credit, in the usual parts of a systematic process:**

```mermaid
flowchart LR
  U["1 Universe"] --> AL["2 Alpha model"]
  AL --> PC["5 Portfolio construction"]
  RK["3 Risk model"] --> PC
  TC["4 Cost model"] --> PC
  PC --> EX["6 Execution"]
  EX --> AT["7 Attribution"]
  AT -.-> AL
```

| Part | Its job in any systematic process | At v1.4.0 | Design |
|---|---|---|---|
| 1 Universe | Which bonds may be held | All 200 issuers, equal benchmark weight | Named |
| 2 Alpha model | One expected view per issuer from every approved forecast | The highest downgrade probability across approved specs | Also reads insights of approved skills, each counted as a probability equal to its skill's measured downgrade rate |
| 3 Risk model | The risk an active position adds and where it is concentrated; in credit usually duration times spread, limited by issuer and sector | Missing; a per-name limit only | New: active weight per macro theme, with one rail capping it |
| 4 Cost model | The cost of each trade | 10 bp per leg | Named |
| 5 Portfolio construction | Views into target weights under risk, cost and constraints; usually an optimizer | Enter when the edge over the reference is above 0.05, restore below zero, freed weight spread evenly | Named; reads the theme cap. No optimizer |
| 6 Execution | Target weights into trades the market can absorb | Trades scaled together when they exceed 5% of the book | Named |
| 7 Attribution | The book's active return and cost split among the sources of each position | Missing; only the book's total | New: one account per spec and per skill, summing to the book each turn; computed by Outcomes |

### Contracts after the design

| Arc | At v1.4.0 | After |
|---|---|---|
| PM → Knowledge Engine | none | `Note`, digested into `Skill`, link or `View` |
| Knowledge Engine → Forge, Studio | `Context` | `Context` gains links; `Skill`, `Insight`, `View` |
| Knowledge Engine → Studio | `SpecRecord` (to Signal) | `SpecRecord`, read by the Studio's live check |
| Forge → Studio | none (the arc ran the other way) | a recipe's forecast history |
| Studio → Systematic Credit | `PassedSpec` (to Signal) | the approved specs and skills; the Forge's `Score` for each approved spec |
| Systematic Credit → Outcomes | `Decision` | unchanged |
| Outcomes → Knowledge Engine | `Trace`, score outcomes | also insight and view outcomes, attribution accounts |

### Build steps

| Step | What | Acceptance, fixed before the run | System |
|---|---|---|---|
| 0 | Site: the new order, the PM, the parts of each stage | Read the pages | unchanged |
| 1 | Reorder the code: Forge independent, Studio calls it and owns the live check | The seven conditions give the same numbers as v1.4.0 | v1.5.0 |
| 2 | Scripted PM, digest, knowledge layer, playbook; insights resolved and, once approved, traded | 8: true skill approved in at least 13 of 20, decoy skill in at most 2. 9: no insight reads ahead | v1.6.0 |
| 5a | Edge over the reference; one account per source (ADR-0039) | 10: the factor's own account above zero after costs in at least 13 of 20. 11: accounts sum to the book in every seed and turn | v1.7.0 |
| 3 | Forge reads spreads and text (ADR-0040) | 12: spread recipe and tone recipe each approved in at least 13 of 20, and no text changes its tone when masked; decoys at most 10% of approvals is condition 2, which counts the new decoys | v1.8.0 |
| 4 | Studio: hypothesis, catalogue, three teams, pick your own (ADR-0041) | 13: four teams run with every trial registered; a true event hypothesis approved in at least 13 of 20, the decoy one in at most 2, and none in more than 2 seeds of the world with no cause | v1.9.0 |
| 5b | Systematic Credit in seven parts; the risk model (ADR-0042) | 14: no theme's active weights above the cap at any turn of any run, and the cap binds in at least one seed | v1.10.0 |

From step 2 the world draws more random numbers, so seeds 0-19 are new worlds; conditions 1 to
7 are rerun on them with their bars unchanged. Parameters are set on development seeds 100 and
up, and the run time is stated before each run.

| Risk | Why | Answer |
|---|---|---|
| A higher bar | Benjamini-Hochberg is stricter as recipes, skills and hypotheses are added | Each team's trials are one family; checked on development seeds first |
| Too few events | An event hypothesis needs enough shocks in 112 quarters | The shock rate is set on development seeds; if 112 quarters is too short it is said before the run. It was (ADR-0041): at a hazard of 0.3 a hypothesis on one theme of 10 issuers was approved in 11 of 20 development seeds, said before any run on seeds 0-19, and the hazard was raised to 0.5 |
| A truth that is too easy | A spread built from the true hazard could make every other input pointless | The noise is set so the spread recipe alone does not make the tone recipe redundant; the number goes in the step's record. Built (ADR-0040): the spread is leverage as the market sees it plus noise, not the hazard; its 4-quarter change has correlation 0.70 with the cause and the tone 0.59; both recipes are approved and each one's positions pay for themselves, but where the leverage recipe was already approved the book earns the same before costs as it did with that recipe alone |

## The core and its rings (ADR-0043, system v1.11.0)

After the five build steps the loop is read as a core and four rings. The core is what a
systematic process cannot do without; a ring is a part added on top, run only when it is
named (`--rings`), with its own acceptance conditions. The core is the default.

```mermaid
flowchart BT
    subgraph CORE["Core: runs by default, 9 conditions"]
        direction BT
        T["Time: the store cut at t (condition 4)"]
        C["Counting: 22 recipes on the financial fields, one judge (1, 2, 3, trials of 13)"]
        E["Economics: the book, its limits and its costs (5)"]
        A["Accounting: one account per source (11)"]
        F["Feedback: outcomes a year later, withdrawal (6, 7)"]
        T --> C --> E --> A --> F
    end
    R1["Ring inputs: spread and text recipes (12, 10)"]
    R2["Ring pm: skills, links, views, a question (8, 9, 10, part of 13)"]
    R3["Ring events: the Event Impact Study (9, 10, part of 13)"]
    R4["Ring theme-cap: a cap on a theme's weight (14)"]
    CORE --> R1
    CORE --> R2
    CORE --> R3
    CORE --> R4
```

| The process cannot do without | Why | In the core | Checked by |
|---|---|---|---|
| Time | A result that read the future cannot be repeated when the future is not yet known | `store.as_of(t)` under every stage | 4 |
| Counting | Among enough tries one passes by luck; only the count tells luck from skill | The ledger and `judge_family` | 1, 2, 3, and every trial registered and ended (from 13) |
| Economics | A position is worth holding only for what it earns after what it costs | `invest`: threshold from the cost of a round trip, two limits, costs | 5 |
| Accounting | A return nobody can attribute cannot be learned from | `learn`: one account per source, summing to the book | 11 |
| Feedback | A cause can stop; only outcomes show it, and they arrive late | `learn` writes outcomes back; the Studio withdraws | 6, 7 |

A ring that is off leaves no trace in the run (ADR-0043): nothing is computed and then
ignored. Rule for what follows: a change to the core is made and accepted with the rings off;
a ring is switched on again, and its conditions run again, once the core under it has settled.
Each minor version has a report under `docs/design/flywheel/reports/`.

## The scorecard: the book in a PM's units (ADR-0044, system v1.12.0)

The acceptance conditions say whether the process can be trusted. The scorecard says what the
book did, in the units of the person who would run it. It reads the turn log and nothing
else, is computed for every run, and is measured, not judged: it adds no condition.

| Measure | Definition | In `scorecard.json` |
|---|---|---|
| Active return | Mean quarterly active return after costs, times 4 | `active_return` |
| Tracking error | Sample standard deviation of the same, times sqrt(4) | `tracking_error` |
| Information ratio | Active return over tracking error; undefined for a book that never moved | `information_ratio` |
| Maximum drawdown | Largest fall of the cumulative active return from its highest value so far; the path starts at zero | `max_drawdown` |
| Turnover | Traded weight per year, one way | `turnover` |
| Cost share | Costs over the active return before costs; undefined unless that is positive | `cost_share` |

A quarter's return after costs is the return of the book held over the quarter that ended
minus the cost of the trades made at its end. The first use, on the core (seeds 0-19): an
information ratio of 1.42 in the 16 seeds with a book (1.11 when computed from the 11
yearly sums), a tracking error of 0.078% a year over all 20, and the turnover limit scaling
the trades in 86% of turns. That trading, not risk, holds this book back is a hypothesis:
no run was made with another limit.

## Why these choices

| Choice | Reasoning from first principles | Revisit if |
|---|---|---|
| Walking skeleton before any deep stage | A loop's value appears only when it closes; a deep stage with no consumer cannot show whether its output is usable. The skeleton also fixes the contracts before internals depend on them. | A stage cannot be stubbed without making the turn meaningless. |
| Mock world with one planted cause and pure noise | On real data the right answer is unknown, so a pass cannot be told from luck or leakage. With a planted cause, finding it and rejecting noise is checkable. | The mock world becomes so simple that every method passes; then add a harder cause. |
| Own judge, 80-quarter run (system v1.1.0, ADR-0034) | Evidence about a slow cause is counted in independent time blocks of one label horizon, and a sign-flip test cannot go below 1 / 2^B: 40 quarters gave 3 or 4 blocks, so nothing could pass. 80 quarters with the first turn at quarter 68 gives 13 or 14. A prototype is worth its speed of change, so it carries the 200 lines of judge it uses instead of the platform's referee and checks. Cost: two implementations of the same two tests. | The two implementations drift in what they pass; or the overlap of labels across neighbouring blocks (a decision at the end of one block has a label window reaching three quarters into the next) is shown to move the sign-flip test's error rate, which assumes independent blocks and has not been measured here. |
| Live record in blocks, 3 in a row to suspend, 112-quarter run, a world whose cause stops (ADR-0036) | A stop rule makes two kinds of error and needs a world for each: one where the signal still works (false stops) and one where it has died (missed stops). Live evidence is counted in the judge's unit, blocks of one label horizon: 200 scores of one date are one block. With a block at or below zero 7% of the time when the cause holds and 87% when it has stopped (development seeds), three in a row is rare in the first case (about 8 windows × 0.07³) and near certain in the second. Counting signs needs no variance estimate from a handful of blocks. 112 quarters give 10 live blocks. The 3 and the two bars (2 and 13 of 20) are conventions set before the acceptance run. | A cause that weakens without stopping matters; a suspended spec should be able to return; false stops on fresh seeds exceed the bar. |
| Separate package, reusing `common.pit` and p2 (until system v1.0.0) | The prototype changes daily and must not break the real-data pipelines; reusing the PIT layer and the referee keeps one invariant and one referee instead of copies that drift. | p2 cannot score an event-probability signal even with a thin adapter. |
| Scripted agents behind the LLM interface | A script makes the skeleton deterministic and free to run, so a failure points at the loop, not at a model. The same interface lets the Idea agent swap to an LLM without touching other stages. | The scripted Idea agent hides a contract problem only an LLM would expose. |
| Command line and JSON only | Nothing in the first turn reads a page; JSON reports are what a later page would render anyway (Design 07: the site computes nothing). | The prototype needs to be shown to readers who will not run it. |
| Downgrade only | One event type is enough to close the loop; a second adds a target and a label pipeline without testing anything new about the loop. | The skeleton passes; call / tender then tests a second target. |
| 200 issuers × 40 quarters, 5% annual downgrades (80 quarters in a run since ADR-0034, about 200 downgrades) | About 100 downgrades: enough events for a logistic fit to separate a strong factor from noise, small enough to run 20 seeds in minutes. A convention. | Power is too low to pass the real factor in 13 of 20 seeds. |
| Mock world parameters: b = 6.0, a = −7.8834, step sd 0.25, start level N(3, 1) | With a quarterly step sd of 0.25 the 4-quarter change has sd 0.5, so b = 6.0 multiplies the downgrade odds by e³ ≈ 20 per sd: a cause a demonstration finds plainly. The signed-off b = 2.0 (odds × 2.7 per sd) gave Explore's strict whole-family p2 judgement too little power at 12 test dates (6-17 of 40 held-out seeds, F68-F71); b = 6 was the strongest of {4, 5, 6} measured on held-out seeds (31 / 40, decoys 1.9%, F72), a recorded world revision (ADR-0029). a is solved numerically so the mean hazard gives 5% a year at that b (a test checks the implied rate). Decoys use the same walk and scale, so a spec cannot tell them apart by their distribution, only by their link to downgrades. All are conventions. | The real factor passes trivially in every seed with every method (lower b), or a deepened stage needs a subtler cause. |
| The LLM Idea agent sees field names and one line each, no world data, and must name at least 2 negative controls (ADR-0030) | The step shows one concept: the agent proposes from its prior and the referee decides. A prompt with no world data gives the same proposal for every seed, so one cached call serves the run and no seed can leak into the proposal. The name `net_leverage` gives the cause away to any credit prior, so this step does not test discovery; the controls keep the false-discovery check exercised when the agent's own choice would skip the decoys. The number 2 is a convention. | Discovery itself has to be shown: then hide the names or give the decoys plausible false descriptions. |
| Neutral decoy names (`field_01` to `field_10`) | A name like `noise_03` would tell the later LLM Idea agent which fields to skip, so a pass would test the name, not the loop. | The LLM Idea agent needs plausible names to propose anything; then use invented names with no real-world meaning. |
| Store rejects a reused source id or a back-dated record; a correction is a new record | An update in place, or a record added later with an earlier `available_at`, would let a later read show a value that was not known at the earlier time; append-only at a clock time keeps every past `as_of(t)` reproducible. | A stage needs revised financials; then add a revision record type with its own `available_at`. |
| The cause is public before its effect (quarter-q downgrades driven by the change to q−1, dated after its report) | A rating action can only react to financials already published. If the cause were published after the downgrade, only a model with look-ahead could learn it well, and acceptance would reward the leak. Measured after the fix (`scripts/flywheel_honest_power.py`, 20 seeds, one in-sample fit per seed on point-in-time features, decision at each quarter end): median clustered t = 3.5, real factor passes 18 / 20 at \|t\| > 1.96 in the b = 2 world, exactly the first acceptance bar. At a true pass rate of 0.90, P(≥ 18 / 20) is only 0.68, and a correction for 22 specs would lower it further. b = 2.0 is fixed before step 3 runs; any later change is a world revision with its own journal entry and finding, never tuning until the method passes. Step 3 measured that rate below 0.90 and the revision happened before the acceptance run: b = 6 (ADR-0029, F72). | Step 3's evaluator gives a pass rate below 0.90 for the real factor: raise b as a recorded world revision before the acceptance run, not after a failure. |
| Scoring corrects for clustering and overlapping labels; a b = 0 world is checked | Random-walk fields barely move between quarters and 4-quarter labels overlap, so ordinary standard errors are far too small: in the same simulation the ten decoys pooled (200 null trials) passed 22% with ordinary errors and 4% with issuer-clustered ones; the b = 0 world's 25% vs 15% is only 20 trials each and within noise of the decoys. A noise rate is only meaningful if the null world gives about the nominal rate. | The b = 0 world passes at about 5% with the real evaluator; then the check can run less often. |
| Traces go into the PIT store | Know must see a trace exactly when it is resolved and never before; storing it as a record with `available_at` = resolution time gives that through the one `as_of` rule, with no second path to check. Learn resolves at the start of turn t+4, before Know reads the store at t+4, so that turn's Context already holds the trace and no read at t changes later in the turn (the run checks it present at t+4 and absent at t+3 in the Contexts the loop built). | A stage needs traces that the store's columns cannot hold. |
| Explore judges a family whole, once | Benjamini-Hochberg across a family is only valid if every member is in it; registering specs as each gets enough history would close the family with some missing, or judge early members against a smaller N. Each spec is one trial, so a rerun or a later turn never retries it. 12 labelled dates (8 before the first test block, 4 to test) is the smallest walk-forward with one test year; the judge purges a training row whose label is not resolved strictly before the test block's first decision date, so the first fold fits on 4 dates, one quarter staler than Signal's fit: the conservative side, and the purge is the same rule the platform's referee applied. A crash after registration fails every open trial and closes the family, so it still counts. | The LLM Idea agent proposes specs over many turns; then one family per proposal batch. |
| First turn at quarter 28, Explore judges then (until system v1.0.0; quarter 68 of 80 since ADR-0034, with 13 or 14 blocks of 4 test dates) | At quarter 28 every spec has 20 labelled decision dates (the change transform needs 5 quarters of history, the label 4 more), so walk-forward has 12 test dates; later turns still leave decisions at t ≤ 35 resolvable by quarter 39. A convention. First run (step 2, 20 seeds): the real factor passes in 6 of 20 (acceptance needs 18), decoys in 12 of 400 trials (3%), and all 632 resolved traces are in the Context at t+4, none earlier; power, not the null rate, is what step 3 must fix, as a recorded trial or world revision. | Step 3's measured power or null rate; any change is a recorded trial, not tuning. |
| Invest: enter above 0.10, restore below 0.05, full underweight, turnover cap 5%, cost 10 bp (the two levels are edges over the score's reference since ADR-0039: next row) | A trade is worth making when what it is expected to save exceeds what it costs. Leaving the benchmark and returning is two trades of two legs: 4 × 10 bp = 0.4% of the position. A downgrade avoided saves 8%. So the underweight pays when the probability over the score's horizon exceeds the base rate (5%) by 0.4% / 8% = 5 points (at the 25 bp of steps 4a to 4c: 12.5 points, entry 0.175). Once underweight, holding is free, and it loses only when the name is safer than average, so the exit is the base rate. Between the two the book does not trade. The single threshold of 0.10 (twice the base rate, a convention) traded names that could not pay for their round trip: at 25 bp costs took 72% of the gross under that rule and 35% under this one. A full underweight (active weight −1/N) needs no sizing model. The cap (10 full underweights at N = 200) and 10 bp are conventions (25 bp until system v1.3.1, lowered by the owner's choice); the base rate and the loss are assumptions equal to the mock world's parameters. | The cost or the loss changes (the entry moves with 4 × cost / loss); on real data both are estimates with error; sizing by probability replaces the full underweight. |
| Systematic Credit compares a score with its own reference, not with a constant; a position belongs to the sources that opened it (ADR-0039) | An underweight is funded by the other names, so it saves the loss times the name's probability in excess of theirs: a difference, not a level. A logistic fit reproduces the event rate of its rows, so when a second cause raised that rate from 5% to 6.9% every score rose with it and a constant entry let through two thirds more of them (6.0% to 10.0% of scores on development seeds; the edge lets through 7.6% in both worlds). The reference travels with the score, so the rule holds whatever causes the world has. For the split: a fully invested book's active return is exactly the sum over names of active weight × (name's return − book's return), so dividing the weights among owners divides the return with nothing left over. Rerunning the book without each source does not sum, because the runs interact through the turnover cap. Equal shares between sources that open together, and no share for a source that arrives later, are conventions. | A cause whose rate differs between groups the Forge can see (the reference should then be the group's rate); accounts used to size or withdraw a source (then the convention matters and needs its own test). |
| Active return of a fully invested book, both legs costed (ADR-0035) | A forecast is worth what the decision it changes earns after the cost of the change. If proceeds sat in cash, an underweight would give up 1.25% carry for certain and pay only above a 15.6% quarterly downgrade probability: that measures the funding choice. Spread over the other names, the active return is what the underweighted names earned against the rest, which is the signal's ranking. The funding leg is a real trade, so it is costed. | Invest gains sizing or an optimizer; or the rate over fresh seeds is unstable. |
| Acceptance as rates over 20 seeds, outcome checked at t+4 | One seed's pass or fail is luck; a 4-quarter outcome is not known sooner than four turns later, so an earlier check would need look-ahead. 13 / 20 is set from the held-out pass rate 0.775 (P(≥ 13 / 20) ≈ 0.93), so a failure points at the loop, not at luck; the null-side 5% bars are what guard against false discovery and did not move (ADR-0029). All conventions. Since ADR-0034 the null side is counted per family, the unit the family test controls (F77): decoys at most 10% of passes, at most 2 of 20 no-cause seeds with a pass. | The rates are unstable across reruns with new seeds. |
| Forge before Studio, and no verdict in the Forge (ADR-0037) | A tool a researcher can pick up must work without asking the researcher's permission first; and one judge is only one if nothing else approves or retires. So the maker runs for any recipe and the Studio alone decides, before go-live and after. | A recipe is so expensive to make that it must be gated; then the gate is a budget, not a verdict. |
| A PM's insight is a hypothesis until tested (ADR-0037) | What a PM knows is a claim about the world like any other; exempting it from the referee would make a second, untested path to the book. Storing it at once and trading it only after a verdict keeps the PM's knowledge visible and the book honest. | PMs will not provide notes unless they act at once; then show the untested insight more prominently, still without trading it. |
| Skills, teams and the playbook are data, not code (ADR-0037) | A PM must be able to read and change a rule, and a team must be checkable before it runs (is the Evaluator in it?). Both need the thing to be a record. | A skill needs logic the template cannot express. |
| Systematic Credit keeps its threshold rule; the risk model is a theme cap (ADR-0037) | An optimizer needs a covariance matrix and a risk aversion, and the mock world gives no ground for either: they would be parameters chosen to look right. A cap on active weight per theme is the smallest risk model that can be breached and so can be tested. | The world gains a factor structure with a known covariance. |
| The theme cap is half a turn's turnover, 2.5% of the book, met by scaling a theme's weights by one factor; issuers linked to no theme have no group cap (ADR-0042) | Issuers of one theme are downgraded by the same shocks, so a wrong call on the theme is wrong on all of them at once; issuers linked to no theme share no cause the book knows of. In this world every issuer earns the same carry, so a wrong underweight costs only its trading: no loss exists to size the cap from, and searching for the value that costs least return would be a tuning. Tying it to the turnover limit gives a number with a reason (a theme bet can be closed in one turn with half the turn's trading left); the half is a convention. One factor for the whole theme chooses nothing among its names, so the risk model adds no second alpha rule. | Issuers that differ in loss on downgrade (cap risk, not weight); links that arrive during the run (the book could then sit above the cap); a measured cost of a wrong theme call. |
| The event cause sits on top of the leverage cause, in few issuers, at a fixed lag (ADR-0038) | Evidence for a rate difference grows with n × difference², and 200 issuers at 5% a year give ten downgrades a year: inside that total a second cause starves the first, and the same extra downgrades are worth more evidence in 10 issuers hit hard than in 66 hit lightly. A fixed lag makes every day the skill fires see the whole effect and no other day see any of it, so a block of dates at the edge of a shock is not evidence against a true skill. | A skill must be tested where the lag is unknown; then the forecast needs the time since the event. |
| A skill is scored only where it fires, against the same issuers when it did not (ADR-0038) | A skill claims something about the cases it flags and nothing about the rest. Against the rate of all issuers, belonging to a theme is itself information, and a rule on the decoy theme passed in up to 9 of 20 development seeds for saying its issuers are safer. Against the same issuers on the other days, only the event can make the difference. | A skill is meant to rank issuers, not to flag them. |
| An approved skill's insight is a score (ADR-0038) | Systematic Credit already turns a probability into a trade after costs, and Outcomes already keeps a live record per score. Counting an insight as the rate measured where its skill fired reuses both, so a skill is traded, recorded and withdrawn by the rules a signal obeys and no second path to the book exists. | Insights should size positions differently from signals. |
| The spread is leverage as the market sees it, not the hazard (ADR-0040) | A price differs from a financial statement in when it is known and how noisy it is. A spread built from the true hazard would also carry the event cause, including the theme only the PM knows, and would make every other input a worse copy of it. So the spread follows the quarter's leverage, public 45 days before the report, and its 4-quarter change is the cause plus noise | The new inputs should read a cause of their own, or the spread should price shocks |
| Noise of the spread and the tone from the drivers they share (ADR-0040) | A decision at t is labelled by the next four quarters, whose hazards are driven by the 4-quarter changes to t, t+1, t+2, t+3. The report at t knows the change to t−1 and shares 3, 2, 1, 0 of the four quarterly steps with them: 1.5 drivers' worth. A series public at t shares 4, 3, 2, 1: 2.5, times its correlation with the change. 0.7 for the spread gives 1.75, a little more than the report; 0.6 for the tone gives 1.5, the same. Set once; the correlations are conventions | An input is meant to be much better or much worse than the report |
| Volatility and text length are the new decoys (ADR-0040) | A decoy should be unrelated to the cause by construction. Filler sentences are drawn independently, so length is. For Gaussian moves that each have the same covariance with their sum, the moves less their mean are independent of the sum, so volatility is independent of the 4-quarter change to the decision date (measured on 129,600 rows: correlations with it and with its square between −0.007 and 0.009). It is not independent of what follows: later changes contain the window's last steps and the hazard is convex, which gives it a correlation of 0.008 with the label. It is counted as a decoy, the strict side | The moves are made non-Gaussian, or volatility is meant to carry information (a hazard that rises with uncertainty) |
| The masked variant is an invariant, not a second recipe (ADR-0040) | Masking tests whether a reader recognises the company or the period. A reader that counts words from a fixed list cannot, so its masked forecast is the same number (the store's `value` column now holds numbers and texts): as a second recipe it would put one trial in the family twice and split every position between two names for one source. The run checks on every text that masking leaves the tone unchanged, which is where a reader that can recognise names would first fail | A language model or any reader with memory replaces the word list: then both variants are forecast and compared |
| A team is data and is checked before it runs; the Evaluator registers whatever the team took up (ADR-0041) | A verdict is only as good as the count of what was tried. If teams may be any list of agents, the count must not depend on the list: so every hypothesis is registered before its forecast exists, and one that no agent forecast ends as failed instead of vanishing. A list of names can be refused before it runs; code can only be read | Agents become language models that choose their own next step: then the check must be on what they did, not on the list |
| An approved event hypothesis trades; an answer to a question does not (ADR-0041) | A rule the Studio found is a claim of the same kind as a PM's skill and should be held to the same account and the same live check. A question is the PM asking, not the PM instructing: trading on its answer would give curiosity the weight of a tested rule | A PM wants an answer acted on: then it is a skill, and goes in the playbook |
| Shock hazard 0.5, not 0.3 (ADR-0041) | An event hypothesis is tested by events. With 10 exposed issuers at 0.3 a shock hits 2 or fewer with probability 0.38, and such a shock scores worse than the reference; with about 8 shocks in the tested span the sign-flip test often cannot reach 0.025 whatever the effect (11 of 20 development seeds). At 0.5 the probability is 0.055 (17 of 20). Measured on the saved forecasts, 14.8% of yearly blocks with a firing counted against the hypothesis at 0.3 and 5.9% at 0.5; in some seeds the issuer test on 10 clusters is the one that binds. One value, a rough estimate, tried after a failed run and counted as a tuning trial | The judge counts events instead of yearly blocks; themes get more issuers; the world gets more quarters |
| One loop with switches, not a second package and not a deletion (ADR-0043) | A part is understood and checked only if it can run alone, and an extension proven on a different loop from the one it extends proves little. A switch keeps one loop and lets each part run alone on it. Deleting would discard parts that pass their conditions. | A ring's code grows enough to need its own module, or two rings depend on each other beyond an acceptance condition. |
| A ring that is off is absent, not ignored (ADR-0043) | A recipe that is registered is a trial and raises the bar for the rest; a note in the store can be read by anything. Only what never enters the run is certain not to affect it. | A ring must be compared with its absence inside one run. |
| The scorecard is measured, not judged (ADR-0044) | A bar set after the number is known is tuning, and a mock world with a planted cause gives no first principle for what an information ratio should be. A baseline in a PM's units is needed before the world changes, and a baseline needs no bar. | The world prices risk: a condition in these units may then replace condition 5. |
| A year is 4 summed quarters and sqrt(4) quarterly deviations (ADR-0044) | The book's returns are summed, not compounded (ADR-0035), so the same rule gives the year; the square root assumes quarters that do not depend on each other, which is a convention here and already contradicted: the first run measured a lag-1 autocorrelation of 0.20 and a ratio of 1.11 from yearly sums against 1.42. Part of that autocorrelation may be the book's ramp at the turnover limit, not dependence between quarters. The rule is kept because 11 yearly points are too few to estimate from, and both figures are reported. | Returns are compounded, or a run is long enough to estimate from yearly sums. |
| Turnover is logged, not derived from the cost (ADR-0044) | With one flat cost the two are the same number. They stop being so when costs differ by name, and turnover is then the one that says how much money the book can run. | Never: it is a measurement. |
| One system version plus one per component | Components deepen independently and need their own history; the system number still names the snapshot that holds them. | Components stop changing independently. |

## 7. Glossary

| Term | Definition | Plain language |
|---|---|---|
| Flywheel | The five stages connected so each turn's outcomes feed the next turn's knowledge | A loop that gets better each time it turns |
| Walking skeleton | The thinnest end-to-end version of every stage, run once | Every part working badly, but connected |
| Turn | One quarter of the clock: Outcomes resolves what is due, then the Knowledge Engine, the Studio (which calls the Forge), the Forge's scores, Systematic Credit, and Outcomes records the new decisions | One lap of the loop |
| Contract | The fixed record type passed across one arc between stages | The plug shape between two parts |
| Spec | A declarative feature definition, e.g. `delta(net_leverage, 4q) → downgrade_4q`, hashed for deduplication | An idea written as a recipe, not as code |
| Active return | The fully invested book's return minus the equal-weight benchmark's, per quarter; after costs when the trading costs are subtracted | What the trades earned over doing nothing |
| Break-even entry | The edge above which an underweight is expected to save more than its round trip costs when it is held over the score's horizon: 4 × cost / loss (until system v1.6.0 a probability: an assumed base rate plus that amount) | Do not trade what cannot pay for the trade |
| Edge | A score's probability minus its reference, the event rate of someone with no signal measured on the rows the score's fit used | How much more likely than usual |
| Spread | Here: an issuer's yield over the curve of its peers, in basis points, one value per quarter end | How much extra the market asks to lend to this company |
| Momentum (of a series) | The latest value minus the value one quarter before | Which way it moved last quarter |
| Volatility (of a series) | The standard deviation of the last four quarterly moves, whatever their direction | How jumpy it has been |
| Tone | Unfavourable minus favourable words of a text, as a share of both: −1 to 1 | Whether the update reads as bad news or good |
| Reader (scripted) | The function that turns a text into a number by counting words from a fixed list | A checklist of good and bad words |
| Attribution account | Per source (a spec or a skill): the active weight it owns in each name, its part of each quarter's active return (weight × the name's return in excess of the book's) and the costs of its trades; the accounts sum to the book | Who earned what |
| Live record | Per spec, the mean loss difference of its resolved live scores in each complete block of 4 decision dates | The signal's report card since it went live, one grade per year |
| Suspension (withdrawal) | The Studio stops handing on a spec whose live record holds 3 consecutive blocks at or below zero, so the Forge is no longer asked to score it; it does not lift (the rule sat in Signal until system v1.5.0) | Three bad years in a row and the signal is retired |
| Round trip | Leaving the benchmark weight and returning to it: two trades, each with a funding leg | In and out again |
| Planted factor | The cause the mock world uses to generate downgrades (Δleverage over 4 quarters) | The answer key |
| Noise field | A generated field independent of downgrades; see Decoy | A decoy |
| Rail | A pure function that accepts, clips or rejects a proposed trade against a fixed limit | A guardrail the agent cannot move |
| Theme cap | The risk model's limit: the active weights of the issuers linked to one macro theme sum to at most 2.5% of the book in size | No more than a fixed slice of the book rides on one event |
| Trace | A decision joined with its realized outcome | How a choice turned out |
| Brier score | Mean squared error between predicted probabilities and 0/1 outcomes | How far the forecasts were from what happened |
| `available_at` | First moment a record could have been known | When you could have known it |
| Clustered standard error | A standard error that treats all rows of one issuer as one correlated group instead of independent draws | Not counting the same issuer's evidence many times over |
| Overlapping labels | Targets such as `downgrade_4q` at consecutive quarters that share 3 of their 4 quarters, so neighbouring rows are not independent | One event counted in four rows |
| Back-dating | Adding a record later with an `available_at` earlier than the time it was added | Rewriting what you "knew" in the past |
| Decoy | One of ten generated fields (`field_01` to `field_10`) that move like the real cause but have no effect on downgrades | A fake clue planted to see whether the loop is fooled |
| Seed | The number that starts the random generator; the same seed always gives the same world | One of 20 different random worlds |
| Acceptance test | The fixed pass/fail conditions over 20 seeds that system v1.0.0 must meet | The final exam |
| Trial | One spec tested once by the Evaluator; every trial is logged in the ledger before it runs, including failures | One attempt, always counted |
| Ledger | The append-only log of every trial: what was tried, when, and the result | The lab notebook nobody can erase |
| Family | The set of trials testing one question together (here the 27 specs of one seed; 22 until system v1.7.0); significance is corrected across the whole family | All the ideas tried at once, judged as a group |
| Benjamini-Hochberg | A correction that raises each trial's p-value according to how many trials were run, controlling the share of false discoveries | The more you try, the stronger the evidence must be |
| In sample / out of sample | Fitted and scored on the same data / scored on data the model never saw while fitting | Marking your own homework / sitting a real exam |
| Walk-forward | Each test block is predicted by a model trained only on earlier decision dates, the training window growing each block | Always test on the future |
| Purging | Dropping training rows whose label window overlaps the test period, so no test outcome leaks into training | Removing answers that also appear on the exam |
| Label window | The period after a decision in which an outcome counts: (t, t + 4 quarters] for `downgrade_4q` | How long we wait to see if we were right |
| Base rate | The share of rows with the event, here about 5% of issuers downgraded within 4 quarters | How often it happens anyway |
| Brier skill score | 1 minus the model's Brier score divided by the base-rate forecast's; above 0 means better than always predicting the base rate | Beats the lazy guess or not |
| Power | The probability that a test passes a cause that is real | How often a real effect gets found |
| Null rate | How often specs with no real effect pass; it should be near the nominal 5% | How often noise is mistaken for a signal |
| b = 0 world | The mock world with the planted cause switched off, so every spec is noise | An exam with no right answer, to check the marker |
| Look-ahead | Using information at time t that was not available until after t | Peeking at tomorrow's newspaper |
| Logistic fit | A model of the probability of an event as logistic(a + b·x), fitted by maximum likelihood | A curve from a number to a 0-1 chance |
| Precedent | A trace of an earlier decision on the same issuer, returned in its Context | What happened last time |
| Active weight | An issuer's portfolio weight minus its benchmark weight (1/N); a full underweight is −1/N | How far we lean away from the index |
| Turnover | Total absolute change in weights in one turn, as a fraction of the portfolio | How much we traded |
| Basis point (bp) | One hundredth of a percent (0.01%) | A tiny slice of a percent |
| Mutation test | Deliberately breaking the code to confirm that a test fails | Checking the smoke alarm with smoke |
| Idea agent | The part of the Studio that proposes which specs to test; scripted (every spec) or an LLM behind `claude -p` | The one who suggests what to try |
| Negative control | A spec the agent itself expects to fail, tested alongside its hypotheses; the referee must reject it | A test you know should come out empty, to check the test |
| Hypothesis (role) | A spec the agent proposes because it expects it to pass | A real guess |
| Knowledge layer | Typed nodes (issuer, macro theme, market event) and typed links between them, each with `available_at` | A map of who is tied to what |
| Macro theme | A common driver several issuers are exposed to | A weather system several companies stand under |
| Market event | A dated shock to one theme, public the day it happens | The storm arriving |
| PM | Portfolio manager: owns the investment decisions, provides notes and receives the platform's output | The person the machine works for and learns from |
| Note | What the PM provides: a filled template or a short text, with the day it was provided | Something the PM tells the machine |
| Digest | Turning a note into typed records (skill, link, view) that keep their source | Filing what was said in a form that can be used |
| View | A PM's stance on one issuer with its reason; recorded and graded, not traded | "I do not like this name, because..." |
| Skill | A PM rule held as data: trigger, condition, suggested action, source | A rule of thumb, written down |
| Insight | One firing of a skill: issuer, skill, evidence path, suggested action, date | "Look at this name, for this reason" |
| Evidence path | The chain of nodes and links from an event to an issuer that made a skill fire | The dots that were connected |
| Recipe | A declarative signal definition the Signal Forge can make: an input, a transform, a target and a horizon; a spec is a recipe put on trial | Instructions for making one signal |
| Masked variant | The same text signal with issuer names and dates removed; for the word-list reader the run checks that it gives the same tone (ADR-0040) | Marking the exam with the names covered |
| Alpha model | The part of Systematic Credit that combines approved forecasts into one view per issuer | What we think of each name |
| Risk model | The part that measures the risk each active position adds and where it is concentrated | Where we would be hurt together |
| Duration times spread | A bond's spread duration multiplied by its spread; the usual measure of credit exposure | How much a bond moves when credit markets move |
| Portfolio construction | The part that turns views into target weights under risk, cost and constraints | Deciding how much of each |
| Execution | The part that turns target weights into trades | Getting from the book we have to the book we want |
| Attribution | The book's active return and cost split among the sources that caused each position | One account per idea |
| Hypothesis | A statement with a prediction that can fail and the test that would show it (distinct from the role of that name an Idea agent gives a spec) | A claim you can check |
| Agent catalogue | The list of available agents, each with what it does, reads and returns | The staff list |
| Team | An ordered list of catalogue agents that takes a hypothesis to a verdict | The people put on one job |
| Event hypothesis | A hypothesis that after an event on a theme, the issuers exposed to it are downgraded more often; tested where it fires against the same issuers when it did not (ADR-0041) | "After this kind of news, these names get hurt" |
| Event Impact Study | The predefined team that proposes one event hypothesis per theme with published exposures and tests them as one family (ADR-0041) | The desk that checks whether a kind of news matters |
| Question | A PM's note holding a rule to test and the team picked to test it; its verdict is an answer for the PM and is never traded (ADR-0041) | Asking the research desk, and choosing who works on it |
| Work | What a team's agents hand from one to the next: hypotheses, their histories, their forecasts, the verdicts, the report lines (ADR-0041) | The folder passed along the desk |
| Verdict | The Evaluator's decision on one trial, with its evidence and ledger entry | Pass or fail, with the working shown |
| Development seed | A seed of 100 or more, used to set parameters; seeds 0-19 only accept | Practice papers, kept apart from the exam |
| Event cause | The second planted cause: in the fourth quarter after a shock on a real theme, each exposed issuer is downgraded with probability 0.3 | The storm's damage, arriving a year after the storm |
| Decoy theme | The theme (trade) whose shocks affect nothing | A fake storm, planted to see whether the examiner is fooled |
| Measured rate | The share of a skill's rows followed by a downgrade, where it fired and where it did not, among rows whose outcome is known | How often the rule was followed by trouble, and how often trouble came without it |
| Core | The parts of the loop a systematic process cannot do without: the store cut at t, one family of signals, the judge, the book with its limits and costs, the accounts, the outcomes that come back | The engine; everything else is an accessory |
| Ring | A part added on top of the core that runs only when named, with its own acceptance conditions | An accessory with its own inspection |
| Scorecard | Six numbers that state a run's book in a PM's units: active return, tracking error, information ratio, maximum drawdown, turnover, cost share | The report card a PM is graded on |
| Active return | The book's return minus the benchmark's | What was added by not just holding the index |
| Tracking error | The standard deviation of the active return, per year | How much the result wobbles around the index's |
| Information ratio | Active return divided by tracking error | Gain per unit of wobble |
| Maximum drawdown | The largest fall of the cumulative active return from its highest value so far | The deepest hole the book was in |
| Turnover | The weight traded in a year, counted one way | How much of the book was replaced |
| Cost share | Trading costs divided by the active return before costs | The slice of the gain that went to trading |
| Skill audit | The Studio's test of the PM's skills as one family of trials | The PM's rules sitting the same exam as the signals |
