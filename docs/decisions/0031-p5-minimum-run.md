# 0031 — p5 minimum run: one family of 30, three roles, pre-registered expectations

Status: accepted    Date: 20261122T0645

## Context
Design 06 describes p5 as a generator, implementer, evaluator and critic, with a holdout and a
write-back to p4. The rest of the platform is built: p1's harness (quintile long-short on real
bond excess returns, costs on), p2's referee (DSR, PBO, bias checks) and the `common.llm`
wrapper. p1 v0 rejected all 24 of its trials on this panel. The flywheel showed (F74) that the
size of the family decides how strict the referee is for each member, so it is fixed here before
the run. This record takes up ADR-0005 (expression language, proposed).

A quant review of the code before the run found two facts that shape what the run can show:
- **Survivorship.** p2 FAILs a strategy when more than 1% of the months of issuers that later
  exit are missing from what it scored. Every p1 bond trial failed this at 18-25%, and the p1
  review found that it measures data coverage, not selection. p5 expressions drop any row with a
  missing input, so they miss more (19-61% on five sample expressions).
- **Returns end before features.** Bond returns end in December 2024 and the feature grid in March
  2025; months with no returns would have counted as zero return less costs.

## Options
1. Build Design 06 in full: implementer LLM, per-hypothesis critic, p4 Evidence nodes.
2. Minimum run: the generator writes each hypothesis directly as an expression, a parser does the
   implementer's job, one critic call reviews the whole run, and a hypothesis that survives the
   holdout is written as a record p4 can import later.
3. Skip the LLM and run a scripted list of 30 expressions. This loses the one thing p5 is meant
   to show.

## Decision
Option 2. Each cut removes a model call that a code step does as well.
- **Language (ADR-0005 accepted, option 2).** Fields: p1's bond-plan catalog (`leverage`,
  `coverage`, `fcf_debt`, `rel_spread`, `duration`, `ig_share`, `dspread_6_0`, `dspread_7_1`).
  Operators: `+ − × ÷`, numbers, `lag(x, k)` and `delta(x, k)` with k from 1 to 12 decision
  months, `rank(x)` within the decision date, `zscore_sector(x)` within the date and sector (with
  p1's pooling of small sectors), `abs`, `log1p`. There is no negative lag and no access to
  returns. Parsing uses Python's `ast` with an allowlist; nothing is executed. A division by zero
  is missing at once and never ranks as extreme.
- **Generator.** One `claude -p` call returns 30 hypotheses (the code refuses any other count): name, rationale, expression and
  expected sign. The prompt holds the catalog and the rules: no dates, results or data. The run
  id is a hash of the hypotheses returned, so the same answer is the same run, and a different
  answer (for example after a lost cache) is a new run and a new family.
- **Family and N.** All 30 are registered in one p2 family before parsing, so a hypothesis that
  fails to parse or crashes still counts. The family is closed before any is judged, and N = 30.
- **Evaluator.** Score = expected sign × expression. p1's harness runs a Q5 − Q1 backtest on
  real bond excess returns at 30 bp one way. Ties are ordered by issuer, so a score with a
  median of fewer than 5 distinct values per decision is refused as a crash, not sorted by issuer
  id. Heavily tied fields (`ig_share` is exactly 0 or 1 in about a third of rows; `leverage` and
  `coverage` are capped) still have part of their legs set by that order.
  - The grid is the decisions that have a next-month return.
  - Discovery trades the decisions from 2011-08 to 2021-12 (125 months, returns to January
    2022). Every trial starts at the same decision, 12 months after the panel starts, so a lagged
    expression has no leading months with no position.
  - Holdout: the last 35 traded decisions, 2022-01 to 2024-11 (returns February 2022 to December
    2024).
- **Survivorship, pre-registered.** p2's survivorship check will FAIL every evaluated trial on
  this panel. That measures data coverage, as p1's review found, so every verdict is REJECT by
  construction. The informative numbers are DSR (family and project-wide N), PBO, and the net
  Sharpe with its interval. p2's rule is unchanged; a rule that compares exited with surviving
  issuers is a backlog item for its own record.
- **Holdout.** A hypothesis that PASSes discovery is backtested once on the holdout, in a second
  family registered before it runs, with the net Sharpe, its interval and the one-sided p-value
  of Sharpe ≤ 0 reported as they come. "Not contradicted" means a holdout Sharpe above 0. That
  test passes about half of zero-skill strategies, so it can catch a sign flip but never confirm
  an effect. Under the survivorship FAIL this path will not run on real data; its code is tested
  on synthetic data.
- **Critic.** One `claude -p` call after the verdicts. It sees each expression and its verdict,
  not the generator's rationale, and writes one note per hypothesis. Notes never change a verdict.
- **Outputs.** `reports/p5/<run_id>/` holds:
  - `hypotheses.jsonl`: one row per hypothesis, with the stage reached, the reason for stopping,
    metrics, the critic note and the generator call key;
  - `funnel.json`: stage counts, plus the same counts read from the ledger;
  - `writeback.jsonl`: hypotheses not contradicted on the holdout, for p4 to import as
    unconfirmed evidence, not confirmation;
  - a p2 report per judged trial.

Pre-registered expectations (Design 06 §11):
- E1: the funnel read from the rows equals the ledger: 30 registered = not parsed + crashed +
  evaluated, with failed and completed counts taken from ledger events.
- E2: every evaluated trial is REJECT, with survivorship among the reasons (above). Also: no
  trial reaches DSR ≥ 0.95 with family N = 30. p1's best bond trial had DSR near 0.
- E3: a rerun with a warm cache reproduces the funnel and the hypotheses rows. On the project
  ledger the project-wide N grows between runs, so `dsr_project` can differ; the family verdicts
  and counts must not.
- Success is E1 and E3, with E2 reported as it comes. 0 of 30 is the expected outcome here, by
  construction.

## Consequences
- `uv run python -m p5_autonomous_research.run --n 30` is the reproduce command, run once.
- Design 06 gets an "as built" section that names the cuts: no implementer LLM, one critic call,
  no BH at q = 0.10 (p2's DSR and PBO judge instead), no minimum-detectable-Sharpe line, write-back
  as a file rather than p4 Evidence nodes. Each is in the backlog.
- Limitation: the holdout is untouched by the code, not by the generator. The model's training
  data likely covers 2022-2024 credit markets and published credit-factor results over the
  discovery window, so neither period is blind to the proposer.
- We will know this was wrong if the parser rejects many ideas a reader finds clearly
  expressible (the language is too narrow; the funnel shows it), or if survivorship turns out
  not to FAIL on some trial (then the coverage reading above is wrong for that trial).
