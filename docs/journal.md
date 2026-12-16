# Engineering journal

A running record of how this platform was built: what was decided, what was tried, what failed,
and what was learned. Entries are appended, never edited after the fact; a later entry corrects
an earlier one. Decisions with real alternatives also get a record in [`decisions/`](decisions/README.md).

Entry format:

```text
## <YYYYMMDDTHHMM ET> — <title>
Context:  why this came up
Tried:    what was done (with links to commits, reports, or ledger trials)
Result:   what happened, including numbers
Learned:  what changes because of it
Next:     the follow-up
Tags:     decision | experiment | failure | fix | process
```

---

## 20261119T2030 — One platform, five modules, one referee
Context: five research directions (systematic credit, event prediction, knowledge layer, research
agent, validation) and about 18 working hours.
Tried: designed them as layers of one platform sharing a point-in-time data layer and a single
validation engine, instead of five independent demos. Scaffolded the repository, `common.pit`
(as-of filter and look-ahead guard) with 5 tests, CI on GitHub Actions.
Result: scaffold commit; CI green.
Learned: sharing the data layer and the referee is what makes the scope fit the time; it also
makes the story consistent: every result faces the same tests.
Next: guardrails before any research code.
Tags: decision — see [ADR-0001](decisions/0001-one-platform-shared-layers.md)

## 20261119T2041 — Guardrails before code
Context: the repository will be shared; raw data, secrets and private notes must never be committed.
Tried: four layers: `.gitignore`; a git pre-commit hook scanning staged files against an untracked
term list; a Claude Code pre-tool hook blocking history rewrites, skipped hooks and force-adds; a
read-only release-auditor agent.
Result: the pre-commit hook blocked its first real commit, because a hook script was not formatted.
Learned: a check that fails on day one is working; fix the input, never bypass the check.
Next: project rules in `CLAUDE.md`, skills and reviewer agents.
Tags: process, fix

## 20261119T2048 — The guard blocked its own edit
Context: extending the Bash guard to also block `+refspec` pushes and branch deletion.
Tried: edited the guard through a shell heredoc whose text contained the very pattern being blocked.
Result: the guard denied the command. Edited the file directly instead and moved the test cases
into a table-driven script, `tests/hooks/test_guard_bash.sh` (14 cases), now run in CI.
Learned: a pattern-matching guard sees command text, not intent. Test it with a table of
should-block and should-allow cases rather than ad-hoc commands.
Next: design documents before the validation engine.
Tags: failure, fix

## 20261119T2110 — Contracts before code: design documents
Context: five modules will be built by different sessions in a short time; the interfaces must be
fixed first or the pieces will not fit.
Tried: one overview with shared contracts (time conventions, identifiers, data shapes passed
between modules) and one design document per module, each with minimum and stretch scope,
method, tests, limitations and open decisions.
Result: `docs/design/00`–`07`. Four decisions left open with deadlines (D1–D4).
Learned: writing the p2 demo cases down first exposed a calibration question: a "200 random
strategies" demo only shows a best Sharpe near 1.2 if the sample is about 60 months; with 240
months the best of 200 noise strategies is closer to 0.6. Sample length is now stated in the design.
Next: ADRs for the decisions already made; build p2.
Tags: decision — see [ADR-0002](decisions/0002-p2-first-owns-contracts.md),
[ADR-0003](decisions/0003-conservative-available-at.md)

## 20261119T2120 — Readable by non-specialists
Context: the design documents used ASCII diagrams and assumed the reader knows the jargon.
Tried: replaced ASCII art with Mermaid diagrams (flowcharts, a Gantt chart for purged k-fold, ER
diagrams, a bitemporal timeline) and added a glossary with a plain-language column to each document.
Result: every design document now ends with a glossary; GitHub renders the diagrams inline.
Learned: a diagram of the purge and embargo windows explains them faster than a paragraph.
Next: start this journal and the decision records as a habit, not an afterthought.
Tags: process

## 20261119T2119 — Pre-commit review of the design: five contradictions
Context: before committing the design documents, three independent read-only reviews checked
technical correctness, clarity, and the repository rules; the diagrams were also rendered to PNG
and inspected rather than trusted to look right.
Tried: fixed every finding at confidence ≥ 80.
Result: real defects found and fixed:
1. Layer numbers contradicted the import rule: the knowledge layer was drawn below the
   validation engine but imports it. Layers are now defined by the import graph
   (common → p2 → p1/p3/p4 → p5), and the diagrams read bottom-up with the foundation at the bottom.
2. The label-timing bias check (`label_start <= decision_at` → FAIL) would have failed every valid
   row, because p3 defines `label_start = decision_at`. Now strictly `<`.
3. The verdict flowchart and the verdict table disagreed (DSR 0.9 with PBO 0.7: REJECT in the
   table, INCONCLUSIVE in the chart). The chart now applies the REJECT conditions first.
4. DSR's expected-maximum formula is undefined at N = 1; the convention SR0 = 0 is now explicit
   and carried into the function spec.
5. A data-flow edge (p4 facts → p3) distorted the rendered layer layout; it is now described in
   text instead of drawn as a layer link.
Plus clearer ER relation names, a two-clock table for the bitemporal example, and glossary gaps.
Learned: diagrams and tables that describe the same rule drift apart unless one is derived from
the other; a rule stated twice needs a check that both say the same thing. Rendering diagrams
before committing catches layout claims that the source text cannot show.
Next: three rounds of self-critique of the design, each with a different lens.
Tags: failure, fix, process

## 20261119T2122 — Self-critique round 1: statistical validity
Context: the design passed review for internal consistency; the next question is whether, built
exactly as written, it could still certify a false result or reject a true one.
Tried: re-read every method assuming a perfect implementation. [Round 1](design/reviews/round_1_statistical_validity.md).
Result: 6 findings, 5 major. The most important: nothing tested the referee itself. A validation
engine that rejects everything would pass all five demo cases. Added a calibration study (false
positive rate on noise ≤ 5 %, power at three true Sharpe levels). Also: selection across trial
families was uncounted (DSR now shown at family and project level); smoothed bond prices inflate
Sharpe (autocorrelation adjustment); exits mid-period must be booked, not dropped; beating the
overall event rate is trivial for refinancing events (naive history baseline instead).
Learned: "it rejects the cheaters" is only half a test. A test also needs its error rates measured:
how often it passes noise, and how often it catches a real effect of a given size.
Next: round 2, feasibility.
Tags: decision, process

## 20261119T2122 — Self-critique round 2: feasibility
Context: about 18 working hours, free data, an LLM behind a subscription CLI.
Tried: estimated request and call volumes per module. [Round 2](design/reviews/round_2_feasibility.md).
Result: 6 findings, 1 blocking: classifying every 8-K with the LLM would be tens of thousands of
calls; standard redemption notices are now labelled by rule and only the ambiguous remainder goes to
the LLM. p4 extraction budgeted at ~840 calls (one combined schema per section). SEC bulk archives
replace thousands of API calls. A subtle one: free price sources drop delisted tickers, which
reintroduces survivorship bias through the equity factors; coverage is now reported by exit status.
Learned: data availability can undo a methodological safeguard. The universe was point in time,
but the prices behind it would not have been.
Next: round 3, steering risk.
Tags: decision, process

## 20261119T2122 — Self-critique round 3: steering risk
Context: assume results may have been steered, and look for choices that could follow the results.
Tried: listed every place where a choice could follow the results. [Round 3](design/reviews/round_3_steering_risk.md).
Result: 5 findings. Thresholds and expectations are now pre-registered in committed documents
([ADR-0006](decisions/0006-pre-registration.md)); the referee is also calibrated on fat-tailed,
regime-shifting returns; p3's audit could not measure recall as designed (missed events never become
candidates), so it now samples non-candidates where misses are likely; the p4 replay event is chosen
by a written rule and compared with a control issuer; each module states in advance what an
acceptable negative result looks like (Design 00 §1.1).
Learned: the credibility of a result depends on what was fixed before it was seen. Git history can
prove that, if the rules are committed first.
Next: learning notes that build intuition for these concepts; then build p2.
Tags: decision, process

## 20261119T2127 — Learning notes that evolve with the build
Context: the methods here (DSR, PBO, purged cross-validation, point-in-time data) are easy to
apply mechanically and hard to apply well. Intuition has to be built deliberately and corrected
by contact with real results.
Tried: `docs/learn/`: a concept map that reads bottom-up from foundations, and four notes for
the validation engine (L01 point in time, L02 selection bias and DSR, L03 purging and embargo,
L04 PBO). Each has an intuition-first explanation, the precise definition, a worked example with
computed numbers, common mistakes, check-yourself questions, and a section to be filled in during
the build with what the implementation actually taught.
Result: the L02 table, computed from the formula, made the selection effect concrete. The best of
200 pure-noise strategies over 5 years shows an annualized Sharpe of 1.25, and a naive test calls it
99.7 % significant; deflated for 200 tries, it is 50 %. Over 20 years the same luck buys only 0.62.
Learned: sample length is as strong a defence against selection bias as counting trials.
Next: build p2 against Design 02; fill section 8 of L02–L04 with what the build shows.
Tags: process

## 20261119T2131 — Reviewing the self-critique: it had errors of its own
Context: an independent check of the three critique rounds and the new learning notes, before commit.
Tried: every number recomputed; every new claim tested against the rest of the design.
Result: all worked-example numbers were correct, but 11 issues were found, several introduced by the
critique itself:
- Round 1 claimed a referee that rejects everything passes cases 1–5; it fails case 4. The real
  gap is narrower: cases 1–5 cannot test the statistical thresholds. Case 6 stays.
- Case 6's "false positive rate ≤ 5 %" at a nominal 5 % would fail about half the time from
  sampling error alone over 500 draws. Now ≤ 7 %, the upper end of the sampling range.
- Case 4 required PBO < 0.5 from 8 near-identical variants, but near-identical candidates give
  PBO ≈ 0.5 regardless of skill (my own L04 note says so). Case 4's variants now differ in how
  much true signal they capture, and PBO is "not assessed (low variety)" when family returns
  have median correlation above 0.95.
- Round 3 said a 30-document miss rate "bounds recall"; it does not without the stratum size.
  Recall is now an interval from estimated missed events.
- Lo's autocorrelation correction changes annualization, not the per-period Sharpe the tests use.
  Tests now use an effective sample size instead.
- Smaller: "base rate" left in four places after the switch to the naive history model; walk-forward
  needs no embargo; fiscal Q4 rows at 45 days use TTM through Q3; T not divisible by S.
Learned: a fix written quickly is a new claim and needs the same scrutiny. Two of the errors
contradicted my own learning notes, so writing the notes did build the intuition, but I had not yet
applied it to my own design text.
Next: commit; build p2.
Tags: failure, fix, process

## 20261119T2132 — CI went red on a docs-only commit
Context: commit e2f69a3 added only Markdown, and CI failed.
Tried: read the CI log. The installed ruff also formats Python code blocks inside Markdown, and
the design documents' contract snippets use hand-aligned comments. The local pre-commit hook checks
only staged `.py` files, so it passed while CI's `ruff format --check .` failed.
Result: Markdown excluded from ruff in `pyproject.toml` (the snippets are specifications, not source).
`make lint`, `make test` and the guard table test pass locally.
Learned: I did not check CI after pushing the docs commit; the failure was found one commit later.
Checking CI is now part of every push, and "docs-only" is not a reason to skip `make lint`.
Next: build p2.
Tags: failure, fix

## 20261119T2242 — Plain-language summary at the top of every design document
Context: the design documents start with contracts and jargon; reading one cold, I could not say
in two sentences what the module does or why it exists.
Tried: wrote an "In plain words" section (what it does, why, an analogy where one helps) for each
of Designs 00–07, placed before section 1 so section numbers and links are unchanged.
Result: each module now opens with its purpose in everyday language; the overview adds the
one-line story of the whole platform.
Learned: being able to say why a module exists without jargon is a test of the design. p2's
"why" (separating real from lucky) is the reason it is built first, and p5's "why" makes an
honest "0 of 30 survived" a successful run rather than a failure.
Next: build p2.
Tags: docs, learning

## 20261119T2247 — Long charts rendered with tiny text
Context: GitHub scales a Mermaid chart down to the page width (about 900 px), so a long
left-to-right chain shrinks its text. Rendering every chart and reading its natural width showed
eleven charts wider than the page; the p1 monthly pipeline was 2,430 px, about 37 % text size.
Tried: linear pipelines switched from left-to-right to top-to-bottom (Designs 01–07, L04); long
labels broken over lines; the learning-notes concept map lost its four side-by-side group boxes,
which forced the width, and shows the groups by colour instead. `direction LR` on the p4
ontology was tried and dropped: this Mermaid version draws it as two extra entities.
Result: every flowchart is now at most about 1,050 px wide (most under 750); the p4 ontology stays at
1,144 px, about 80 % text size.
Learned: a diagram that fits on my screen can still be unreadable in its real viewer; measure the
rendered width, not the source.
Next: build p2.
Tags: docs, fix

## 20261119T2301 — Every design choice argued from first principles
Context: the design documents stated many numbers (DSR 0.95, PBO 0.5 / 0.6, S = 16, q = 0.10,
quintiles, 1 % winsorization, 40 % recovery, 6-month horizon, 30 hypotheses) without saying why.
A threshold without a reason cannot be defended or sensibly changed.
Tried: for each document, a "Why these choices" table: the choice, the reasoning from what is
fundamentally true about the problem (with the arithmetic where there is some), and the evidence
that would make me revisit it. Conventions are labelled as conventions.
Result: working out the consequences found three problems, now fixed in the designs:
- p3 calibration used isotonic regression, which needs about 1,000 points to beat a two-parameter
  sigmoid; the inner validation block holds a few hundred rows. Now Platt scaling by default.
- p2's PBO sensitivity at S = 24 would enumerate C(24, 12) = 2,704,156 splits. Now a seeded
  sample of 20,000 (±0.007 on the share).
- p5's 36-month holdout has a standard error of about 0.59 on annualized Sharpe; it can catch a
  sign flip, not confirm a modest effect. The design now says so instead of implying more.
Learned: writing "why" is not documentation overhead; computing the consequence of each number
(a standard error, a count, a cost) is where the design errors showed up.
Next: build p2.
Tags: design, fix, learning

## 20261119T2322 — p2 built; first demo run: four cases right, one wrong for an instructive reason
Context: Design 02 implemented: ledger, splits, statistics, bias checks, verdict, reports,
synthetic panel and demo cases 1–6. Reproduce: `uv run python -m p2_research_validation.run`
(40 s); results in `reports/p2_demo/summary.md`.
Result, 5 seeds:
- Case 1 (look-ahead): REJECT on every seed. A naive report would have claimed annualized Sharpe 8.8–10.0.
- Case 2 (survivorship): REJECT on every seed. Survivors-only high-yield showed Sharpe 0.64–0.98; the
  same rule on the point-in-time universe, −0.26 to 0.09.
- Case 3 (shuffled CV on 12-month labels): REJECT on every seed; the leaky evaluation claimed AUC 1.00.
- Case 5 (best of 200 noise strategies, 5 years): REJECT on every seed; best Sharpe 1.17–1.64, DSR 0.44–0.71.
- **Case 4 (clean): PASS on 3 seeds, REJECT on 2** (PBO 0.83 and 0.67). Expected PASS on all 5.
- Case 6: false positive rate 4.6–6.2 % in five cells, **7.2 % in one** (fat tails, 5 years; bound 7 %);
  power at true Sharpe 1.0 over 20 years 98.8–100 %.
Learned (details in L02–L04 section 8):
- Case 4's rejected seeds had a selected variant that was profitable out of sample in 100 % of splits.
  PBO measures whether *selection* helps, not whether the *strategy* works; when all variants are
  good it sits near 0.5 and often above 0.6. The pre-registered rule conflates the two. Proposed fix
  in ADR-0007, **not applied**: changing a pre-registered rule needs an explicit decision.
- PBO on one noise family has standard deviation 0.13–0.20, so my "Why these choices" claim that a
  0.1 margin covers its spread was wrong. Corrected in Design 02 with the measurement.
- The design's PSR known value was wrong (it dropped the SR²/2 term that exists even for normal returns).
- The test span of a fold must run to its last label end, not its last decision date.
- A code review found that an undefined DSR (e.g. heavily smoothed returns, effective T ≤ 1) fell
  through to PASS. Now REJECT, with a test.
Next: decision on ADR-0007; then `common` (data layer), pending decision D1.
Tags: build, experiment, failure, fix

## 20261119T2355 — One architecture graph for the whole platform
Context: the README diagram showed layers but not sources, outputs or what passes between modules.
Tried: a first version with one group box per layer rendered 2,270 px wide with diagonal edges; the
group boxes forced the layout. Second version: no group boxes, layer named in each node, colour by
role, edge labels for what flows (judges, backtest harness, counts every hypothesis, report JSON).
Result: 1,209 px, strictly bottom-up. The p4 → p3 file hand-off is described in text, because
drawing it lifts p3 above its layer.
Learned: in layered diagrams, one cross-layer edge can move a node up a rank; the edges decide
the layout as much as the nodes do.
Tags: docs

## 20261120T0105 — Architecture graph without crossing arrows
Context: in the 20261119T2355 graph, the arrows from `common` to p1/p3/p4 crossed p2's "judges"
arrows. This can't be fixed by reordering nodes: two sources below a row of shared targets
(a complete bipartite fan) always cross in a layered drawing.
Tried: put the three research modules in one dashed "Layer 3" box. `common` and p2 each send one
arrow to the box instead of three arrows to the modules.
Result: no crossings, 784 px wide (was 1,209). Lost: the per-module "judges replay" label for p4,
now stated in the caption.
Learned: when every node in a layer gets the same edge, draw one edge to a group box; a single
group box doesn't widen the layout the way one box per layer did.
Tags: docs

## 20261120T0130 — ADR-0007 accepted: a high PBO alone no longer rejects
Context: case 4 (all-good 8-variant family) was REJECTed on 2 of 5 seeds by "PBO ≥ 0.6".
Decision: the project owner accepted ADR-0007. REJECT on PBO now also needs the in-sample winner
to be profitable out of sample in at most half the CSCV splits; otherwise INCONCLUSIVE ("selection
added nothing"). Missing evidence about the winner keeps the old REJECT. Supersedes the PBO line of
ADR-0006's rule; case 4's pre-registered expectation (PASS) is left as written.
Result (5 seeds): case 4 seeds 0, 1, 4 PASS (PBO 0.22, 0.19, 0.46); seeds 2, 3 INCONCLUSIVE (PBO
0.83, 0.67, winner profitable in 100 % of splits). Cases 1, 2, 3, 5 unchanged (REJECT). 2 of 25
verdicts still differ from expectations; `reports/p2_demo/summary.md` now lists them by name.
Learned: a rule that only ever moves a result from REJECT to INCONCLUSIVE is cheap to adopt
after the fact; one that could create a PASS would not be.
Tags: decision, fix

## 20261120T0215 — Quant review 1 of p2: four blockers, p2 not done
Context: the quant-reviewer agent reviewed p2 line by line and checked claims by running code.
Result: 4 blockers, 6 should-fix items, 7 minor ones. The common thread is that every demo case
gets honest metadata from the caller, so the demo never tested a careless or adversarial caller.
Verified failures included:
- a survivors-only strategy got PASS by declaring the honest universe;
- case 1 got PASS (annualized Sharpe 8.98) once its feature timestamps were set to the decision date;
- a completed trial was re-evaluated with a different, better series and got PASS without adding a trial;
- `decide([])` returned PASS;
- PBO on pure noise averages 0.60 with N = 5, because a tie at the median counts as overfit.
Fixed now (they enforce rules Design 02 already states): the ledger ends a trial once, under a
lock; failed/abandoned trials can't be revived; completed trials are judged only on the stored
returns (hash); NaT feature timestamps FAIL; survivorship is checked on scored entities; new
out-of-fold check; the audit embargo defaults to the label horizon; `decide()` needs a statistic;
BH refuses NaN; dropped rows are reported. 6 regression tests, 46 total pass; the demo is
unchanged (case 4: 3 PASS, 2 INCONCLUSIVE).
Open: the rule changes are in ADR-0008 (proposed). The review also questions ADR-0007, accepted an
hour earlier: its REJECT branch may almost never fire, and its own falsification test should have
run first. That test is item 9 of ADR-0008.
Learned: a referee tested only on honest inputs has shown only that it agrees with honest inputs.
Tags: review, failure, fix

## 20261120T0330 — ADR-0008 applied; ADR-0007 survives its own test
Context: the project owner accepted all nine items of ADR-0008 (item 2 as BH).
Done:
- Caps: unverified checks and zero-cost backtests cap the verdict at INCONCLUSIVE; waivers are
  reported.
- Delay canary: p2 refills every trade one period later.
- PBO counts a tie at the median as half.
- T_eff = T / max(1, Bartlett 12-lag factor, AR(1) factor).
- Signals: skill must also beat p2's past base rate; BH runs across the family.
- Families can be closed; reports on open families are provisional.
- Ending trials early can't switch PBO off.
Results:
- 52 tests pass. Cases 1–5 unchanged on 5 seeds (case 4: 3 PASS, 2 INCONCLUSIVE).
- Delay canary: case 1 keeps 14 % of its Sharpe, case 4 keeps 97 %.
- Case 6b, whole families, criteria fixed before the run: noise 0 % PASS; all-good 0–0.5 % REJECT
  (ADR-0007 rescues 35–44 %); one good among noise 63 % PASS. All met, so ADR-0007 stands.
- Market-beta noise PASSes 13–15 % (the zero benchmark; reported, not judged).
Failure: the new lag-3 smoothed generator has false positives of 8.4 %, 8.4 % and 7.0 % (bound 7 %).
Bartlett weights estimate its variance factor at 1.75 against a true 1.98. Not tuned against the
same generator; open item.
Cost: 5-year fat-tailed power fell from 58 % to 44 %.
A first try with the Bartlett factor alone let a near random walk PASS (T_eff 4.7, DSR ≈ 1) where
the old rule rejected it; an existing test caught it, so now the larger of both factors is used.
Learned: corrections for "less information than it looks" always cost power on honest data.
Tags: decision, experiment, failure, fix

## 20261120T0500 — Quant review 2: seven more paths to PASS; five closed now
Context: a second quant-reviewer pass probed the ADR-0008 build the way a careless or adversarial
caller would.
Result: 7 blockers, 4 should-fix, 4 minor. Two of the review-1 fixes could be undone: waiving the
delay canary, and dropping the feature panel so survivorship fell back to the declared universe.
Other PASSes it produced:
- fabricated net returns (net = gross + 40 bp);
- losing months set to NaN;
- re-judging a completed signal on new predictions;
- dropping the event rows a model scored low;
- abandoning 195 of 200 noise trials and completing near-copies of the best.
Fixed in code (they enforce rules the design already intends):
- cost reconciliation, and zero-cost taken from realised costs;
- return-gap FAIL;
- only missing-input WARNs can be waived, with a reason; waivers are printed;
- implausible-skill and cost WARNs cap the verdict;
- survivorship without features counts as not checked;
- signal inputs hashed at completion; every tested row needs exactly one prediction;
- the audit embargo can't be shrunk; T_eff's lag window equals periods per year;
- `provisional` field and `report.is_stale`; `family:` trial ids reserved;
- a low-variety PBO caused by ended trials now caps.
Re-ran the reviewer's probe scripts: every one now gives INCONCLUSIVE, REJECT or a refusal.
62 tests. Demo unchanged.
Open (ADR-0009, proposed): the Sharpe variance taken only from completed trials (selective
completion), splitting trials into families, and verdicts on open families. These change the
statistics, so they need a decision. Also open: the 7–8.4 % smoothing shortfall (daily lag 21
gives 8.3 %). Not fixed: the ledger re-reads its whole file on every append, which is fine for
p1–p4 but must change before p5.
Learned: each fix of the form "trust the caller less" creates a new input the caller can omit;
the defaults for missing inputs matter as much as the checks.
Tags: review, failure, fix

## 20261120T0600 — ADR-0009 applied; the pre-registered smoothing fix failed

Applied ADR-0009 items 1–3 (Design 02 v0.8):
- V floor: the Sharpe variance used by DSR is at least 1/(T_eff − 1). The selective-completion
  probe from review 2 now gives DSR 0.83 instead of 0.97–1.00.
- Project-wide DSR below 0.95 caps the verdict. In a test, a strategy with family DSR 1.00 and
  300 noise trials elsewhere in the project gets project DSR 0.49 and INCONCLUSIVE.
- Open families cap at INCONCLUSIVE. The same inputs PASS after `close_family`.
Item 4: test criteria committed first (ee3c91f), then run. Flat lag window vs Bartlett, false
positive rate at Sharpe 0:
- lag 3 at 5 / 10 y: 8.8 % vs 8.4 %;
- held-out lag 6 (θ = 0.6) at 5 / 10 / 20 y: 8.0 / 6.8 / 7.6 % vs 8.2 / 7.8 / 8.6 %;
- daily lag 21 (seed 1, direct test): 8.8 % vs 8.0 %. Review 2's probe through `evaluate` gave
  8.3 %; that probe used a different generator draw.
**Failed** the false positive criterion: 5 of 13 cells were above 7 %. The power criterion was met,
at a cost (fat-tailed 20-year power: 89.8 % vs 95.4 %). The results were mixed, better than Bartlett
on the held-out pattern and worse on lag 3 and daily. Bartlett stays, and the 8–9 % rate on
smoothed returns is an accepted limit (Design 02 §10). The monthly Bartlett cells reproduced the
earlier run exactly. Evidence: `reports/p2_demo/summary.md`.
Demo over 5 seeds unchanged: case 4's DSR is 0.99–1.00 under the floor, and the same 2 seeds are
INCONCLUSIVE via PBO. 6b criteria are still met. Market-beta noise PASS fell from 13–15 % to
9–9.5 %. 66 tests.
Open: for signals, BH runs within the family only (no project-wide count). Next: quant review 3
before calling p2 done.
Learned: writing the bounds down first is what made a failed fix a clean result instead of a
search for a window that passes.
Tags: decision, experiment, failure

## 20261120T0630 — Quant review 3; p2 declared a prototype and closed

Review 3 confirmed the ADR-0009 code and reproduced every demo and calibration number. It found
two blockers:
- **B1, strategies:** turnover was the caller's number. Understating it ×0.05 turned a REJECT
  (DSR 0.78) into a PASS (DSR 0.99). Fixed: reported turnover below the turnover implied by the
  weights now WARNs and caps. `turnover_ann` comes from the weights.
- **B2, signals:** one-trial families give m = 1 in BH. The date-only bootstrap is also
  overconfident: zero-skill signals clear the interval 5–6.5 % against 2.5 % nominal.
  Not fixed. Decision (the user asked for a prototype, not a perfect system): p2 v1 is done for
  strategies, and signal verdicts are labelled uncalibrated. B2 and the review's non-blocking
  items (ledger provenance in reports, caller-supplied survivorship reference, canary blind to
  spread-out leaks, unchecked `data_range`) are in `docs/backlog.md`.
Also: the item-4 smoothing numbers are now reproducible (`smoothing_test`), and they reproduced
exactly. The `validate` skill is updated to the real API. The demo writes a chart dashboard.
Learned: three reviews each found a new "the caller says so" input. A referee for a prototype
needs a stopping rule too, so the remaining ones are listed and dated, not chased.
Tags: review, decision, cut

## 20261120T0640 — D1 decided: plan C (issuer-level panel)

Chose plan C for bond data ([ADR-0010](decisions/0010-d1-issuer-level-credit-panel.md)). Plan A
(ETF holdings history) needs a multi-year archive that is only partly downloadable; plan B
(public trade data) is licensed beyond recent trades. Plan C uses only FRED, SEC XBRL and equity
prices, so `common` can be built now. Cost: p1 returns are a proxy, labelled "pipeline
demonstration". The spread-based factors are dropped.
Next: `common` (FRED, XBRL, prices, universe), then the p1 quintile-sort floor.
Tags: decision

## 20261120T0715 — `common` prototype: FRED and prices fetched; SEC needs a contact

Built `common` v0.3 (Design 01 §13): calendar, cached fetcher, FRED, prices, XBRL normalizer,
universe, security master; 11 offline tests (77 in total).
Found while fetching:
- FRED's ICE BofA rating-bucket indices start 2023-11-20 (3 years). The ADR-0010 fallback applies:
  Moody's Aaa/Baa yields (from 1983/1986) plus LQD (2005) and HYG (2007) prices as bucket proxies.
- FRED's CSV endpoint drops connections from unknown client names; the standard client's name works.
- One price source answered with a bot-check page; not bypassed. Yahoo's chart endpoint works.
- No `.env` yet, so the SEC steps (bulk company facts, 1.4 GB) wait for a contact User-Agent.
Tags: build, data

## 20261120T0715b — First full data run

`python -m common.run`, about 14 minutes. Company facts: 20,606 companies, 4,508 candidates (debt
ever ≥ \$100 M), 3.43 M fact rows, 353 facts dropped as filed before their period ended.
Universe: 202 complete months, 1,462 distinct issuers; full 500 names from 2010-08, when the
smallest member has \$435 M of debt, so the \$100 M candidate cut never binds after that.
Jan–Jul 2010 have 257–341 names (smaller filers began XBRL later). p1 starts 2010-08.
Price coverage: 85 % of current members, 40 % of exited ones. Most missing tickers are bond
issuers without stock (utility operating companies, finance subsidiaries), not lost delistings.
Equity-based factors are therefore survivorship-exposed, as Design 01 §10 expected.
Fix: decision times included the unfinished current month (20 Nov); now only complete months.
Tags: data, finding, fix

## 20261120T0745 — Real bond returns added (ADR-0011)

Downloaded the open-source TRACE monthly panel (1.17 GB; Aug 2002 – Mar 2025; 1.86 M bond-months,
53,389 bonds, 7,839 issuers; 1,520 default-event months). Linked issuer CUSIPs to CIKs by name via
SEC Form 13F data sets (2013–2025, 41,655 issuer CUSIPs) and SEC current + former names.
Failure, then fix: a "drop if a CUSIP matches two CIKs" rule gave 29 % coverage. Several of the
largest issuers were dropped because 13F filers sometimes type a wrong name beside a CUSIP. A weighted vote
(winner needs ≥ 80 % of reports) gave 65 % of universe-months; spot checks correct,
including issuers matched through a former name.
Timing found in the data dictionary: `ret_vw` starts up to 5 sessions before month end, so a
month-end decision would earn days it could not trade. p1 uses `ret_vw_bgn`.
Tags: data, decision, failure, fix

## 20261120T0720 — Review fixes: stricter bond match; universe missed issuers with other debt tags

Code review: the vote divided by matched reports only, so a subsidiary reported under its own
(unmatched) name could go to its parent named in two stray reports. Now the share is over all
reports for the CUSIP, and share-class words are stripped from 13F names. Coverage fell from 65 %
to 54 % of universe-months (822 CIKs): the cost of not guessing.
Found while checking the drop: one of the largest corporate borrowers was not in the universe at
all. It tags debt only as `LongTermNotesPayable`; the universe read four tags. Debt now comes from
ranked fallback lists (total, noncurrent, current). Candidates rose from 4,508 to 4,844; the
smallest member from Aug 2010 on now has \$1.0 B of debt (was \$435 M), so the universe before this
fix was missing large issuers, not adding small ones.
Learned: a universe has to be checked against names you know should be in it, not only for
internal consistency.
Tags: review, fix, failure, data


## 20261120T0725 — Releases tagged for M0–M3; milestones M4–M8 opened

Tagged the four finished milestones on the commits that closed them: `20261119T2030_v0.1.0`
(scaffold, 13dab9b), `20261119T2301_v0.2.0` (design, 6b603a7), `20261120T0619_v0.3.0` (p2
prototype v1, f71251c), `20261120T0725_v0.4.0` (common prototype v0.3, this release). The first
three tags were added afterwards, on the existing commits; no history was changed. CHANGELOG
"Unreleased" was split into these versions. Correction found while splitting: the CHANGELOG still
said 65 % bond coverage; the reviewed figure is 54 %.
Open milestones follow Design 00 §7: M4 p1, M5 p4, M6 p3, M7 p5, M8 site and v1.0.0. Design 00
open decision D1 marked closed (ADR-0010, ADR-0011).
Tags: release, decision

## 20261120T0930 — p1 v0 built; CUSIP audit; expectations pre-registered before any backtest

Hand audit of 50 random issuer CUSIP → CIK links: 5 wrong (10 %). Two came from former names
dropped long before the 13F period (a 1990s name of an unrelated company), two from CUSIPs
matched to two CIKs sharing a name (old and new company), one from a new company that took an
old company's exact name. Two rules fixed the first two kinds: former names count only if in use
on or after 2013, and a CUSIP matched to more than one CIK is dropped. A fresh sample of 50 (not
the one the rules were made on) had 0 wrong (95 % upper bound on the error rate about 6 %). Linked
CIKs fell from 822 to 729.
Prices gain `close_raw` (as-traded), rebuilt from the split events in the cached responses;
market cap uses it.
p1 v0 code: two panels (bonds, plan C), sector-neutral scores, quintile long–short, flat 30 bps
cost, 24 trials in four families. Found before running: the plan C hedge ratio is ~0 for most
issuers (median 0.000), so plan C returns barely differ across issuers — ADR-0010's "wrong if".
Not tuned; recorded as an expectation. Expectations are in Design 03 §12 and committed before any
backtest result was computed.
Code review before the run: missing EBITDA was scored as the worst leverage (50×), pushing
issuers with missing filings into the short leg; now it stays missing. Also fixed: momentum was
missing for the first year (computed from the decision grid instead of the full price history),
and the bond plan's last month was dropped.
Tags: data, fix, decision, pre-registration

## 20261120T1000 — p1 v0 results: all 24 trials REJECT

Run at 214cc92 (pre-registration committed first). Every trial is REJECT; the first reason p2
gives is survivorship, and without it the DSR (≈ 0 everywhere) would reject anyway.

| Pre-registered (Design 03 §12) | Outcome |
|---|---|
| 1. Bonds composite: net Sharpe 0 to 0.8; verdict INCONCLUSIVE or REJECT | **Wrong on returns, right on verdict.** Gross Sharpe 0.14–0.48 (all 8 positive) but net −0.41 to −1.23: one-way turnover 5.2–6.6× a year at 30 bps costs about 3.1–3.9 % a year, against a gross spread of about 0.4 % a year |
| 2. Bond groups: value highest gross, low risk positive, quality ≤ 0, momentum weak | Value Q5 − Q1 +1.2 %/yr (highest), low risk +0.6, quality −1.4 (as expected: safer issuers pay less), momentum +1.0 gross but 9.7× turnover, so the worst net. Mostly right |
| 3. Plan C near zero, REJECT; may fail survivorship | **Right.** Gross Sharpe −0.18 to −0.34; cross-sectional std of issuer returns 0.0015 vs 0.0169 for bonds; issuer rank correlation with bond returns 0.16; long–short correlation 0.00. Survivorship 74 % missing. ADR-0010's "wrong if" is met: plan C fails as a proxy |
| 4. Missing next-month bond returns below 10 % | Right: 3–5 % |

Survivorship, looked at closer. Bonds: issuers that later exit are scored in 82 % of their
eligible months, survivors in 88.5 %, and the share does not fall near the exit (80 % in the last
6 months). That is mostly data coverage (fundamentals or bond trades missing), not selection on
outcome; p2's rule compares the exited-missing share with an absolute 1 %, not with the
survivors' coverage. Plan C: 26 % vs 83 %, a real survivorship bias from current-only tickers.
Changing the p2 rule needs an ADR and approval; not done.
Learned: at monthly rebalancing a quintile sort on noisy monthly scores trades its whole book
every two months; in credit, costs decide the result before the factor does. Missed: Design 03
needed a learning note before building (CLAUDE.md); not written yet (backlog).
Evidence: reports/p1/summary.md, reports/p1/validation/, ledger families p1_bonds_*, p1_planc_*.
Tags: experiment, failure, result

## 20261120T1030 — Quant review of p1 v0: verdicts hold, the explanation was wrong

No leakage found; all 24 REJECTs stand (best bond gross Sharpe 0.48 over 14.6 years, t ≈ 1.8: no
significant edge even before costs). Correction: the first summary said the REJECTs were "first
driven by survivorship". For bonds the survivorship FAIL measures data coverage (exited issuers
scored 80–81 % of months at any distance to exit, survivors 88 %), and the rule's absolute 1 %
cannot tell coverage from selection; for plan C it is real (65 % of exited issuers lack a current
ticker, 14 % of survivors). Turnover is genuine, not a bug: the momentum group's month-to-month
rank correlation is 0.67, the composite's 0.86, and monthly quintiles with no buffer churn 25 %
of Q5 a month. The review also asked why duration terciles, per-rating costs and the exit rule
were dropped without a decision record: they were in Design 03 §12 before the run, and are now
in ADR-0012. Follow-ups in the backlog (p1 section).
Tags: review, failure, decision

## 20261120T0807 — Findings register and a results site; three open decisions made

Context: failed and rejected ideas are results too, and the build needs one place that shows
every result and what was learned, ready to deploy as a website at M8.
Tried: `docs/findings.toml`, a register of 24 tried ideas from the journal so far, each with
what was tried, the result, an outcome (worked / failed / mixed / caught) and a one-line gist;
`docs/findings.md` is generated from it. `site_export` reads only committed files (findings,
journal, decision records, p2 reports, p1 and p2 summaries) and writes `site/data/site.js`
and `reports/index.json`; `site/` renders overview, journey, trials, p1, p2, journal and
decisions with hand-written SVG charts. One number was dropped: the p1 quintile table showed a
Q5 − Q1 column computed in the browser, which breaks "the site computes nothing".
Result: 24 findings (6 worked, 6 failed, 4 mixed, 8 caught before they mattered), 24 trials, 33
journal entries, 12 decision records on the site. 7 smoke tests, including one that fails when
the site data is stale.
Decisions (the project owner asked for best judgement on the three open questions):
1. p2's survivorship rule is **not** changed now. Changing the referee right after seeing the
   results it judged is the steering pattern ADR-0006 guards against; the ADR and its test come
   before p3's first run, and p1 is then re-judged as a recorded re-run. All 24 REJECTs stand
   either way (DSR ≈ 0).
2. No low-turnover p1 family now; "no significant gross edge" is the p1 v0 conclusion. Next: M5.
3. Tag v0.5.0 for M4 after the release audit.
Correction found by the code review of this step: journal timestamps are not monotonic. The
entries stamped 20261120T0930, T1000 and T1030 were written before this one (08:07 ET); the p1
reports they cite were written at 07:51 ET (`reported_at` 12:51 UTC), so those three stamps are
ahead of the clock by about two hours. They are left unedited; file order is the true order, and
the journal and journey pages list entries in file order.
Learned: the outcome counts make the build's shape visible: a third of the findings are defects
caught by a check or review before they reached a result.
Next: release v0.5.0; M5 (p4 knowledge layer).
Tags: docs, decision, process

## 20261120T0840 — p4 starts: issuer rule, LLM wrapper, extraction pilot v1→v3
Context:  M5 (p4 knowledge layer). CLAUDE.md asks for learning notes before building and the
replay rule must be fixed before any extraction runs.
Tried:    learning notes L08 (bitemporal facts) and L09 (auditable LLM extraction); ADR-0013
fixes D2 (SIC 48 communications and SIC 13 oil and gas), 30 issuers from the 2019-06 universe,
the pilot five (every sixth by rank) and the replay event (first 8-K Item 1.03 in
2019-07..2021-06, nearest-rank control). Built `common/llm.py` (`claude -p`, JSON Schema,
content-hash cache, one retry), EDGAR filing index and documents, `p4` issuers, sections, quote
verification, the fact store; pilot on each issuer's latest 10-K and 10-Q known at 2019-06-30
([report](../reports/p4/pilot/summary.md)).
Result:   v1: 12/15 sections, 115 items, 1 quote not found, 4 wrong among 114 kept (9-month
amount as next-12-months, operating cash flow as free cash flow, a computed midpoint, a dividend
payment as a change). Exhibit 13 fallback: 14/15 sections (one 10-K kept MD&A there). v2 fixed
all four but its new date rule overwrote 3 exact dates with month ends. v3: 136 items, 0 quote
failures, every exact date matching; 1 type error in a skim. A first ad-hoc check said every
value was inside its quote; it matched "3" inside "31". The boundary-aware check now in
`extract.value_in_quote` flags 2 of 136 (facility sizes inferred from "the full amount was
available"), counted in the report. 5.8 s and $0.036 (list) per call: the 840-call budget is ~25 min, not 70.
While checking v2 I marked a debt figure wrong that was right: the table runs 2017 → 2018.
Learned: every prompt fix can break something else, so checks must be mechanical where they can
be (number in quote, date in quote). The checker misreads tables too; precision needs labels by
someone other than the tuner, on issuers not used for tuning. Template frozen at v3.
Next:     scale to 30 issuers (24 months of 10-K, 10-Q, 8-K before the replay date), labelled
sample for precision, then theses, alerts and the replay.
Tags:     experiment, decision (ADR-0013), fix

## 20261120T0917 — p4 extraction at scale: 30 issuers, 4,143 facts
Context:  M5 step 4, after the pilot froze template v3. The replay event and the document window
follow from ADR-0013 mechanically: the earliest Item 1.03 8-K in the window was filed on
2020-04-15 by issuer 20520 (one of the pilot five); control issuer 1437107. Documents: the 24
months before that 8-K's acceptance, strictly earlier.
Tried:    `run.py --step full`: every 10-K and 10-Q in the window, and 8-Ks reporting items 1.01,
1.02, 1.03, 2.03, 2.04, 2.06, 3.01, 3.03, 4.02 or 8.01 (results and Reg FD 8-Ks left out; list
fixed before extraction, design 05 §5), Exhibit 99.1 appended to 8-Ks. Dry run first: 627 calls
planned; I estimated $23 from the pilot unit cost, the run cost $29.80 (10-K and 10-Q sections
are longer than the pilot average). Batches of 10 issuers, stop if over 20 % of calls fail.
Result:   0 failed calls, 864 s wall time (log of the run). Quote not found 79 of 4,012 (2.0 %). The
value-in-quote check flagged 259; a sample showed the check was wrong, not the model: 8-Ks write
amounts in whole dollars. Fixed (F29): 60 flagged. Five issuers' 10-Qs had no standard liquidity
heading, among them the control issuer, which would have made the control look quiet for lack of
text. A fallback heading list, used only when the standard one is absent (F30), added 21 sections
(21 more calls, $1.59; one more in the pilot rerun). Final: 648 calls, $31.39, 4,224 items, 81 dropped (1.9 %), 4,143 kept,
71 flagged (1.7 %) ([report](../reports/p4/full/summary.md)). 28 sections hit the 60,000-character cap.
Learned: the quote failure rate off the tuning set (1.9 %) is the first rate worth quoting; the
pilot's 0 % was a training-set number. Section coverage of the replay pair matters more than the
overall rate. My cost estimate used the pilot median, not the mean section length.
Next:     hand-labelled precision sample on non-pilot issuers; entity resolution; theses and alert
rules; replay plus masked replay and control.
Tags:     experiment, fix

## 20261120T0950 — p4 precision, labelled by agents because no person will label
Context:  Design 05 §8 asked for hand labels by someone who did not tune the template. The user
will not label; the assistant tuned the template and must not grade it.
Tried:    ADR-0014: 30 kept items per kind (seed 20261120) from the 25 non-pilot issuers, sheet
with quote and 400 characters of context each side (`--step sample`); two independent Opus
agents (the extractor is Sonnet), each reading only the guide and the sheet; a row is scored
only where both agree. Dropped the design's "or 10 %" clause: interval width depends on n.
Result:   agreement 90 %. 0.939 on 98 agreed rows (Wilson 0.873 to 0.972); by kind 1.00, 0.905,
0.92, 0.931 (commitments, debt, events, metrics). 22 unclear; floor 0.767
([report](../reports/p4/precision/summary.md)). Six errors both labellers agreed on, none of
which a quote check could catch: whose facility it is, which ratio, a flag without support.
Learned: two machine labellers bound each other's noise, not their shared blind spots; report the
floor next to the estimate. Precision of about 0.9 means roughly one fact in ten that an alert
rests on may be wrong, so alerts must show the quote.
Next:     entity resolution, theses and alert rules, replay with masked and control runs.
Tags:     experiment, decision (ADR-0014)

## 20261120T1000 — p4 replay: E1 and E2 pass, E3 fails; the premises were blind
Context:  Design 05 §6–7. No person writes theses; an agent writing one for the event issuer may
know the outcome.
Tried:    ADR-0015: one standard thesis for all 30 issuers (liquidity covers 12-month
maturities; net leverage at most 6.0x; falsifiers default and covenant amendment), alert rules,
and expectations E1–E4, committed (1ed3bfe) before any alert was computed. Entity resolution as a
view (`resolve.py`): 4,143 facts → 2,923 entities, 21 metric contradictions. Alerts at every
document date of every issuer from facts known then (`--step replay`, no LLM call).
Result:   event issuer: 4 relevant alerts (3 distinct covenant amendments), the first 712 days
before the event (E1 yes, unmasked); control: none (E2 yes); other issuers: 22 of 28 have a
relevant alert (E3 no, the registered "wrong if"); contradictions at exactly 10 issuers (E4 yes,
at the boundary). Premises could be
evaluated at 28 % (liquidity) and 18 % (leverage) of checkpoints, for the event issuer at 1 and
0 of 13; one premise breach in the whole run ([report](../reports/p4/replay/summary.md)).
Review (quant-reviewer) found a counting bug: one event found in two sections of a filing fired
twice (peers' falsifier alerts 73 → 63; issuer counts and E3 unchanged); fixed and tested.
Learned: E3 fails because of the falsifier rule: an undirected covenant amendment fires at 21 of
28 peers. The 712 days is the window's first checkpoint, so the lead time is censored and carries
no timing information; the control's silence happens by chance about one time in five, and the
event issuer was a pilot issuer while the control was not. The premises were never tested
(evaluable at 1 of 13 checkpoints for the event issuer), so the thresholds are untested, not
cleared. Passing E1 alone would have looked like success; the base rate showed it was not.
Nothing was retuned after the result. Logged as ledger trial `p4-replay-standard-unmasked`.
Next:     masked-name replay (needs re-extraction of the event and control documents); then a v2
thesis only as a new ADR and a new trial.
Tags:     experiment, failure, decision (ADR-0015)

## 20261120T1005 — p4 replay: the pilot-issuer confound checked, not found
Context:  the quant review flagged that the event issuer is a pilot issuer (template tuned on its
filings) and the control is not, so E2 (control has fewer alerts) might reflect extraction
quality. Re-extracting the control with the same template returns the cached answer, and
re-picking the control after seeing the result is a choice made on the outcome; neither tests
the worry.
Tried:    `--step confound` (`confound.py`, no LLM call): which documents the event issuer's
alerts came from; facts per document, pilot vs other issuers; and a keyword recall proxy, the
sentences in the extracted sections that mention an amendment or waiver of a credit agreement,
facility, indenture or covenant, and those stating a date from which an amendment could fire.
Result:   0 of the event issuer's 4 alerts come from the tuning documents. Pilot issuers yield
6.1 facts per document (median), the other 25 yield 8.4. The control has 6 distinct amendment
sentences, none dated in range; read by hand, all retell one amendment older than the window.
The event issuer has 20 dated in-range sentences and 13 facts
([report](../reports/p4/confound/summary.md)).
Learned: the control's zero is a true negative under the rules, so E2 stands as read (still weak:
about one in five by chance). The proxy also shows misses at peers (one has 15 dated sentences
and 1 fact): extraction recall for events is uneven, and better recall would make E3 fail by more,
not less. Checking whether a confound changes the answer cost nothing; re-running would have cost
an extraction and tested nothing.
Next:     masked-name replay of the event and control documents (approval for the LLM cost).
Tags:     check, confound, experiment

## 20261120T1035 — p4 masked replay: alerts survive, but the masking did not hide the issuers
Context:  the LLM may know the event issuer's outcome. ADR-0016 (committed 92e9af8 before any
masked call) set the masking rule, an identification probe and expectations M1–M4.
Tried:    `--step masked`: the event and control issuers' 35 window documents re-extracted with
name words, tickers and subsidiary abbreviations replaced and years shifted +12 (shifted back
after extraction); replay with the other 28 issuers' facts unchanged. 39 calls, 0 failed, $2.90
at list price with the probe. The code review before the run caught years followed by a comma
left unshifted, which would have stored dates 12 years early; fixed and tested first.
Result:   event issuer 5 relevant alerts (unmasked 4), first 712 days before (M1 yes); control
none (M2 yes); event keeps at least half (M3 yes); the probe named both issuers with high
confidence, and the control's real year (M4 no). Ledger trial `p4-replay-standard-masked`:
failed on M4 ([report](../reports/p4/replay_masked/summary.md)).
Learned: as registered, M1–M3 passing with M4 failing is not evidence against memory. The
amendment dates came back identical through the shift, and quotes are verified in the masked
text, so memory could change which stated events are picked but not invent them. Masking names
and years is not enough: people, address, products and acquisitions identify an issuer. The
probe should run before extraction, with masking widened until it fails.
Next:     stronger masking only as a new trial (probe first); p4 site page; quant review of p4.
Tags:     experiment, failure, masking (ADR-0016)

## 20261120T1045 — site: p4 page, read from the committed step summaries
Context:  p4 closes for this milestone with stronger masking in the backlog; its results were
only in Markdown reports.
Tried:    a `#p4` view: extraction counts and the agent-labelled precision table, the replay's
expectations E1–E4 with a bar chart of falsifier alerts for all 30 issuers (event and control
highlighted), the confound check, the masked replay's M1–M4 with the probe result, and the p4
findings. The exporter copies counts, CIKs and alert dates from five step summaries; no quotes
and no names reach the site.
Result:   the chart makes E3's failure visible at a glance: the event issuer's 4 alerts sit in
the middle of the peers (the largest has 8).
Learned: a per-issuer view of the base rate says more than the pass/fail line alone; the planned
per-issuer pages are not worth building until the alerts separate issuers.
Next:     quant review of p4.
Tags:     site, p4

## 20261120T1050 — p4 quant review: nothing blocking, three claims weakened, one dating bug
Context:  p4 closes for this milestone (CLAUDE.md: quant review before a module is declared done).
Tried:    read-only methods review of the whole module, reports and ADR-0015/0016.
Result:   no point-in-time leak; masked dates unshift correctly; E3 and M4 failures stand. Found:
(1) an undated event in a 10-Q or 10-K is dated at the period end, passes the 200-day filter and
can fire again each quarter: 9 of the 30 falsifier alerts from 10-Q/10-K filings; E3 moves from
22 to 21 of 28 and still fails. (2) The unmasked replay trial stores no hash of facts or rule
parameters, and its completion would be skipped after a crash. (3) Two claims went too far: the
20261120T1005 entry called the control's zero a true negative, which a keyword proxy over the
extracted sections cannot show; the 20261120T1035 entry said memory could not invent an event,
but event type and date are model labels not checked against the quote.
Fixed:    completion now keys on the trial's ledger status; design 05 §7.1/§7.2 reworded; F35
outcome worked → mixed; F37 added. Not fixed (rule changes need a new ADR and trial): the dating
rule, inputs hash, masked spans, residual year check, tests; all in the backlog.
Learned: filling a missing date with the filing period is a rule decision, not a parsing detail.
Next:     p4 closed for M5; v2 thesis and stronger masking only as new trials.
Tags:     review, p4, failure


## 20261120T1057 — release v0.6.0 reproduce check: p4 from cache, p1 project N moves
Context:  release of milestone M5 (p4 prototype v0); the release checklist reruns every module's
reproduce command.
Tried:    every p4 step (full, precision, replay, confound, masked) with the LLM CLI replaced by
a stub that aborts on a cache miss; then p2 and p1.
Result:   p4 reproduced with zero LLM calls and identical reports (the masked summary's
`calls_from_cache` and `wall_seconds` describe the run, so the first run's record is kept). p2:
only commit hashes, timestamps and runtime changed (not committed). p1: the project-wide trial
count rose from 24 to 26 because the ledger now holds the two p4 replay trials; project DSR fell
to at most 0.0039 (was 0.0043); all 24 verdicts still REJECT. Regenerated p1 reports committed.
Learned: by ADR-0009 the project-wide N counts every registered trial, including ones without a
return series, so an earlier module's reports drift as later modules add trials. That is the
intended price of searching more; a report states its N, and the next release refreshes it.
Next:     release-auditor, tag 20261120T1057_v0.6.0.
Tags:     release, p1, p4

## 20261120T1130 — p4 thesis v2 pre-registered: one dating rule, inputs hash, tests (ADR-0017)
Context:  the quant review found that an undated event in a 10-Q or 10-K is dated at the period
end and can fire again each quarter. ADR-0015's rules may not change after its result.
Tried:    ADR-0017 and `theses/standard_v2.toml`: ADR-0015's thesis plus one rule, events from
10-Qs and 10-Ks count as falsifiers only with a date stated in the text (134 of 1,291 events
lack one; 8-Ks keep the report date, which is the event date). Provenance comes from the
extracted items joined on the source span (unique; all 1,291 event facts match). The trial
registers a hash of its inputs and refuses to complete on different inputs. New tests: 200-day
filter, undated fallback (fires under v1, not v2), point-in-time prefix property, provenance
join. v1 and the masked replay rerun unchanged after the refactor.
Result:   not run yet; this entry and the ADR are committed first.
Learned: this trial cannot be blind: the reviewer already counted its effect (E3 about 21 of 28).
The ADR says so and calls it a correction; directed falsifiers wait for a v3 written blind.
Next:     `--step replay_v2`, trial p4-replay-standard-v2-unmasked.
Tags:     p4, decision

## 20261120T1135 — p4 thesis v2 replay: dating fixed, E3 still fails (21 of 28)
Context:  ADR-0017 pre-registered in ebf0ded; trial p4-replay-standard-v2-unmasked.
Tried:    `--step replay_v2` from the stored facts, with the LLM CLI stubbed to abort on any call.
Result:   E1, E2, E4 met; E3 failed, 21 of 28 other issuers alert (v1: 22). Falsifier alerts 67
→ 59 over all issuers (the review had counted 9 alerts from 10-Q/10-K filings; v2 removes 8).
Event issuer unchanged: 4 falsifier alerts, first 712 days before the event; control zero. 20 of
28 peers still have a falsifier alert; 53 of the peers' 55 are covenant amendments. Inputs hash 435a7661fade… at registration and completion
(`reports/p4/replay_v2/`).
Learned: the dating bug inflated the base rate a little; the base rate itself comes from the
covenant-amendment falsifier, which fires at 20 of 28 peers. A v3 thesis needs a direction on
that event, written before its effect is counted.
Next:     v3 (directed falsifiers) only as a new blind ADR; or stronger masking; or p3.
Tags:     p4, experiment, failure

## 20261120T1126 — p4 thesis v3 pre-registered: covenant amendments get a direction (ADR-0018)
Context:  v2 (ADR-0017) still failed E3; 53 of the peers' 55 falsifier alerts are covenant
amendments, which carry no direction (relief after a breach and a routine extension look alike).
Tried:    ADR-0018 and `theses/standard_v3.toml`: v2 plus one rule, a covenant amendment counts
only with the label `distress`. Labels come from one `claude -p` call per amendment (98 items,
23 issuers) on a masked excerpt, 400 characters either side of the quote, issuer names, tickers
and defined terms replaced, years shifted (`direction.py`, prompt version 1). All 98 excerpts
build with no identifier left (checked without any call). Pilot: 20 items from the 28 other
issuers only, reviewed before the rest; a prompt change after it bumps the version and relabels
everything. Pre-registered: E1–E4 word for word; the sensitivity with `unclear` counted as
distress; a pass counts only after a stronger-masking check (the model picks the label and may
remember the issuer). New tests: directed rule, label join, pilot exclusion, excerpt masking.
Result:   not run yet; this entry and the ADR are committed before any label exists.
Learned: the earlier call estimate (about 400) was wrong; there are 98 amendment items. Also a
correction: the two entries above stamped 1130 and 1135 were committed at 1111 (ebf0ded) and
1114 (84fd1b9); their stamps were ahead of the clock. They stay as written; this note records it.
Next:     `--step direction_pilot` (20 calls), review, then `--step direction`, `--step replay_v3`.
Tags:     p4, decision

## 20261120T1148 — p4 thesis v3 replay: E1–E4 met, a conditional pass resting on one amendment
Context:  ADR-0018 pre-registered in 5ccc960; trial p4-replay-standard-v3-directed.
Tried:    `--step direction_pilot` (20 calls), review of the 20 labels against the definitions
(none wrong; 17 routine, 3 unclear; prompt unchanged), `--step direction` (78 more calls, 0
failed), `--step replay_v3` (no call).
Result:   labels routine 81, unclear 12, distress 5. E1–E4 met: event issuer 1 relevant alert,
712 days before the event; control none; 6 of 28 other issuers alert (v2: 21). Sensitivity with
`unclear` as distress: 9 of 28. Inputs hash 0fee3cf74df3… at registration and completion
(`reports/p4/replay_v3/`). The ledger says `passed`; ADR-0018 reads it as "separates, pending a
look-ahead check".
Learned: the pass rests on one amendment of the event issuer, retold in 5 filings and labelled
distress 2, unclear 2, routine 1. Against the definitions distress is right, but the same change
gets 3 labels from 5 excerpts, so a single label decides E1. Of 3 peer distress labels, 1 is a
test eased to allow an acquisition (the definitions count any eased test). Masked excerpts still
name lenders, counterparties and subsidiaries. Direction removed the false-alarm base rate; it
has not yet shown that the event issuer's label does not come from memory.
Next:     the stronger-masking trial ADR-0018 requires (new ADR, pre-registered, probe first);
label stability across retellings of one amendment as a check in it.
Tags:     p4, experiment

## 20261120T1202 — p4 v3 stronger-masking check pre-registered (ADR-0019)
Context:  v3 passed E1–E4 conditionally (72f1e7a); the pass rests on one amendment and the model
that labels it may remember the issuer; masked excerpts still name lenders and subsidiaries.
Tried:    ADR-0019 and `strongmask.py`: on top of ADR-0016's masker, every capitalised word used
by fewer than 10 of the 30 issuers becomes `NameN`, contacts go; a fixed ladder adds amounts
(level 2) and month and day (level 3). The probe runs first on the event issuer's 13 excerpts
(plus the ADR-0018 excerpts as a positive control) and picks the first level where it names the
issuer in none; then all 98 amendments are relabelled with the prompt unchanged and v3 replays.
Pre-registered: S1 (a level passes the probe), E1–E4 word for word, and how each outcome is
read, including when a fall in labels means masking rather than memory. Checked with no call:
all 98 excerpts build at every level with no rare capitalised word left (1,602 generic words).
Result:   not run yet. Not blind: the ADR-0018 labels and excerpts were read in the v3 review;
no probe or label exists for any strongly masked excerpt.
Learned: the earlier estimate (under 30 calls, event issuer only) left nothing to compare a
masking effect against; relabelling all 98 costs 111 to 150 calls.
Next:     `--step strongmask_probe`, `--step strong_direction`, `--step replay_v3_strong`.
Tags:     p4, decision

## 20261120T1226 — p4 stronger-masking probe has no power; thesis thread stopped (ADR-0020)
Context:  ADR-0019 pre-registered a probe-first stronger-masking check of thesis v3 (711b961).
Tried:    `--step strongmask_probe` (26 calls): the identification probe on the event issuer's 13
excerpts, at ADR-0018's masking (positive control) and at strong-masking level 1.
Result:   positive control named the issuer in 0 of 13, level 1 in 0 of 13 (high confidence 0,
real year 0 in both). Level 1 chosen, S1 holds as written. Trial
`p4-replay-standard-v3-strongmask` registered and abandoned before any relabelling (no power).
Learned: an excerpt of about 800 to 1,000 characters is too short for the probe to name the
issuer even with lender and subsidiary names left in, so "named none" cannot show recognition was
removed. ADR-0019 noted the risk but did not make a powerless probe stop the trial; a probe check
needs its positive control to pass before the treatment means anything. Four trials run on one event
cannot separate a signal from recall.
Next:     v3 stands as "separates this one event, look-ahead not ruled out". p4 thesis work
resumes only with more replay events chosen by a rule written first; the build moves to the
other modules.
Tags:     p4, failure, decision

## 20261120T1240 — p3 started: event labels pre-registered (ADR-0021), learning note L07
Context:  M6 begins after p4's thesis thread stopped (ADR-0020). Design 04 labels issuer-quarters
by redemption or refinancing filings found with a form filter and keyword screen.
Tried:    counted the filings of the 1,324 issuers ever in the universe since 2010-06 (no
download beyond the indexes): 241,559 8-Ks, 57,395 with Item 8.01 and 60,100 with Item 7.01;
605,010 424B2s, most from structured-note filers. One full-text search query ("notice of
redemption", 8-Ks, one quarter) returned 530 hits.
Result:   ADR-0021: candidates from full-text search for nine fixed phrases in 8-Ks, rules
first, one LLM call for the rest; the 424B route deferred; 6-month horizon; D4 = MD&A liquidity
sections (after the structured model). Audit gate by two LLM agents (ADR-0014's method), precision
of positives at least 0.9. Pre-registered L1 (rule precision at least 0.95), L2 (precision at
least 0.9), L3 (event rate 5 % to 40 %). L07 (event prediction and calibration) written first.
Learned: the design's "a few thousand candidates after a keyword screen" hid the cost of the
screen, which must first download the about 100,000 documents it filters; a search index inverts
that. A review before any download tightened the ADR: new-issue 8-Ks (Items 1.01, 2.03) go to
the LLM, not the rule; disagreements count as errors in the precision gate; recall is judged in
its stratum only; the search starts 2009-04 so the 24-month history of the first rows is full.
Next:     `p3_predictive_signals/labels.py`: search, download hits, rules, LLM count reported
before any call.
Tags:     p3, decision

## 20261120T1415 — p3 candidates downloaded; LLM count too high, cut by ADR-0022
Context:  ADR-0021's full-text search ran for nine phrases from 2009-04 (no LLM call).
Tried:    search: 224,758 hits in 89,002 8-Ks; candidates of universe issuers 26,384 filings with
43,258 matched documents, most hits in contract exhibits (EX-4, EX-10, EX-3, EX-2, EX-1). The
rule could settle at most about 6,500, leaving about 20,000 LLM calls and two hours of download.
The download was stopped at about 4,600 documents and ADR-0022 written before any text was read:
only hits in the 8-K body or an EX-99 count, one document per filing, and a keyword pre-filter
(phrase within 300 characters of notes, bonds or debentures) before the LLM; new expectation L4.
Result:   13,606 candidate filings (14,741 issuer rows, 1,167 issuers); 13,604 downloaded, 2
failed. Rule events 2,075 filings, pre-filter drops 4,429, LLM calls needed 7,100 (new-issue
8-Ks 2,955, "tender offer" only 2,682, other 1,463). Documents: median 1,547 words, p99 105,012,
max 2,014,271; 100 M words in all (`--step docstats`, design 04 §3). An exploratory "action
wording" regular expression (not part of any registered step, results not used) matched about
half of each LLM group, including new-issue 8-Ks that say proceeds will redeem older notes.
Learned: the volume problem moved from download to classification. A phrase alone cannot tell
an announced redemption from a new issue's terms or a share tender, and neither a regex nor any
classifier can be chosen without a labelled set; 7,100 is far above the 200-call approval line.
Next:     user decision: build a labelled set of about 150 filings by two agents and score the
regex, a cheap batch model and a hosted decision classifier on it before any full run.
Tags:     p3, data, decision

## 20261120T1435 — p3 reference set: two agents agree on 98 % of 150 filings
Context:  ADR-0023 (written before any label): 150 LLM-route filings, stratified by route
(new issue 62, "tender offer" only 57, other 31, seed 20261120), labelled by Opus 5.5 and
Fable 5.2 through `claude -p` from one guide, on the same 6,000-character excerpt the
classifiers will see. The classifier for the 7,100 is the cheapest of Jev, Haiku 5.5 and
Sonnet 5.5 that reaches precision 0.9 and recall 0.85 on the agreed labels.
Tried:    a 4-call pilot (2 filings, both models), then the 300 calls (no failure).
Result:   agreement 0.98 (L5, at least 0.85: holds). Agreed labels: 96 events, 51 non-events,
3 unclear. Event share by route: new issue 29 of 60 agreed, "tender offer" only 48 of 56, other
19 of 31 (`reports/p3/reference/summary.json`). Fix on the way: `claude -p` now runs without
`ANTHROPIC_API_KEY` in its environment, so a key loaded for the Batches API cannot move the
CLI calls off the subscription. `wilson` moved to `p2_research_validation.stats`.
Learned: about two thirds of the LLM route are events, so the pre-filter already removed most
of the noise; the hard group is new-issue 8-Ks, split about evenly. With 96 agreed events,
recall is measured to about ±0.07.
Next:     `--step compare` once both API keys are in `.env` (300 batch requests, 150 Jev calls).
Tags:     p3, experiment, decision

## 20261120T1459 — p3 classifier comparison: Jev clears both bars and is chosen
Context:  ADR-0023's comparison on the 147 agreed reference filings (96 events): Haiku 5.5 and
Sonnet 5.5 through the Message Batches API with the ADR-0021 prompt and quote check, Jev
(`typesafe/jev-1.13`) through OpenRouter's decision endpoint with one yes/no question,
threshold 0.5 (fixed in code before the run). Same 6,000-character excerpt for all.
Tried:    one Jev test call, then 2 batches of 150 and 150 Jev calls; no failure.
Result:   precision / recall (Wilson 95 %): Jev 0.979 [0.927, 0.994] / 0.979 [0.927, 0.994];
Sonnet 0.976 [0.918, 0.994] / 0.865 [0.782, 0.919]; Haiku 0.910 [0.826, 0.956] / 0.740
[0.644, 0.817]. Choice by the rule: Jev. L6 (Sonnet clears both) holds; L7 (Jev misses the
precision bar) is wrong. Cost of the 150: Jev about $0.008 (197k input tokens), so about
$0.40 for the 7,100; the two batches used 281k input tokens each.
Diagnosis (no rescoring, the choice does not depend on it): every Claude miss is a filing the
model called an event whose quote failed the check: over 40 words (Haiku 10 of 25, Sonnet 11 of
13) or not verbatim (typographic apostrophes, small edits). The quote check, not the model's
judgment, cost the Claude candidates their recall.
Learned: a classifier trained for decisions, given the same definition, matched two frontier
models' agreed labels on 144 of 147 filings for about a fortieth of Sonnet's batch cost. A
verbatim-quote check with a word limit rejects correct answers; if Claude labels are used later
(the audit), the check needs typographic normalisation and a longer limit, in a new record.
Next:     the full Jev run on the 7,100 (above the 200-call line: waits for approval), storing
the excerpt offsets as the source span (ADR-0023); then events, labels and the ADR-0021 audit.
Tags:     p3, experiment, decision

## 20261120T1508 — p3 Jev labels all 7,100 LLM-route filings
Context:  ADR-0023 chose Jev (precision 0.979, recall 0.979 on the reference set). The compare
report now also carries, for analysis only, scores by route, recall before the quote check
(Haiku and Sonnet 1.0 before, 0.74 and 0.865 after) and the reasons quotes failed
(`reports/p3/compare/report.md`). The excerpt is now built from `labels.llm_spans`, whose
character offsets are stored as each Jev label's source span.
Tried:    `--step classify`: one Jev call per filing, threshold 0.5, 8 workers.
Result:   7,100 filings, 0 failures, 7,017 calls (83 filings share an identical excerpt and its
cached answer); 9.1 M input tokens, billed $0.38. Events 4,865 (68.5 %): new issue 1,490 of
2,955, "tender offer" only 2,412 of 2,682, other 963 of 1,463. p_yes: 1,382 at or below 0.1,
3,409 above 0.9, 722 between 0.3 and 0.7 (`reports/p3/classify/summary.json`).
Learned: the event share (68.5 %) matches the reference set's (96 of 147, 65 %), as it should if
the sample was representative. The 722 filings near the threshold are where errors concentrate;
the ADR-0021 audit draws its LLM positives and negatives from these labels.
Next:     merge rule events (2,075 filings) and Jev events into the event table, build the
issuer-quarter labels, check L3 (event rate 5–40 %), then the audit (L1, L2, L4).
Tags:     p3, experiment, data

## 20261120T1532 — p3 labels built (12.9 %) and audited: the gate holds, the rule is less precise than expected
Context:  ADR-0021's event table and issuer-quarter labels, then its two-agent audit with
ADR-0022's filtered stratum. Approved: about 240 `claude -p` calls (Opus 5.5, Fable 5.2, the
ADR-0023 guide). Choices made in code before the run: the LLM positives are Jev positives; a Jev
label applies to every co-registrant of its filing; the recall stratum is drawn from the
universe issuers' filing index (Item 8.01 or 7.01 8-Ks followed within 92 days by a 424B2 or
424B5), and since a non-candidate has no phrase to centre on, its excerpt is the first 12,000
characters of the 8-K body and its EX-99 exhibits.
Tried:    `--step labels` (no LLM), then `--step audit` (seed 20261120, 120 filings, 2 already
labelled in the reference set and read from the cache).
Result:   labels: 7,311 event rows (rule 2,205, Jev 5,106), 30,500 issuer-quarters over 61
decisions, 3,938 labelled 1 = 12.9 % (L3 holds; rule events alone 5.6 %); by year 8.6 % (2023)
to 20.9 % (2020). Audit: agreement 117 of 120. Rule 13 of 15 (L1 wrong); Jev positives 15 of
15; gate 28 of 30 = 0.933 [0.787, 0.982] (L2 holds); Jev negatives 1 agreed miss of 30 plus 1
disagreement; filtered 0 of 30 plus 2 disagreements (L4 holds); recall stratum 0 of 30, recall
interval [0.31, 1.0] (`reports/p3/audit/summary.json`, `reports/p3/labels/summary.json`).
Diagnosis: the two rule errors are cases the item test cannot see: a new convertible issue filed
under Item 8.01 (not 1.01 or 2.03), and an earnings release (Item 2.02) that recounts
redemptions already done. Neither is a judgement error of the rule's phrase window.
Learned: the expected 25–40 % event rate (said in conversation, not registered) was too high:
with 500 issuers per decision, about one in eight quarters is followed by an announced
redemption or tender. The rule, written to need no LLM, is the weaker labeller (0.867 against
Jev's 15 of 15); excluding earnings releases is a candidate fix and would need its own record.
With 30 rows the recall stratum cannot tell 1.0 from 0.31; only a larger draw would.
Next:     features from point-in-time fundamentals, then the logistic baseline and shallow trees
through p2; the rule's precision is a known label-noise source stated in the report.
Tags:     p3, experiment, failure

## 20261120T2210 — p3 structured model passes p2: GBM Brier skill 0.028 over the naive history
Context:  ADR-0024 fixed 16 features, a logit and a depth-3 GBM, the purged walk-forward and
expectations M1–M5 before any fit. A pre-run methodology review then found a look-ahead path:
tickers are as of retrieval, so a missing equity return marked issuers that later stopped
trading, often after a change of control that triggers a tender. ADR-0025 dropped `eq_ret_3m`
(15 features remain) and fixed four smaller mismatches, still before any fit; both were committed
(20f5a5f) before the run. `xbrl_facts` was rebuilt from the stored archive with cash and the
maturity-schedule tags; earlier rows are identical.
Result:   one run, family `p3_events_v1` (two trials, closed before the fit); 20,500 test rows,
41 decisions 2016-05 to 2026-05, 11 folds, event rate 13.2 %. Brier: overall rate 0.1146, naive
history 0.1064, logit 0.1049, GBM 0.1033. M1 holds (naive history vs overall rate, skill 0.072).
GBM skill vs the naive history 0.028 [0.016, 0.042], vs p2's past base rate 0.098, AUC 0.737:
p2 PASS, M2 holds (point inside 0.02–0.10), M3 holds (no leak flag). Logit 0.014 [0.000, 0.029],
PASS by a hair; M4 holds. M5 holds: GBM 0.021 in 2016–2021 blocks, 0.043 in 2022–2026. Top-decile
event rate 37 % against 3 % in the bottom decile. The logit's largest mean coefficients are past
events (count), interest coverage (negative) and the 10-year yield level (negative).
Why it matters: the skill is real but modest, and most of it is history the reference only
sees as yes/no: the event count, plus coverage and the rate level. The coupon gap has one Baa
bucket and carries little. Label noise (rule precision 13/15) caps every score alike.
Next:     ADR-0021's text features (MD&A liquidity sections) are judged against this same
reference; quant-reviewer on the module before it is declared done.
Evidence: reports/p3/model/summary.json, reports/p3/validation/, docs/decisions/0024-*, 0025-*
Tags:     p3, experiment, decision

## 20261120T2227 — p3 permutation importance corrects the earlier feature claim
Context:  the model entry above said the skill came "mostly from" past events, coverage and the
10-year yield. That rested only on the logit's mean standardized coefficients, which are not an
importance measure: correlated features split a coefficient, and a coefficient's size is not its
contribution to the Brier score. Measured properly here: out-of-fold permutation importance for
both models. Each fold's model is refit as in the registered run (largest gap to the stored
predictions 0.0); on its test block one feature, or a feature group jointly, is shuffled 20
times and the rise in Brier is recorded. Descriptive, not a trial: nothing is refit on the
results.
Result:   past events dominate both models (Brier rise 0.0164 GBM, 0.0143 logit; 11 of 11 folds;
AUC drops by 0.17 and 0.14). Next, both models: the balance-sheet group (0.0011 and 0.0009,
11 of 11), then size; for the logit, coverage alone (0.0006, 11 of 11); for the GBM, maturity
(9 of 11) and refinancing (8 of 11) as groups. The rate group shows no reliance in either model
(range crosses 0), although the logit's 10-year coefficient has the same sign in all 11 folds.
That is a limit of the method: rates are equal for every issuer at a decision, and a shuffle
inside a 4-decision block mixes only 4 values. The single-bucket coupon gap shows nothing alone.
Correction: the earlier "rate level" claim is withdrawn as unsupported (not refuted: the method
cannot test it well); "coverage" holds for the logit, and
the balance-sheet group as a whole holds for both. Shuffling past events leaves both models
worse than the naive history (the reference uses history too), so permutation cannot say how
much skill is history beyond the reference; a retrain without it would be a new trial.
Evidence: reports/p3/importance/report.md, reports/p3/importance/summary.json
Tags:     p3, experiment, fix

## 20261120T2238 — p3 charts; the skill is concentrated in the 2022–2023 test blocks
Context:  charts of the registered p3 results, drawn from the stored predictions and summaries
(`--step figures`, `p3_predictive_signals/figures.py`). Nothing is fit, so no trial is added.
The SVGs are byte-identical on a rerun.
Result:   the per-block chart shows something the pooled numbers hid:
- Skill against the naive history is above 0 in 9 of 11 blocks for the GBM and 8 of 11 for the
  logit.
- The 2022 and 2023 blocks give about 0.075 each (GBM 0.075, 0.074; logit 0.081, 0.058). The
  2016–2021 blocks range from −0.016 to 0.049.
- The last block (one decision, 500 rows) is below 0 for both models (GBM −0.020, logit −0.039).
Calibration: the GBM's largest gap between mean prediction and observed rate in a decile is
0.019, with 1 of 10 deciles outside its 95 % binomial interval. The logit's is 0.033, with
5 of 10 outside: it underpredicts the 7th decile and overpredicts the top one.
Reading:  the pooled skill leans on two years. Nothing here says why; that those years follow
the start of the 2022 rate rises is a hypothesis, not a result. The rate features' importance
is understated by construction (importance entry above). Testing it needs a pre-registered
trial.
Evidence: reports/p3/figures/README.md, reports/p3/figures/*.svg
Tags:     p3, result

## 20261120T2302 — p3 quant review: level vs ranking, calibration intervals corrected, logit PASS fragile
Context:  the quant-reviewer read the whole p3 module before it is declared done. Nothing was
blocking: pre-registration (ledger, commit `20f5a5f`, ADRs unchanged since), purging (outer and
inner), point-in-time handling and every reported number checked out. The findings were about
reading the results. The checks below are descriptive (`--step diagnostics`,
`p3_predictive_signals/diagnostics.py`): stored predictions only, no fit, no new trial.
Result:
- **Level vs ranking.** The reference is shifted in log-odds to the model's mean in each test
  block (no labels), so the remaining skill is ranking. GBM keeps 0.0245 of 0.0284; logit keeps
  0.0032 of 0.0136. Both have AUC above the reference in 10 of 11 blocks. So the GBM's gain is
  mostly ranking; the logit's is mostly getting the block's event rate right, which rests on 11
  blocks.
- **The reference's own noise.** A new null test (labels independent of features) showed the
  models beat the naive history by about 0.005 even then: its 20 cell rates are estimates. On
  the real panel's larger cells the expected free skill is about 0.0014.
- **Calibration intervals were too narrow.** The binomial interval treated correlated rows as
  independent; the bootstrap (41 dates, 2-date blocks) is itself approximate but wider. With a bootstrap over 2-decision blocks, deciles outside the interval: GBM 1,
  logit 1 (was 5), reference 3 (was 4). The 20261120T2238 entry's "5 of 10" is superseded.
- **The logit's PASS is fragile.** Its lower bound is 0.0002 with p2's seed and about −0.001
  with seeds 1 to 4; block lengths 1 to 8 give −0.0007 to 0.0067. The registered verdict stands
  and is not rerun; read it as borderline. GBM's lower bound is 0.016 to 0.023 across blocks.
- **Per regime** (date-block intervals): logit 0.006 [−0.009, 0.023] and 0.030 [0.002, 0.064];
  GBM 0.021 [0.006, 0.038] and 0.043 [0.021, 0.070].
- **"Leans on two years" was overstated for the GBM.** Without the 2022 and 2023 blocks the
  logit's skill is 0.004 and the GBM's 0.020.
- **Documentation.** Design 04 said isotonic calibration above 1,000 rows and listed log loss as
  a metric; the code always uses Platt and reports no test log loss. §5–§9 now match the code.
  ADR-0025's header date (2245) is later than its commit (22:09:49, `20f5a5f`) and the ledger
  registration (22:09:57): the content was committed before the run and the header time is a
  typo. Accepted ADRs are not edited, so this entry is the correction.
- **Tests added:** the null property (two seeds), rates use only values known at the decision,
  the naive history reads no test labels, and the diagnostics functions.
Not changed, now stated as limitations in design 04 §9: labels count filings, not transactions
(the GBM keeps skill 0.022 on rows with no event in the prior 91 days); balance-sheet inputs can
be up to 15 months old and come from different periods; `feature_available_at` does not cover
the event and issue counts (their windows are tested in `counts_before`). p2's moving-block
bootstrap does not wrap around, so the first and last dates are drawn less often; changing it
would change every earlier verdict, so it is left for a p2 decision.
Next:     p3 structured model done. Open, each a new pre-registered family if pursued: a
reference that tracks the recent event rate; labels merged into transactions; text features.
Evidence: reports/p3/diagnostics/summary.json, reports/p3/figures/README.md,
docs/design/04_p3_predictive_signals.md, tests/p3/test_diagnostics.py, tests/p3/test_models.py
Tags:     p3, review, fix

## 20261120T2340 — M6 marked done; p3 page on the site; hosting deferred
Context:  closing M6 after the quant review (F50). README, backlog and the site's module list
now show p3 as prototype v0 (commit `d0fa42d`). The schedule's next slot was putting the site
online with deploy on push.
Decision: hosting deferred; the site stays local (`make site-serve`) for now. Every free option
for a private repository needs an account-side step (a paid plan for Pages on a private repo, or
connecting a third-party host), and the page would be public to anyone with the link. Built the
p3 page instead, so the site covers every module with a report.
Result:   `#p3` view, read from `reports/p3/{labels,audit,model,diagnostics,importance}/summary.json`
through `site_export.load_p3`: skill table with intervals, ranking-only skill and verdicts; event
rate by score decile; calibration and regime table; feature-group importance; label audit and the
pre-registered expectations. Nothing is recomputed in the browser. Checked at 1280 and 400 px:
no console errors, no horizontal scroll.
Next:     hosting when chosen (backlog, site row 1); p5 page with its report.
Evidence: site/app.js, site_export/run.py, docs/design/07_site_and_reports.md §7
Tags:     site, p3, milestone

## 20261121T1529 — Site home: four capabilities, each with evaluation and risks
Context:  the overview page listed modules as cards and read as a lab notebook, not as a
statement of what the platform delivers. A first rewrite (uncommitted) told it as six
capabilities stacked bottom-up; review found overlap and invented names.
Decision: keep only capabilities that cannot be removed without losing their value. Data is an
input that would be bought from a vendor (the public-data `common` layer stands in for it), so
it is not a capability. Validation is a step, not a component: it becomes the Evaluator inside
autonomous research, whose definition is generate, test and evaluate. Result: one entry point
(Agent Studio: summon agents, every result judged by the Evaluator, a person approves), two
engines (Knowledge Engine: facts with sources plus the PM's judgement written down as skills,
and actions on both; Signal Forge: predictive signals), one outlet (Systematic Credit). Each
capability carries a measure table and a risk/control table; unbuilt measures say "next".
Result:   `#overview` and four `#cap-*` pages; Notebook and technical pages unchanged apart from
labels (p2's "referee" is now the Evaluator). Old routes (`#cap-data`, `#cap-firewall`, ...)
redirect. Checked every route: renders, no horizontal scroll at 400 px.
Failure:  the evidence is uneven and the pages say so: the Studio's orchestration is not built
(only the Evaluator, p2), the Knowledge Engine's alerts are too noisy to act on (F33),
and no PM know-how has been distilled into skills yet.
Next:     a first research agent under the Evaluator (p5); alert precision floor in p4.
Evidence: site/app.js, site/style.css, docs/design/07_site_and_reports.md, F51
Tags:     site, design

## 20261121T1557 — Site rebuilt in Next.js with static export (ADR-0026)
Context:  the site had grown to four capability pages, nine notebook views, six SVG charts and
three filters, all in one hand-written `app.js` of HTML string templates and hash routes. A
renamed report field would fail silently, and escaping was by hand.
Decision: Next.js (App Router, TypeScript) with `output: "export"` in `web/`, replacing `site/`
(ADR-0026). `site_export` stays the only reader of report files and now writes
`web/data/site.json`; pages read it at build time and only format it. Interactive parts are small
client components. Dependencies pinned to exact versions older than two weeks.
Result:   14 routes pre-rendered (`/`, four `/capabilities/*`, `/notebook/` and eight technical
pages). Checked in the browser: every route shows its heading and content, trial rows expand,
filters work, `/#cap-firewall` redirects to `/capabilities/studio/`, no console errors, no
horizontal scroll at 390 px. `npm run typecheck` and `npm run build` pass; CI gains a web job.
Tests now read `web/data/site.json`, check the layout's noindex metadata and that no page reads
a report file directly.
Next:     hosting (Design 07 §6) when chosen; the p5 page with its report.
Evidence: web/, docs/decisions/0026-site-nextjs-static-export.md, docs/design/07_site_and_reports.md §7.2, F52
Tags:     site, decision

## 20261121T1627 — Site renamed Crediverse; home page rebuilt as a landing page with motion
Context:  the home page read as a document (label, heading, four rows), and the name "Credit
Research Lab" described a repository, not a product. Names considered and dropped: generic ones
already used by credit-data products, and abstract ones that said nothing about credit.
Decision: product name Crediverse, set once in `web/lib/brand.ts`; every page title uses it
through the root layout's title template. An original mark (three bars) replaces nothing but text.
Home page rebuilt: a hero scene that performs the Signal Forge result (question types in, decile
bars grow, the issuer's own history is drawn as the reference, the Evaluator verdict lands), a
proof strip of four numbers, banded sections (warm, one dark "design rules" band), capability
tabs that advance every 8 s, and a closing call to the Lab Notebook. Motion is CSS-only
(`web/app/motion.css`); `web/lib/motion.ts` only sets `data-inview` and drives the tabs.
Capability and notebook pages stay static: motion there would not explain anything.
Result:   typecheck and build pass. Browser checks: the scene plays once on entry; tabs advance
and pause on hover; no horizontal scroll on any of the 12 pages at 1280 or 390 px; with reduced
motion everything renders in its final state; light and dark both read correctly. A first
attempt overflowed by 56 px because `main`'s gap also applied to the new grid columns; fixed.
Next:     record the 5-minute walkthrough against this page.
Evidence: web/app/page.tsx, web/components/HeroScene.tsx, web/app/motion.css, F53
Tags:     site, design

## 20261121T1632 — Each capability names the roles that use it
Context:  the capabilities said what they do but not whose work they change.
Decision: each capability now lists who works with it and what they do with it: AI team,
quant research, portfolio manager, credit analyst, trader and risk. The home-page tab shows the
roles as chips ("Used by"); each capability page has a "Who uses it" section with one line per
role. The data sits in one `users` field in `web/lib/capabilities.ts`.
Result:   typecheck and build pass; checked at 1280 and 390 px, no horizontal scroll.
Evidence: web/lib/capabilities.ts, web/app/page.tsx, web/app/capabilities/[id]/page.tsx
Tags:     site, design

## 20261121T1642 — Capability map redrawn as an architecture diagram with roles
Context:  the home page's capability map was a stack of boxes with text arrows; it showed the
flow but not who works where.
Decision: hand-drawn SVG diagram in layers, read bottom-up: inputs, the two engines, the Evaluator
as a gate with a check where each result crosses it, then the entry point and the outlet. Roles
appear as badges on each box; a role picker highlights where a role works and lists what it does.
Lines from roles to boxes were rejected (fifteen crossings). Phones get their own narrow drawing.
Result:   typecheck and build pass; no horizontal scroll at 1280 or 390 px; light and dark
checked; role selection verified in the browser. F54.
Evidence: web/components/ArchDiagram.tsx, web/app/page.tsx, F54
Tags:     site, design

## 20261121T1647 — Home page rewritten as a briefing for a pilot decision
Context:  the home page read as a product landing page; its readers decide whether to fund a
pilot, and a landing page hides the failures and the ask behind tabs and buttons.
Decision: briefing order: answer first (status, next step, decisions asked for), four-point
summary, proof strip, one exhibit with a pass/not-yet/failed scorecard, architecture diagram,
capabilities table, controls, staged proposal with the pilot gate, decisions asked for. Auto
tabs, the dark band and the call-to-action buttons removed.
Result:   build passes; no horizontal page scroll at 1280 or 390 px. F55.
Evidence: web/app/page.tsx, docs/design/07_site_and_reports.md, F55
Tags:     site, design

## 20261121T1652 — Home page reduced to the architecture
Context:  the briefing version mixed the design with build progress, results and asks; the
reader wants the architecture alone.
Decision: home page keeps the diagram, capability cards (delivers, used by, checked by, key
risk), the request flow and the design rules. Status, numbers, pilot stages and asks removed;
they stay on capability pages and in the Lab Notebook. Hero scene component deleted.
Result:   build passes; no horizontal page scroll at 1280 or 390 px. F56 (supersedes F55's page).
Evidence: web/app/page.tsx, docs/design/07_site_and_reports.md, F56
Tags:     site, design

## 20261121T1730 — Architecture diagram rebuilt; the PM is the one user
Context:  the diagram looked incomplete and used vague labels ("questions in, sourced results
out"); the page lacked colour, tags and icons; six roles spread the design across teams.
Decision: diagram rebuilt as a CSS grid with every connector naming its payload, the PM at both
ends (question in, evidence pack out; sign-off before a portfolio), the Evaluator band with the
ledger and published failures, and four inputs named. One colour and icon per capability; tags
coloured by meaning. Users cut to the PM alone: peer research teams and the builders are not
users. Role picker and badges removed; each capability states what it gives the PM.
Result:   typecheck and build pass; no horizontal page scroll at 1280 or 390 px. F57.
Evidence: web/components/ArchDiagram.tsx, web/app/page.tsx, F57
Tags:     site, design

## 20261121T1735 — Knowledge Engine defined as an active knowledge layer
Context:  the Knowledge Engine read as fact extraction plus alerts; it did not say what makes a
knowledge layer more than search.
Decision: its page now carries the four kinds of knowledge, the L0 to L4 maturity ladder (target
L4, active), five alert triggers, the thesis record with monitored premises, an illustrative
alert ending in a decision trace, and ways to capture unwritten PM judgement. Two risks added:
stale theses (one owner, 90-day coverage trigger) and non-public information (walled off).
Result:   page builds; prototype evidence unchanged. F58.
Evidence: web/components/KnowledgeLayer.tsx, web/lib/capabilities.ts, F58
Tags:     site, design, p4


## 20261121T1750 — Autonomous Agent Studio is the AI team's workbench
Context:  the diagram had the PM asking questions in the Agent Studio; in practice the PM does not
use it. Only the AI team uses it to research and explore new ideas.
Decision: renamed to Autonomous Agent Studio, role "Workbench", for the AI team only. The
diagram's top-left is the team posing ideas (idea in, evidence pack out); the PM's end lists
premise alerts, briefs and signals plus strategy sign-off. Request flow starts at the team's idea.
Result:   typecheck, build and tests pass. F59.
Evidence: web/components/ArchDiagram.tsx, web/lib/capabilities.ts, F59
Tags:     site, design, p5

## 20261121T1820 — Architecture redrawn as a flywheel
Context:  the PM will not interact heavily with the platform; the AI team runs it. A
request pipeline with the PM at both ends misdescribed that.
Decision: home page now shows a six-stage flywheel (Know, Explore, Test, Signal, Invest, Learn)
with the team at the hub and three light PM touchpoints; the Autonomous Agent Studio as an inner
flywheel (Propose, Build, Test, Report, Remember) with components marked built or planned; the
Knowledge Engine as a stack: vendor knowledge graph, the team's knowledge layer, context graph,
services. The layered diagram component was deleted.
Result:   typecheck, build and tests pass; no horizontal scroll at 390 px. F60.
Evidence: web/components/Flywheel.tsx, web/components/Platform.tsx, F60
Tags:     site, design

## 20261121T1850 — Evaluator is no longer a stage of the main flywheel
Context:  Test appeared as stage 3 of the platform wheel and again as step 3 of the Studio's
inner wheel; it filters work rather than producing an output for the next stage.
Decision: main wheel cut to five stages (Know, Explore, Signal, Invest, Learn). The Evaluator stays
mandatory and independent: step 3 of the Studio loop (tagged independent), a referee tag at the
hub, and the "checked by" tag on every capability. A checkpoint on the Explore to Signal arc was
rejected as cluttering the wheel.
Result:   build and tests pass. F61.
Evidence: web/components/Platform.tsx, F61
Tags:     site, design

## 20261121T1910 — Systematic Credit: agent judgement, fixed rails
Context:  v0's classic factors found no edge after costs; the question was whether the capability
can be run by agents, and the answer wanted was more than agents operating a fixed engine.
Decision: three levels (agents operate, agents judge inside the signal, agents build the book with
a thesis per position), level 3 the target. Accounting, costs, limits and liquidity stay fixed code
at every level; the PM approves rules and limits. Agent books judged forward (paper trading, dates
after the model cutoff) against the rules-based book, because a model's backtest over years it has
read is contaminated. Name kept as Systematic Credit. ADR-0027.
Result:   design only; page, capability data and the p1 design doc updated. F62.
Evidence: docs/decisions/0027-p1-agent-judgement-fixed-rails.md, F62
Tags:     p1, design, site

## 20261121T2020 — Flywheel prototype design simplified (v0.2.0)
Context:  review of the v0.1.0 design for simplicity before any code.
Decision: every part kept only if a stage of the first full turn reads it or the acceptance test
needs it. Know cut to one read function (no extractor, entity graph or premise monitor); one
kernel clock replaces the Invest simulator; Brier computed once, in Learn; thesis and PM rating
removed from the contracts; mock world reduced to leverage, ratings, returns and noise; liquidity
rail deferred. Two acceptance errors fixed: a 4-quarter outcome cannot appear one turn later
(now turn t+4), and "all noise rejected" on one seed is luck (now rates over 20 seeds).
The prototype gets one A.B.C version (`docs/design/flywheel/VERSION`, `make flywheel-version`).
Result:   snapshots 20261121T2020_v0.2.0; skill `prototype-stage`. F63.
Evidence: docs/design/flywheel/, scripts/bump_version.sh, F63
Tags:     design, cut, process

## 20261121T2115 — Flywheel components get their own versions (v0.2.1)
Context:  the components will be deepened one at a time, so one system number cannot say which
component changed or how far each one has come.
Decision: keep the system A.B.C (`VERSION`, names each snapshot) and add one A.B.C per component
(`VERSION.<component>`, seven files, all starting at 0.2.0). A component's number moves only when
it changes; a contract belongs to the component that produces it; the system moves on every
snapshot by the largest part any component moved, or by a patch. Rejected: a version only per
component (no single name for a snapshot) and one TOML file of versions (needs a parser; the bump
script already handles one file per number).
Result:   snapshots 20261121T2114_v0.2.1 with each component's version in its heading;
`make flywheel-component`; the README Components table keeps each component's change history;
a test checks every version file is A.B.C and listed in the README. F64.
Learned:  the snapshot generator replaced the wrong section in one snapshot file (build order overwritten
by the new versioning text); review caught it before commit and the file was regenerated.
Next:     sign-off on the four open decisions.
Evidence: docs/design/flywheel/, Makefile, tests/test_bump_version.py, F64
Tags:     design, process

## 20261121T2118 — Flywheel prototype signed off; Design 08 and ADR-0028
Context:  the v0.2.1 design left four questions open; all four recommendations were approved.
Decision: a standalone `flywheel/` package reusing `common.pit` and p2; scripted agents for all
of v0 behind the LLM interface (the Idea agent moves to `claude -p` after the skeleton passes);
command line and JSON output, no site page; downgrades only. ADR-0028.
Result:   docs/design/08_flywheel_prototype.md (architecture, contracts with owners, components,
build order, acceptance, "Why these choices", glossary). No code yet.
Learned:  writing the contracts with an owner per arc fixes which component a contract change bumps.
Next:     build step 1: Mock World + PIT store with look-ahead tests.
Evidence: docs/design/08_flywheel_prototype.md, docs/decisions/0028-flywheel-prototype-scope.md
Tags:     decision, design ([ADR-0028](decisions/0028-flywheel-prototype-scope.md))

## 20261121T2149 — Flywheel step 1: mock world and PIT store; review caught a late cause
Context:  build step 1 of Design 08: the mock world and the PIT store, with look-ahead tests.
Tried:    `flywheel/world.py` (200 issuers × 40 quarters, one planted cause in `TRUTH`, ten
random-walk decoys `field_01`–`field_10`) and `flywheel/store.py` (append-only, `as_of(t)`).
A first test caught financial source ids shared by all 11 fields of one report. A quant review
then found the cause dated after its effect: a quarter-q downgrade was driven by quarter q's
leverage, published 45 days after q, so only a look-ahead model could learn it well (honest
pass rate about 14 / 20 in the reviewer's simulation). It also found that the store accepted
back-dated records and that `len(store)` counted future rows.
Result:   ratings now react to published financials: quarter-q hazard uses the change to q−1
and the downgrade falls after that report. Store appends carry the clock time; back-dating,
non-datetime times and `len` are gone. 20 seeds: 85–121 downgrades (mean 101.8, 5.09% a year).
`scripts/flywheel_honest_power.py`: real factor median clustered t 3.5, passes 18 / 20; ten
decoys pooled (200 null trials) 4% clustered vs 22% ordinary. 41 flywheel tests; with the old
timing put back, the fit and alignment tests fail; with the loss booked a quarter late, the
return test fails. Self-review rounds 1 and 2 added: no append without a clock time, a missing
source id rejected, renamed-away code still gated, tests for the clustered fit. Design snapshot v0.2.2 (world 0.2.1, kernel
0.2.1).
Learned:  a planted cause must be public before its effect, or the acceptance test rewards a
leak; and the honest pass rate sits on the 18 / 20 bar (P(pass) about 0.68), so b = 2.0 is
fixed now and any change before step 3 is a recorded world revision.
Ordinary standard errors overstate significance for random-walk fields with overlapping labels.
Next:     build step 2 (clock and walking skeleton); step 3 scoring with clustered errors and a
b = 0 check.
Evidence: flywheel/, tests/flywheel/, scripts/flywheel_honest_power.py,
docs/design/flywheel/20261121T2147_v0.2.2_flywheel_prototype_en.html, F65, commit 89429de
Tags:     experiment, failure, fix

## 20261121T2150 — English only in the repo; three-round review gate for code commits
Context:  translated copies of design snapshots were tracked; and bugs in step 1 were caught
only by tests and a reviewer after the fact.
Decision: no Chinese version of any file is tracked; translations live in the ignored
`private.docs/`. Every commit that stages code needs a self-critique and three review rounds
recorded for that exact staged diff (`self-review` skill); `scripts/review_gate.py`, run by the
pre-commit hook, blocks the commit otherwise. The record is keyed by the hash of the staged
diff, so the last round must have seen what is committed. Rejected: one parallel review only
(the existing commit flow), because a fix made after it is never reviewed.
Result:   11 tests for the gate (missing record, changed diff after review, incomplete record,
docs-only commits pass). F66.
Next:     run the gate on the step 1 commit (done: 89429de passed it).
Evidence: commits 42c2542, 7cdc5b3, scripts/review_gate.py, .githooks/pre-commit, .claude/skills/self-review/SKILL.md, F66
Tags:     process

## 20261121T2231 — Flywheel step 2: the walking skeleton runs; the real factor lacks power
Context:  build step 2 of Design 08: the clock and the thinnest version of all five stages.
Tried:    `flywheel/kernel.py` (clock `turns`, one feature and label definition `panel`, a
logistic fit), `contracts.py`, `know.py`, `explore.py` (22 scripted specs, judged once by
p2 `evaluate_signal` on walk-forward predictions), `signals.py`, `invest.py` (one rule, two
rails, 25 bp costs), `learn.py`, `run.py`. First turn at quarter 28, one turn per quarter.
A unit test caught Explore closing the family at Q[19] with only the 11 level specs, so the
change specs could never join it; fixed by registering a family whole once every spec has the
history. A quant review found no look-ahead and the label windows and trial counting correct,
but: Learn ran after Know, so a trace reached Know at t+5, while the run's check rebuilt
Contexts after the turn and passed anyway; a Learn test survived counting pre-decision
downgrades; a single-pass BH judging was not tested; restore decisions had no reasons; N came
from the full world. All fixed: Learn resolves at the start of the turn and the check now uses
the Contexts the loop built (present at t+4, absent at t+3); a control issuer downgraded just
before the decision; `n_trials` 22 and not provisional asserted; `Score.fact_ids` feeds the
reasons; N is the universe known at t; a crash after registration fails the open trials.
Result:   20 seeds (100 s): the real factor passes in 6 of 20 (acceptance needs 18); decoys
pass 12 of 400 trials (3%, inside 5%); all 632 resolved traces are in the Context at t+4, none
earlier. 57 flywheel tests; the reviewer's two Learn mutations now fail them. Snapshot v0.3.0
(kernel, signal, invest, learn 0.3.0; explore 0.2.1).
Learned:  the loop closes and the null rate is in range, but p2's out-of-sample Brier test at
quarter 28 (12 test dates) is far weaker than the in-sample clustered t of step 1 (18 / 20).
Power, not leakage, is step 3's problem; nothing is tuned here.
Next:     step 3: measure the evaluator's power and the b = 0 rate before the acceptance run;
any change (judging later, more test dates, b) is a recorded trial or world revision.
Evidence: flywheel/, tests/flywheel/test_skeleton.py,
docs/design/flywheel/20261121T2228_v0.3.0_flywheel_prototype_en.html, F67, commit cd53f68
Tags:     experiment, failure, fix

## 20261121T2253 — Flywheel step 3, measurement: no setting in the grid gives the power acceptance needs
Context:  step 2 passed the real factor in 6 of 20 seeds. Before the acceptance run, measure
how Explore's p2 judgement behaves, with the decision rule fixed in the script before any run.
Tried:    `scripts/flywheel_evaluator_power.py`: judging quarter {28, 32} x issuers {200, 400}
x b {2, 3, 0} (intercept re-solved for 5% annual downgrades), seeds 100-139 so the choice is
not fitted to the acceptance seeds 0-19. 480 judgements, each 22 trials in its own p2 ledger.
Rule: a setting qualifies at >= 38 / 40 factor passes, decoys <= 5% and the b = 0 world <= 5%;
take the smallest change (when to look < data < cause strength); if none qualifies, stop.
Result:   none qualifies. Factor passes out of 40: q28 n200: b2 6, b3 17; q28 n400: b2 23,
b3 29; q32 n200: b2 6, b3 20; q32 n400: b2 23, b3 31. Decoys 0.8-3.3% in every cell; in the
b = 0 worlds all specs 0.7-3.3%. Judging four quarters later adds almost nothing at b = 2;
doubling issuers is the biggest single gain; even b = 3 with 400 issuers reaches 31 / 40.
Learned:  the null side is sound everywhere, so the gap is power, and it is not cheap to buy
with the world alone. The in-sample clustered t of step 1 (18 / 20) overstated what p2's
out-of-sample Brier skill test, with BH over 22 specs, can detect. The next lever is the
judgement itself (what it tests, how many test dates it sees), not a larger world.
Next:     a new recorded measurement: find why p2 rejects the factor (BSS, CI and BH p-value per
seed) before any change; no acceptance run until a setting qualifies under a rule fixed first.
Evidence: scripts/flywheel_evaluator_power.py, data/flywheel/power/20261122T034852 (ledgers,
untracked), F68
Tags:     experiment, failure

## 20261121T2314 — Flywheel step 3, diagnosis: the factor fails on interval width, and the pre-fixed rule mislabelled it
Context:  F68 found no setting with acceptance power. Before any change, find which gate of
p2's judgement rejects the real factor, with the classification rule fixed in the script first.
Tried:    `scripts/flywheel_power_diagnosis.py`: the same worlds (seeds 100-139, quarter 28,
issuers {200, 400}, b {2, 3}) through the unchanged Explore path, keeping both Brier skill
intervals, the BH result and the checks for the level and change specs of the factor. Rule: per
failed seed take the factor spec with the smaller BH p and name its first failing gate (check,
score, interval, BH); the majority class at b = 2 names the next lever.
Result:   pass counts reproduce F68 (6, 17, 23, 29 / 40). The rule returns "score" (31 of 51
b = 2 failures), but in 60 of 85 failures both specs tie on BH p (59 at p = 1) and the tie falls to the
level spec, which carries no skill (median BSS -0.001). Read on the change spec instead (post
hoc, not the decision): at 200 issuers, b = 2, interval binds in 23 of 34 failures (point skill
> 0, 95% interval reaches 0), score in 9, BH in 2; median raw p of those 34 is 0.32. Ceiling check on seeds
100-119 (`--ceiling`): an in-sample fit on all labelled rows reaches median BSS 0.005;
walk-forward gets 0.0024.
Learned:  the cause is weak in Brier units (ceiling 0.005 at 5% annual downgrades), and the test
sees 12 test dates in blocks of 4 (the label horizon): about 3 independent blocks, so the
interval is wide. BH is rarely the binding gate. The rule itself had a defect: "smaller BH p"
has no tie-break, and ties are the common case for failures.
Next:     fix the rule's defect in a new pre-fixed rule (classify the spec the world's cause acts
on), then choose one lever aimed at interval width: more independent test blocks (a longer
world), or a statistic with more power for rare events (a p2 change, which needs an ADR).
Evidence: scripts/flywheel_power_diagnosis.py, data/flywheel/diagnosis/20261122T041213
(ledgers and rows.json, untracked), F69
Tags:     experiment, failure, surprise

## 20261121T2325 — Flywheel step 3, longer history: more test dates do not buy power, and not monotonically
Context:  F69 traced the factor's failures to a wide Brier skill interval with about 3
independent test blocks. One lever, fixed before the run: let Explore see more history.
Tried:    `scripts/flywheel_history_power.py`: 80-quarter worlds, 200 issuers, Explore judging
at quarter {28, 44, 60, 76} (12, 28, 44, 60 test dates), b {2, 0}, seeds 100-139 (80-quarter
worlds are new draws: seed 100 passes at quarter 28 with 40 quarters and fails here). Rule: the
smallest q with factor >= 38 / 40, decoys <= 5% and b = 0 specs <= 5%; if none, stop.
Result:   none qualifies. Factor passes at b = 2: q28 17, q44 11, q60 14, q76 26 / 40. Decoys
2.5%, 0.5%, 0.25%, 0%; b = 0 specs 2.5%, 0.2%, 0.1%, 0%. Five times the test dates lifts the
factor from 17 to 26, and q44 is worse than q28.
Learned:  the null side tightens steadily with history while the factor's pass rate does not
rise with it, so test-date count alone is not what limits power. A pattern that is not monotone
in the data the test sees means something in the world or the judgement changes over a long
history; that is unexplained and is the next thing to find, before any change to p2.
Next:     a recorded diagnosis of the factor's point skill and interval by judging quarter
(does skill shrink as history grows, and why), then decide between a world revision and a p2
statistic change (ADR). No acceptance run until a setting qualifies under a rule fixed first.
Evidence: scripts/flywheel_history_power.py, data/flywheel/history/20261122T042041 (ledgers
and result.json, untracked), F70
Tags:     experiment, failure, surprise

## 20261121T2334 — Flywheel step 3, skill by judging quarter: skill holds, the bootstrap interval barely narrows, and BH binds later
Context:  F70 found the factor's pass rate does not rise steadily with history (17, 11, 14,
26 / 40 at quarters 28 to 76). Rule fixed before the run: per quarter, medians over seeds of
the change spec's walk-forward skill, its bootstrap interval width and the in-sample ceiling;
"skill erodes" if skill or ceiling at q76 is below 0.75 x q28, else "width does not shrink" if
the q76 width is above 0.75 x q28 (sampling error alone predicts 0.45), else "noise".
Tried:    `scripts/flywheel_skill_by_quarter.py`: the F70 worlds at b = 2 (seeds 100-139),
re-judged through the unchanged Explore path, keeping the change spec's p2 metrics.
Result:   rule outcome "width does not shrink". Median skill rises with history (0.0038,
0.0054, 0.0061, 0.0066) and the ceiling holds (0.0064, 0.0056, 0.0065, 0.0070), but the median
95% width goes 0.0112, 0.0116, 0.0100, 0.0090 (0.80 x), while the spread of skill across seeds
shrinks 0.0081 to 0.0033 (0.41 x). Change-spec failures by first gate (post hoc): q28 score 10,
interval 15, BH 0; q44 3, 18, 9; q60 1, 12, 13; q76 0, 8, 6. Raw p at the 1/1001 floor: 11, 8,
6, 17 seeds.
Learned:  skill does not shrink, so the world is not what changes with history. Two things in
the judgement do. The bootstrap interval hardly narrows with 5 times the test dates, and at
quarter 28 it is narrow for 3 blocks (median width 0.011 against a cross-seed spread of 0.008;
part of that spread is real variation between worlds, ceiling sd 0.005, so this is suggestive,
not a calibration test). And BH over 22 specs needs a raw p near 0.05 / 22 = 0.002, two
bootstrap draws in 1001: at quarter 28 the few-block bootstrap puts passing seeds at the floor,
so BH never binds, while with more blocks the draws spread, p leaves the floor and BH fails 9
and 13 seeds at quarters 44 and 60. That reads as the cause of the dip at quarter 44
(interpretation, not tested). The rule names p2's interval as the next lever; the BH result
adds the p-value's resolution and its use of max over two references.
Next:     an ADR on p2's skill test for weak signals: interval method and calibration at few
blocks (a null-world coverage check first), and the p-value's resolution under BH. No change
to p2 before that ADR is accepted; no acceptance run until a setting qualifies.
Evidence: scripts/flywheel_skill_by_quarter.py, data/flywheel/skillq/20261122T043116 (ledgers,
rows.json, result.json, untracked), F71
Tags:     experiment, diagnosis, surprise

## 20261121T2349 — Flywheel step 3, world revision attempt: no cause strength up to b = 6 reaches 38 / 40
Context:  F68-F71 spent four measurements on the evaluator's power. Lesson recorded here: the
mock world exists to demonstrate the loop end to end, not to be a power study, and the referee
is not redesigned to make a planted answer pass. One world-level fix was tried instead, with a
rule fixed first: the smallest b in {4, 5, 6} with the factor >= 38 / 40 and decoys <= 5%.
Tried:    `scripts/flywheel_choose_b.py`: seeds 100-139, quarter 28, 200 issuers, intercept
re-solved for 5% annual downgrades at each b.
Result:   none qualifies. Factor passes 23, 26, 31 / 40 at b = 4, 5, 6; decoys 2.6%, 1.6%,
1.9%. Rule says stop.
Learned:  with 12 test dates and a whole-family test over 22 specs, 95% power is out of reach
for any plausible cause in a 40-quarter world. The 18 / 20 bar (a stated convention) asks the
demonstration for more than it needs; raising b again would be tuning by another name.
Next:     restate the acceptance bar for a demonstration (decision record), then one acceptance
run on seeds 0-19. The p2 few-block interval question (F71) is parked as an open item.
Evidence: scripts/flywheel_choose_b.py, data/flywheel/choose_b/20261122T044819 (untracked), F72
Tags:     experiment, failure, lesson

## 20261122T0010 — Flywheel step 3 passed: system v1.0.0 with a demonstration bar (ADR-0029)
Context:  F72 closed the power study: no setting reaches 18 / 20. ADR-0029 replaced the bar
for a demonstration: world b = 6 (a = -7.8834, 5% annual downgrades), factor >= 13 / 20, noise
specs <= 5%, every spec in a b = 0 world <= 5%, traces at t+4 and none at t+3. b and 13 were
chosen after the F72 stop rule fired, from seeds 100-139; seeds 0-19 were not looked at.
Tried:    `uv run python -m flywheel.run --seeds 20 --accept` (new `--accept` mode: the same
seeds on the world and on a b = 0 world, separate ledgers), run once.
Result:   passed. Factor 15 / 20; decoys 12 / 400 = 3.0%; b = 0 world 10 / 440 = 2.3%; traces
3,844 / 3,844 found at t+4, 0 early. Review before commit (quant-reviewer) found the b = 6
default silently changed five measurement scripts and one null-world test that relied on b = 2
as the default; each now pins the world it ran on, and `--accept` refuses n != 20.
Learned:  the mock world's job is to be a visible answer key for the loop, not a power study;
four measurements (F68-F71) went into a question the demonstration did not need. Changing a
default parameter is a change to every caller that relied on it.
Next:     step 4, deepen one stage at a time. Parked: p2's few-block bootstrap interval (F71).
Evidence: ADR-0029, flywheel/run.py, data/flywheel/acceptance/20261122T050513 (ledgers and
acceptance.json, untracked), snapshot 20261122T0009_v1.0.0, F73
Tags:     milestone, decision, lesson

## 20261122T0627 — Flywheel step 4: the claude -p Idea agent fails acceptance on the decoy rate
Context:  step 4 moves the Idea agent, and only it, to `claude -p` (ADR-0028, ADR-0030). The
agent sees the field names with one line each and the trial rule, no world data, and must name
at least 2 negative controls; one cached call serves every seed. The ADR-0029 bar is unchanged,
with the decoy rate now counted over the decoy specs the agent proposed.
Tried:    one call (7 s): 9 specs, net_leverage level and change as hypotheses, field_01 and
field_02 level and change as exploratory hypotheses, field_09 level and field_10 level and
change as controls. Then `uv run python -m flywheel.run --seeds 20 --accept --agent llm`, once.
Result:   failed. Factor 17 / 20 (needs 13); decoys 8 / 140 = 5.7% (needs <= 5%); b = 0
world 5 / 180 = 2.8%; traces 4,247 / 4,247 at t+4, none early. The accept mode kept only the
totals, so which decoy specs passed cannot be read back without rerunning trials; it now also
writes each seed's summary (`runs.json`). A reproduction into a new folder (same cached
proposal, same code path) gave an identical `acceptance.json` and the breakdown: 6 of the 8 decoy
passes are the agent's exploratory hypotheses (field_01 and field_02 change, 3 each) and 2 a
control (field_10 change). All 8 are change specs (8 / 80 change-decoy trials, 0 / 60 level); the
b = 0 world's 5 passes are spread over both transforms. Why decoy changes pass more in the b = 6
world is an open question, not chased here.
Learned:  the family size moves the per-spec bar. BH over 9 specs, one of them a real cause, is
looser for each decoy than BH over 22, so a pickier agent buys power for the cause and pays in
false passes; 8 of 140 is within one binomial sd of 5%, but the bar was fixed first and the run
is reported as failed. Nothing is retuned: the scripted agent stays the default and the system
stays v1.0.0 (ADR-0030).
Next:     M7 (p5) at minimum scope, which judges its 30 hypotheses as one family; the lesson
here is to state the family size before the run.
Evidence: flywheel/idea.py, ADR-0030, data/flywheel/acceptance_llm/20261122T112343 (ledgers
and acceptance.json, untracked), reproduction 20261122T113136_repro (with runs.json), data/llm_cache/flywheel_idea.jsonl, F74
Tags:     experiment, failure, lesson

## 20261122T0656 — p5 minimum run (M7): 30 LLM hypotheses, 30 parsed, 0 passed, as pre-registered
Context:  ADR-0031, committed before the run (d4a7256). A quant review before the run found
that p2's survivorship check would FAIL every trial on this panel (it measures data coverage, as
p1's review found) and that the last three feature months had no returns. The owner chose to
pre-register the FAIL instead of changing p2; the grid was cut to the months with returns. Two
further fresh reviews ran on the final diff.
Tried:    `uv run python -m p5_autonomous_research.run --n 30`, once: one generator call (15 s),
30 expressions, one family `p5_5f2ba578fb.discovery`, judged on 2011-08 to 2021-12 at 30 bp,
then one critic call.
Result:   E1, E2 and E3 all held.
- E1: 30 proposed, 0 not parsed, 0 crashed, 30 evaluated; the ledger agrees (30 registered, 30
  completed).
- E2: 30 REJECT, survivorship among the reasons in all 30 (for example 29.6% of exited
  issuer-months missing). DSR is at most 1e-9 and the family PBO is 0.53. 11 of 30 have a
  positive gross Sharpe, the best 0.46 for `-delta(leverage, 6)`, but only one has a positive net
  Sharpe: 0.07 for `ig_share*rel_spread`, interval -0.54 to 0.67. The median net Sharpe is -0.49.
- E3: a warm rerun into a scratch folder gave identical funnel and rows, with no new ledger
  entries. Nothing reached the holdout, so the holdout path stays tested on synthetic data only.
- The worst trial, `ig_share*(1-ig_share)` with sign "-", has net Sharpe -7.30 and gross -0.28.
  34% of its scores are exactly 0 and the tied group is larger than a quintile. Where the
  quintile cut falls inside the ties moves as the universe changes, so the book turns over
  16.7 times a year: about 10% a year in costs. This is the tie-ordering limit the review
  flagged (ADR-0031); it changes no verdict.
Learned:  the generator stayed inside the language (30 of 30 parsed), so the language is not
too narrow for what the model proposes. As in p1, costs and turnover decide before any factor
does: a monthly quintile sort on a noisy score trades its book every few months. A tie in the
score is a hidden choice, and ties should go to a neutral bucket.
Next:     backlog: survivorship rule relative to surviving issuers (its own ADR); ties to a
neutral quintile; p4 import of write-backs; BH and minimum detectable Sharpe lines. M8: site p5
page and release audit; publishing waits for a host choice (owner: not yet).
Evidence: d4a7256, ADR-0031, reports/p5/p5_5f2ba578fb/ (funnel.json, hypotheses.jsonl, p2
reports), ledger family p5_5f2ba578fb.discovery, data/llm_cache/p5_generator.jsonl, F75
Tags:     experiment, milestone, result, pre-registration

## 20261122T0720 — v1.0.0 released locally (M8); the release audit and two owner decisions
Context:  M7 done (F75); the site has every module page, p5 included. Release `20261122T0717_v1.0.0`
(8fdd0da) is tagged on main and not pushed; the site is built locally and not deployed, because
the owner has not chosen a host yet.
Tried:    the release checks (lint, 345 tests, guard test, reproduce commands for p1 to p5 and the
flywheel; `common.run`, which fetches from the network, was not rerun) and the release-auditor on
the full tree.
Result:   the audit was NO-GO on four items.
- Stale site data after the p1 regeneration: fixed with `make site`.
- An unstamped changelog heading: fixed.
- Team and user framing in tracked text: the owner decided to keep the wording as it is.
- An old commit, already pushed and since cleaned, still holds terms the pre-commit scan now
  blocks. History is not rewritten; the owner decided that the repository will be shared only as
  a history-free snapshot of a release tag, which also leaves the commit author metadata out.
- The p5 trials record a dirty tree: that is the one root `.gitignore` line that is never
  staged; the code is pinned at d4a7256.
- The p1 reports regenerated with project-wide N 26 → 61; all 24 verdicts and every per-trial
  number are unchanged.
Learned:  regenerating reports for a release mixes real changes (project-wide N) with provenance
churn (timestamps, commit stamps); only the real changes are worth committing.
Next:     publish only after the owner picks a host; backlog items in the changelog.
Evidence: 8fdd0da, tag 20261122T0717_v1.0.0, CHANGELOG.md
Tags:     release, decision

## 20261122T0757 — Capability history: what each release had, and a log of end-to-end runs
Context:  the site showed only the current state; the end-to-end runs done at each release were
printed and lost. ADR-0032: count each release tag's committed files with git (nothing rerun),
and log every end-to-end run from now on.
Tried:    `make capability` over the 7 release tags, then the first logged `make e2e OFFLINE=1`
at 535b542 (`common.run` skipped: it fetches from SEC and FRED).
Result:   from v0.1.0 to v1.0.0: modules with a reproduce command 0 → 7; ideas judged by the
referee 0 → 56, of which 2 passed; test functions 5 → 278; findings 0 → 75; decisions 0 → 31.
The run: p2, p1, p4, p3, p5, flywheel and the site export all exited 0; 352 tests passed; 5.6
minutes in total (flywheel 105 s, p2 56 s, p1 56 s). It rewrote 71 tracked files, and none
changed a verdict or a metric: the differences were `reported_at` (61), `registered_at`,
`git_commit` and `git_dirty` (5 each) and one `runtime_s`. Those files were restored.
Reviews before the commit caught five defects: the page crashed with no release tags; the
staleness test failed at every release commit and in shallow CI tag checkouts; short hashes grow
with the repository; `make e2e` exited 0 on failure; and the tests inside e2e always saw stale
site data because the reproduce commands rewrite report provenance.
Learned:  counts grow much faster than results (56 ideas judged, 2 passed); the page shows both
side by side. A rerun that changes only provenance is a clean reproduction, but it still shows
up as 71 changed files, so the log keeps the list rather than a yes/no.
Next:     the release skill runs `make e2e` and commits a snapshot after each tag.
Evidence: 535b542, ADR-0032, reports/capability/releases.json, reports/capability/runs.jsonl
Tags:     tooling, site, reproducibility

## 20261122T0846 — Flywheel: the null rate is not sound at the family level; F68 and F73 overstated
Context:  an independent read-only review of the flywheel at v1.0.0 (all of `flywheel/`, its
tests, Design 08, ADR-0029 and ADR-0030). ADR-0029 left "whether p2's few-block bootstrap
interval is calibrated" as an open item; F68 nevertheless called the null rate "sound" and F73
said the loop "rejects decoys and the null world".
Tried:    ran the unchanged `Explore` judgement (quarter 28, 22 specs per seed, p2
`evaluate_signal`) on 304 seeds never used before (200 to 503; acceptance used 0-19 and F68-F72
used 100-139), once in the b = 0 world and once in the b = 6 world. No LLM or network call, no
code change, nothing tuned. The check script is not committed; a committed calibration test
comes with the referee fix.
Result:   the per-spec rates match what acceptance saw, but the family is judged with
Benjamini-Hochberg at q = 0.10, so the unit that matters is the seed.
- b = 0 world: 102 of 304 seeds pass at least one spec, 34% (95% interval 28 to 39%), against
  at most 10%. Per spec: 137 of 6,688 = 2.0%.
- b = 0 raw p-values: 3.96% at or below 0.05 (fine), but 1.8% at or below 0.0045, the first BH
  threshold (nominal 0.45%), and 1.3% at the floor of 0.001 (nominal 0.1%). The body is
  calibrated and the tail is not; BH uses only the tail.
- b = 6 world: the factor is found in 212 of 304 seeds (70%; acceptance on seeds 0-19 saw 15 of
  20); 35% of seeds pass at least one decoy; decoys are 147 of 387 passes, 38%, against a
  false discovery rate of 10%.
- Mechanism, from the code: `brier_skill_bootstrap` resamples 3 or 4 blocks of 4 dates (12 or 16
  test dates) and `bootstrap_pvalue` is a percentile share that is not re-centred. With 3
  independent blocks an honest p-value cannot be far below 1/8; the bootstrap reports 0.001.
- The acceptance bar's null conditions count spec trials at 5%, which this rate passes; they
  did not test the family rate. At a 70% factor rate the chance of meeting 13 of 20 is about
  0.76, not the 0.93 the bar was set for.
- Also read from the code: nothing reads what Learn writes except the acceptance check
  (`precedents` is read only in `flywheel/run.py`), and `Explore` judges once and ignores the
  contexts it is given. "Learns each outcome when it is known" in F73 means "stores it".
Learned:  F68's "the null rate is sound" and F73's "rejects decoys and the null world" are
overstated: true per spec, false per family, and the family is what the referee controls. F74's
5.7% decoy rate is the same defect with a smaller family, not the agent. The acceptance run and
its numbers stand as measured; what changes is what they show. The flywheel is the only place
the referee meets a known null, and that is its use for now. p3's signal verdicts go through the
same test with about 22 blocks, which is much better placed, but their null calibration has
never been measured.
Next:     a referee decision record, with the rule fixed before any run: calibrate the signal
test at few blocks. It works if b = 0 seeds with any pass fall to 10% or less on seeds not yet
used (not 0-19, 100-139 or 200-503) while the factor is still found. Then measure p3's null
calibration with placebo labels. No further agent work on the flywheel until then.
Evidence: p2_research_validation/stats.py (`brier_skill_bootstrap`, `bootstrap_pvalue`),
flywheel/explore.py, flywheel/run.py, ADR-0029, F68, F73, F74
Tags:     failure, review, flywheel, referee

## 20261122T0912 — Decision: a new signal test for the referee, with its calibration fixed first (ADR-0033)
Context:  F77 showed the block bootstrap passes a no-cause world in 34% of families when it has
3 or 4 blocks. A separate uncommitted check of p3 suggested its logistic PASS does not hold when
issuers, not dates, are resampled. Both are defects of the referee's signal test.
Tried:    wrote ADR-0033 before running anything. Four options for time (minimum block count,
sign-flip test, t-test on block means, re-centred bootstrap) and three for issuers.
Result:   chosen: a t-test on per-block mean loss differences with B - 1 degrees of freedom, a
second t-test clustered by issuer, and the larger p-value decides (four p-values with the two
references). PASS needs p at or below 0.025 and a Benjamini-Hochberg rejection; the bootstrap
interval becomes description only. The sign-flip test is the single fallback. Acceptance is the
null error rate only: at most 10% of b = 0 seeds with any pass, decoys at most 10% of passes at
b = 6, on development seeds 200-503 and then once on seeds 1000-1303. Stage 2 repeats this on a
null with a persistent issuer effect. Finding the planted factor is reported, not required.
Nothing has been run yet.
Learned:  two things changed from the plan in the previous entry. "While the factor is still
found" is dropped as a condition: a referee accepted for finding a planted answer is fitted to
it. The strategy path (survivorship threshold, Deflated Sharpe variance) gets its own record.
The decisions index had stopped at 0028; rows for 0029 to 0033 are added.
Next:     implement the two tests in p2 with property tests, a committed bench script, stage 1
on the development seeds, then the confirmation run. p3 is re-judged once after stage 2.
Evidence: docs/decisions/0033-p2-signal-test-few-blocks-and-issuers.md, F77, ADR-0008, ADR-0029
Tags:     decision, referee, flywheel, p3

## 20261122T0944 — ADR-0033 on the development seeds: the t-test fails by 2 decoy passes; the sign-flip test replaces it
Context:  ADR-0033 fixed the order: the t-test on block means first, checked on development
seeds 200-503 with the time test alone; if it fails there, the sign-flip test replaces it.
Tried:    implemented both time tests, the issuer-clustered t-test, a `rejudge` ledger event, an
optional issuer effect in the mock world and the bench `scripts/flywheel_referee_null.py`.
Ran the bench on the development seeds (304 seeds, 22 specs each, quarter 28).
Result:   t-test, time test alone: b = 0 world 2 of 304 seeds pass a spec (0.7%, limit 10%):
met. b = 6 world: 19 passes, 2 of them decoys = 10.5% against a limit of 10%: not met. The
factor's change spec passed in 16 of 304 seeds (5.3%). With the issuer test also on: 0 of 304
at b = 0, 7 passes at b = 6 and no decoy, 0 of 304 with an issuer effect. By the fixed rule the
t-test fails stage 1, so the sign-flip test is now the time test. Sign-flip on the same seeds,
both stages: no spec passes in any world, and it cannot: with 3 or 4 blocks its smallest
p-value is 1/8 or 1/16, above 0.025. Power at quarter 28 is 0.
Learned:  the miss is two events, and a different seed set could have gone the other way. The
rule was written before the run so that this judgement would not be made afterwards; it is
followed. What the two tests agree on matters more: the 70% factor rate of the old bootstrap
was almost all miscalibration. An honest test finds the planted cause in about 5% of worlds at
3 or 4 blocks, and an exact one in none. A 40-quarter world cannot support a discovery here:
nothing passes below 6 blocks, and a spec passing alone in a family of 22 needs 8. One flywheel test that needed a passed spec now runs a
64-quarter world.
Next:     commit the code and the bench, then one confirmation run per stage on seeds
1000-1303; then re-judge p3 once.
Evidence: reports/p2_calibration/option3_t_test_development.json,
reports/p2_calibration/signflip_stage1_development.json,
reports/p2_calibration/signflip_stage2_development.json, ADR-0033, F77
Tags:     experiment, failure, referee, flywheel

## 20261122T1016 — ADR-0033 confirmed on unused seeds; p3 re-judged: GBM stays PASS, logit is REJECT
Context:  the sign-flip and issuer tests were committed in 2611aa9 with their bench. ADR-0033
asks for one confirmation run per stage on seeds 1000-1303, then one re-judgement of p3.
Tried:    `scripts/flywheel_referee_null.py --seeds 1000 1304`, stage 1 (time test alone) and
stage 2 (both tests, three worlds), once each. Then `p3_predictive_signals.run --step model`
once: the same predictions (p2 checks their hash), a `rejudge` event per trial.
Result:   stage 1 and stage 2: 0 of 304 seeds pass any spec in the b = 0 world, the b = 6 world
and the b = 0 world with an issuer effect; all conditions met. The time test never goes below
0.05 (3 or 4 blocks). The issuer test alone is at or below 0.05 in 0.24% of specs at b = 0 and
0.36% with the issuer effect, and in 3.4% at b = 6. Power for the planted factor: 0.
p3, 20 time blocks, 870 issuers. GBM: p = 0.0001 (time test against the naive history binds),
PASS; was 0.001. Logit: p = 0.042 (issuer test against the naive history; time test 0.026),
REJECT; was 0.025, PASS. Both as expected before the run. M1-M5 unchanged.
Learned:  the confirmation was close to a formality: with 3 or 4 blocks the outcome follows
from 1 / 2^B, and seven sweeps of 304 worlds cost about 45 minutes that unit property tests
did not need. The useful evidence is the unit tests and the p3 re-judgement. p3 now has one
PASS, and it holds across issuers as well as time. The flywheel cannot pass a spec in 40
quarters under this referee, so its step-3 bar no longer holds. Correction to ADR-0033, which
says a family of 22 needs 8 blocks before any member can pass: that is for a spec passing
alone; Benjamini-Hochberg is step-up, so several specs can pass together from 6 blocks.
Next:     release v1.1.0. A separate record for the strategy path (survivorship threshold,
Deflated Sharpe variance). The flywheel bar needs its own record before any flywheel work.
Evidence: 2611aa9, reports/p2_calibration/signflip_stage1_confirmation.json,
reports/p2_calibration/signflip_stage2_confirmation.json,
reports/p3/validation/p3_events_v1.gbm.json, reports/p3/validation/p3_events_v1.logit.json,
ADR-0033, F78
Tags:     experiment, referee, p3, flywheel, process

## 20261122T1039 — The flywheel stands alone: own judge, 80-quarter run, acceptance passed (ADR-0034)
Context:  the owner's direction after the referee fix: build only the flywheel, without what
came before it, because the older modules' weight slowed it down. Under the corrected signal
test a 40-quarter world could not pass any spec (F79), so the old bar was void anyway.
Tried:    ADR-0034, with the bar fixed before the run. `flywheel/judge.py` (ledger,
walk-forward splits, sign-flip and issuer tests, Benjamini-Hochberg, verdict), small copies of
the point-in-time helper and the LLM wrapper, no import from `common` or p2 (a test checks
the imports). The run's world is 80 quarters, first turn at quarter 68; seeds run in parallel.
Checked first on development seeds 200-219, then acceptance on seeds 0-19 once.
Result:   development seeds: factor 19 / 20, no decoy pass, no b = 0 seed with a pass.
Acceptance, seeds 0-19: factor 19 / 20 (needs 13), decoys 0 of 19 passes (needs at most 10%),
b = 0 world 0 of 20 seeds with a pass (needs at most 2), traces 5,071 / 5,071 at t + 4 and
none early. Passed. The acceptance run takes 34 s on 8 cores; `make flywheel-test` runs 85
tests in 20 s, against 65 s for the whole repository.
Learned:  the planted cause was never too weak; the world was too short for the claim. With
13 or 14 blocks an exact test finds it in 19 of 20 worlds and passes no decoy. Before the bar
was fixed, a command-line smoke test ran seeds 0 and 1; only their turn counts were read.
No design snapshot file was written for system v1.1.0; Design 08 is the current text.
Next:     flywheel work only. The older modules stay at v1.1.0.
Evidence: docs/decisions/0034-flywheel-stands-alone.md, flywheel/judge.py,
tests/flywheel/test_judge.py, F79
Tags:     decision, experiment, flywheel, process

## 20261122T1103 — The LLM Idea agent passes acceptance under the flywheel's own judge
Context:  step 4's first acceptance run failed under the old referee and bar: decoys were 8 of
140 spec trials, 5.7% against 5% (F74). The judge and the bar have both changed since
(ADR-0034), so that result no longer describes the current system.
Tried:    `uv run python -m flywheel.run --seeds 20 --accept --agent llm`, once, on seeds
0-19 with the ADR-0034 bar unchanged. Nothing was tuned. The agent is asked once for the run
(9 specs per family, the same for every seed) and the reply comes from the disk cache.
Result:   factor found in 20 / 20 seeds (needs 13); decoys 0% of passes (needs at most 10%);
no-cause world 0 of 20 seeds with a pass (needs at most 2); traces 5,192 / 5,192 at t + 4 and
none early. Passed, in 25 s on 8 cores.
Learned:  a family of 9 needs less evidence per spec than a family of 22, so the smaller
proposal passes the factor in every seed. This does not show discovery: the field name
`net_leverage` gives the cause away to any credit prior. The scripted agent stays the default
and the system version does not change, because no code changed.
Next:     design Know, Signal and Invest one by one before deepening any of them.
Evidence: flywheel/run.py, flywheel/idea.py, docs/decisions/0034-flywheel-stands-alone.md, F74
Tags:     experiment, flywheel

## 20261122T1118 — Invest and Learn: the book's active return after costs; acceptance passed (ADR-0035)
Context:  the owner accepted three small designs for Know, Signal and Invest, this one first.
Invest recorded a cost per trade and nothing measured what the trades earned.
Tried:    ADR-0035, fixed before any run. Learn settles the book held since the last turn on
the quarter's returns; the book is fully invested, so the active return is what the
underweighted names earned against the rest, and Invest charges 25 bp on both legs of a
trade. One acceptance condition added: active return after costs above zero in at least 13 of
20 seeds. Cash funding was rejected by arithmetic: it pays only above a 15.6% quarterly
downgrade probability. Run once on seeds 0-19; no development run.
Result:   17 / 20 seeds above zero; passed. The other conditions are unchanged from the last
run: factor 19 / 20, no decoy pass, no-cause world 0 / 20, traces 5,071 / 5,071. Median gross
active return 0.37% of NAV over the run, median net 0.09%. Costs take 72% of the gross over
the 20 seeds; in 10 seeds the turnover rail binds on every turn. Seed 1 found no factor and
did not trade; seeds 9 and 11 traded and lost after costs. Costs are charged on all 12 turns
and 11 quarters settle, so the last turn's trades count against the book; seed 11 is below
zero by less than that turn's cost. The count stays 17.
Learned:  the ranking is worth something and the one-rule Proposer gives most of it back in
trading: it restores and re-enters names as scores cross one threshold. That is a result
about the rule, recorded and not tuned.
Next:     Know's per-spec record and Signal's suspension rule, built together.
Evidence: docs/decisions/0035-flywheel-active-return.md, flywheel/learn.py, flywheel/invest.py,
flywheel/run.py, tests/flywheel/test_skeleton.py
Tags:     decision, experiment, flywheel

## 20261122T1140 — Know's record per spec and Signal's suspension rule: failed, withdrawn
Context:  the second and third of the three accepted designs, built together: close the loop
by having a stage read what Learn writes. Until now none does.
Tried:    Learn appended one record per resolved score to the store, its loss difference
against the event rate of the fit's rows (a new `Score.ref`); Know summed them per spec as of
t; Signal suspended a spec with at least 200 resolved scores and a mean not above zero. Bar
written into Design 08 before the run: the planted factor suspended in at most 2 of 20 seeds,
reported beside acceptance. Seeds 0-19, run once, nothing tuned.
Result:   failed. The factor was suspended at some turn in 10 of 20 seeds, in 8 of them at
turn 4, the first turn any record exists. Acceptance itself still passed (active return after
costs above zero in 15 seeds against 17 without the rule). The run's own counter said 2,
because it read the last turn only: suspended specs came back when scores made before the
suspension resolved, which the design said could not happen.
Learned:  200 scores from one decision date share one label window: one time block. The judge
refuses to conclude anything from fewer than 6, and a stop rule that acts on one is a coin
toss on that year's downgrades. A 12-turn run resolves scores from at most 8 decision dates,
2 blocks, so no rule of this kind can be both honest and active in this run length; that
could have been derived before building. The counter that looked only at the last turn would
have reported a pass: a rate must be counted over the whole period the rule acts in.
Next:     the code is withdrawn (kept as an untracked patch) and the system stays v1.2.0. The
loop stays open at Learn → Know → Signal. Closing it needs either a longer run, so a record
holds several blocks, or a world whose cause stops, so there is something to detect.
Evidence: docs/design/08_flywheel_prototype.md (step 4b), F82
Tags:     experiment, failure, flywheel

## 20261122T1158 — Invest trades only what can pay for its round trip: costs fall from 72% to 35% of the gross
Context:  step 4a measured the book: the ranking earns, and the one-threshold rule (0.10,
a convention) gave 72% of the gross back in trading costs.
Tried:    two thresholds derived from the costs, with no search. A round trip is two trades
of two legs, 4 x 25 bp = 1% of the position; a downgrade avoided saves 8%; so an underweight
pays only when the 4-quarter probability exceeds the 5% base rate by 12.5 points: enter above
0.175. Holding an underweight costs nothing and loses only on a name safer than average:
restore below 0.05. Between the two, no trade. Fixed before the run: acceptance still passes
and the median net active return is above 0.09%. Seeds 0-19, run once.
Result:   passed. Active return after costs above zero in 19 / 20 seeds (17 before); the
other seed found no factor and did not trade. Median gross 0.23% of NAV over the run (0.37%
before), median net 0.14% (0.09%). Costs take 35% of the gross. 644 decisions, 385 of them old enough to leave a trace against 5,071 before.
The turnover rail never binds on these seeds (it bound on every turn in 10 before), so only
its unit test exercises it now. Factor 19 / 20, no decoy pass, no-cause world 0 / 20, traces
385 / 385.
Learned:  the threshold of a trading rule is a statement about costs, and it can be computed
from them. The rule gives up gross (median 0.37% to 0.23%) and keeps more of it. Two seeds
are above zero by 1 to 2 bp, so 19 is not far from 17 in evidence; the median is the result.
Limits: 130 of the 387 underweights are still open at the last turn, so their way back is
not charged: charging it makes the cost share 41%, the median net 0.13% and the count 18 / 20
(one seed moves from +1.2 bp to -0.3 bp). Step 4a was counted the same way. The break-even
assumes the underweight is held for the score's 4 quarters; 257 of the 387 were restored
within the run, some sooner. The 5% base rate and the 8% loss are the mock world's own
parameters, handed to Invest as assumptions; on real data both are estimates. The problem was seen on these same
seeds, but the two numbers come from arithmetic and the run was made once.
Next:     the loop Learn → Know → Signal is still open (step 4b).
Evidence: flywheel/invest.py, tests/flywheel/test_skeleton.py,
docs/design/08_flywheel_prototype.md (step 4c), F84
Tags:     experiment, flywheel

## 20261122T1216 — Trading cost lowered from 25 bp to 10 bp per leg: an assumption, not a method
Context:  the owner asked for a lower trading cost; the 25 bp was a convention of the mock
world.
Tried:    COST = 10 bp. The entry follows from the formula of step 4c: 0.05 + 4 x 10 bp / 8%
= 0.10; the exit stays at the base rate. Fixed before the run: the five acceptance conditions
hold. Seeds 0-19, run once.
Result:   passed. Active return after costs above zero in 19 / 20 seeds; the other found no
factor and did not trade. Median gross 0.42% of NAV over the run, median net 0.33%; costs
take 25% of the gross. 6,243 decisions (644 at 25 bp); the turnover rail binds on 165 of 240
turns. 1,100 names are still underweight at the last turn: charging their way back gives
30%, a median net of 0.31% and still 19 / 20. Factor 19 / 20, no decoy pass, no-cause world
0 / 20, traces 3,352 / 3,352.
Learned:  the rule moved with the cost as the formula says: cheaper trading admits more
names. The net is higher than in step 4c because the assumption changed, which is not
evidence about the rule.
Next:     close the loop Learn → Know → Signal on a longer run and a world whose cause stops.
Evidence: flywheel/invest.py, docs/design/08_flywheel_prototype.md (step 4d), F85
Tags:     decision, experiment, flywheel

## 20261122T1229 — The loop closes: Signal suspends a spec on its live record (ADR-0036)
Context:  the owner required the loop Learn → Know → Signal to run. Step 4b failed because
one decision date is one block of evidence and a 12-turn run holds two.
Tried:    Learn stores each resolved score's loss difference; Know gathers them per spec into
blocks of 4 decision dates; Signal suspends a spec after 3 consecutive blocks at or below
zero, for good. Run lengthened from 80 to 112 quarters (44 turns, 10 live blocks). A third
world whose cause stops at quarter 68. Development seeds 100-119 first, rule off: a block was
at or below zero in 14 of 190 (7%) in the world and 166 of 190 (87%) where the cause stops; two in a row
in 2 of 19 seeds of the world, three in none; three in a row in 19 of 19 where it stops. So
3, and bars of at most 2 false stops and at least 13 real ones in 20, fixed in the code
before seeds 0-19 were run, once.
Result:   passed, all seven conditions. The factor was suspended in 1 of 20 seeds of the
world (seed 18, turn 35) and in 19 of 20 where the cause stops (the other seed found no
factor): 15 at turn 15, the earliest possible, the rest by turn 31. Factor 19 / 20, no decoy
pass, no-cause world 0 / 20, traces 49,726 / 49,726, active return after costs above zero in
19 / 20 (median net 1.36% of NAV over 44 turns; costs 24% of the gross). Where the cause
stops the median net is -0.19%.
Learned:  the unit decides everything: the same idea that failed on scores works on blocks.
A stop rule needs two worlds, one for each error. The rule is slow by construction, 15 turns
at best, and the book pays for those turns. Found on the way: the store's duplicate check
rebuilt its whole id set on every append, 35 of 53 seconds of a 44-turn seed; a set lookup
made a seed 4 times faster.
Limits: the 3 was chosen on 20 development seeds; one false stop in 20 fresh seeds is within
the bar but the rate is not known tightly. What suspension saved against never stopping was
not measured. Worlds of 112 quarters are different draws from worlds of 80.
Next:     nothing owed on the loop. Open: a cause that weakens without stopping.
Evidence: docs/decisions/0036-flywheel-live-record-suspension.md, flywheel/know.py,
flywheel/signals.py, flywheel/learn.py, flywheel/world.py, flywheel/run.py, F86
Tags:     decision, experiment, flywheel

## 20261122T1249 — Release 20261122T1249_v1.2.0: the flywheel stands alone and its loop closes

Context:  eight commits since 20261122T1028_v1.1.0: seven in the flywheel (ADR-0034 to 0036,
F80 to F86) and the site's capability snapshot of v1.1.0. The repository release is 1.2.0; the flywheel's own system version is 1.4.0.
Did:      version and changelog; lint, the guard-hook test and the full suite (388 passed);
release audit on the tracked tree. The acceptance run was not repeated: the code is the code
of the run recorded in the entry above.
Result:   audit found no confidentiality, secret, language or data finding. Its notes fixed
here: stale timings in flywheel/README.md (tests about 25 s, acceptance about 90 s).
Correction: the entry of 20261122T1140 cites F82 as evidence for the withdrawn suspension
rule; the finding is F83. The entry of 20261122T1103 cites F74; its finding is F81.
Learned:  two version tracks need saying which is which wherever a number appears alone.
Next:     open: a cause that weakens without stopping; what suspension saves.
Evidence: CHANGELOG.md, tag 20261122T1249_v1.2.0
Tags:     release, flywheel

## 20261122T1304 — Site: the flywheel prototype gets a page and a band on the home page

Context:  the home page drew the target flywheel and nothing said that a prototype of it runs
end to end; the acceptance results lived only in the journal and in untracked run output.
Did:      `scripts/flywheel_report.py` turns one acceptance run into the committed
`reports/flywheel/summary.json`: the verdict as written, one row per seed, the medians the
records quote. A new page, `/notebook/flywheel/`, asks the seven conditions as seven questions
with the bar, the result and one square per simulated market, then says what the run shows
and what it does not. The home page gets one band with four counts and a link.
Result:   the summary reproduces the recorded numbers of the run of commit 709e0ce (median
net 1.36%, costs 24% of the gross, median net -0.19% where the cause stops). The site
recomputes nothing. Milestone tag `flywheel-v1.4.0` placed on 709e0ce.
Learned:  a result a visitor cannot find does not count as shown; the limits (mock world,
strong planted cause, slow suspension) are on the same page as the result.
Next:     open as before: what suspension saves; a cause that weakens without stopping.
Evidence: reports/flywheel/summary.json, scripts/flywheel_report.py,
web/app/notebook/flywheel/page.tsx, tests/site/test_flywheel_report.py
Tags:     site, flywheel

## 20261122T1414 — Control run: suspending a dead signal halves the loss, and the saving is trading cost

Context:  step 4e showed that the live record stops a signal whose cause stopped (19 / 20) and
left open what that is worth: the book lost a median 0.19% of NAV in that world and nobody had
run it without the rule.
Did:      `flywheel.run` takes `--stopped` (only the world whose cause stops) and
`--no-suspend` (Signal never sees the live record); `run_seed(suspend=False)` is the control
arm. Fixed before the run: suspending saves money if the net active return is higher with it
in at least 13 of 20 seeds. Seeds 0-19, both arms, run once, no parameter changed.
Result:   higher with the rule in 18 / 20 seeds. Seed 1 found no factor and is equal in both
arms; seed 12 is lower by 0.01% of NAV (its unsuspended scores earned 0.26% gross by chance).
Median net -0.19% with the rule and -0.41% without; median paired difference 0.19%. Median
costs 0.17% against 0.34%; median gross -0.02% against -0.05%; median decisions 652 against
987. The arm with the rule reproduces the per-seed numbers of the accepted run exactly.
Learned:  a model refitted on a dead cause does not go quiet by itself: its scores still
cross the entry line and the book keeps paying for trades that earn nothing. What the rule
saves is that cost, not a loss on the positions. Of the median 0.19% that remains, about
0.15% is lost in the 15 turns before a third losing block can exist; the rest comes from the
four seeds that stop later and from the cost of restoring the book after the stop.
Limits:   one world, a cause that stops completely at the first turn; the same 20 seeds as
the acceptance run, used here to measure and not to choose anything. The arm with the rule
pays to restore its book; positions still open at the end of the other arm are not charged
their way back, so the comparison leans against the rule.
Next:     open: a cause that weakens without stopping.
Evidence: flywheel/run.py, tests/flywheel/test_skeleton.py,
docs/design/08_flywheel_prototype.md (step 4f), F87
Tags:     experiment, flywheel

## 20261122T1437 — Site: a walk-through of how each stage works, with one chart per stage

Context:  the prototype page lists the acceptance conditions; nothing showed a reader without
the background what each stage does or how the stages connect. The owner's direction: no more
deepening of the stages for now; explain what exists.
Did:      `scripts/flywheel_demo.py` writes `reports/flywheel/demo.json` for one market
(seed 0, the first) of the accepted run: the downgrade rate by fifth of the 4-quarter change
of net leverage and of one decoy; the 22 candidates with their p-values; the factor's scores
in bands against what followed; the cumulative active return with the cause holding and with
it stopped. A new page, `/flywheel/`, draws the loop as a ring and then one panel per stage:
its job, what it takes in and hands on, one chart and one sentence. Linked from the home band
and the top navigation.
Result:   in that market the fastest fifth by leverage change was downgraded 9.4% of the
time against 2.1% for the slowest, and a decoy between 3.9% and 4.4% in every fifth; 1 of 22
candidates passed, the planted one; issuers scored above 20% were downgraded 36.4% of the
time against 2.8% below 5%; the book ended 1.05% ahead of its benchmark after costs, and at
-0.20% where the cause stops, the signal retired at turn 16. The numbers agree with the
committed summary of the same run.
Caught:   the first version of the fifths put one issuer in ten in the lowest group and three
in the highest (a rank of 1.0 times 5); a test on a hand-made table failed and the split was
corrected before anything was published.
Limits:   one market of twenty, shown as an example and said to be one; the page says the
market is simulated and the cause strong on purpose.
Evidence: scripts/flywheel_demo.py, reports/flywheel/demo.json, web/app/flywheel/page.tsx,
web/components/FlywheelDemo.tsx, tests/site/test_flywheel_demo.py
Tags:     site, flywheel

## 20261122T1453 — Site: each stage of the walk-through shows the steps it runs inside

Context:  the walk-through gave each stage a job, an input, an output and one chart. The
owner asked for the next level down: each stage's own internal workflow.
Did:      under every stage panel of `/flywheel/`, a row of four or five numbered steps in
the order the code runs them, each with one sentence and, where it applies, a tag saying
when the step runs or which stage receives its result. The test track: draw, publish, set
the hazard, draw the events, hand over. Know: keep, cut at the decision day, issuer files,
signal records. Explore: propose, register, predict forward, judge, correct for the count.
Signal: check the record, refit, score, attach the evidence. Invest: highest score, propose,
position limit, turnover limit, record. Learn: settle, resolve, write back, queue. The
constants the steps quote (report lag, horizon, thresholds, turnover cap, cost, years to a
retirement) are exported from the flywheel's own modules into `reports/flywheel/demo.json`
(`params`), and a test fails if the committed file and the code disagree.
Result:   no flywheel code changed; the page states what each stage already does.
Limits:   the steps are a description written by hand, checked against the code by review,
not generated from it; only the numbers in them are tied to the code by a test.
Evidence: web/app/flywheel/page.tsx, web/components/FlywheelDemo.tsx (`StageFlow`),
scripts/flywheel_demo.py (`params`), tests/site/test_flywheel_demo.py
Tags:     site, flywheel

## 20261122T1556 — Flywheel: a new stage order, a PM in the loop, and each stage's parts named (ADR-0037)

Context:  system v1.4.0 passes its seven conditions, but read against the platform's design goals
three components are narrower than their names: the Knowledge Engine holds facts with no links,
skills or insights; the Signal Forge reads only financial fields and runs only for specs the
Studio passed; the Studio can ask one question (does this field predict downgrades). The PM is
absent, and Systematic Credit is one block with no risk model and no attribution.
Did:      a design round with the owner before any build, as the owner's rule for deepening a
component requires. Accepted: the order Knowledge Engine, Signal Forge, Autonomous Agent Studio,
Systematic Credit, Outcomes; the Forge independent and without verdicts; the Studio owning all
judging and working on hypotheses with a catalogue of agents and teams; a PM who provides notes
that the engine digests into skills, links and views; Systematic Credit as seven named parts
with a theme cap and attribution added. Five build steps to system v1.9.0, each with its bar
fixed before the run (Design 08, "Design for v1.5 to v1.9").
Result:   nothing built yet; no number changed.
Learned:  the site told a wider story than the code ran. The design starts by moving
responsibilities with no change of method (step 1 must reproduce v1.4.0 exactly), so a later
difference can be blamed on the idea added, not on the move.
Next:     step 0 (site), then step 1 (reorder).
Evidence: docs/decisions/0037-flywheel-pm-forge-studio-redesign.md,
docs/design/08_flywheel_prototype.md
Tags:     decision, flywheel

## 20261122T1605 — Flywheel v1.5.0: the stages reordered, every output identical (ADR-0037 step 1)

Context:  the accepted design puts the Signal Forge second and the Studio third. Step 1 moves
responsibilities only, so its bar was fixed in advance: the seven conditions give the same
numbers as v1.4.0.
Tried:    `flywheel/signals.py` is now the Forge: `recipes` (the 22 field-by-transform
definitions the scripted Idea agent used to hold), `history` (a recipe's walk-forward
forecasts known at t) and `score`; it imports nothing from the Studio and gives no verdict.
`flywheel/explore.py` is the Studio: it asks the Forge for each spec's rows and forecasts,
has the judge decide, and each turn withdraws a spec whose live record holds 3 consecutive
blocks at or below zero (the rule of ADR-0036, moved unchanged). The run asks the Forge to
score only what the Studio approved. Acceptance on seeds 0-19 was run once on the old code
and once on the new (about 90 s each).
Result:   `acceptance.json` and the per-seed summaries of all three worlds are
byte-identical; the 60 ledgers differ only in timestamps. 96 flywheel tests pass (2 new: the
Forge runs any recipe without the Studio; the Studio hands on only specs whose record holds).
Caught:   the Studio first read an empty live record as "no record given"; the control-arm
test, which passes a record object that is empty yet answers for every spec, failed until the
check asked for None. A fresh review of the diff then found that the new independence
test saw only one of five ways to write an import, and that nothing tied the id on a Forge
score to the id of the approved spec; the test now reads every form, and the Studio refuses
to approve a spec whose recipe id differs from its trial id. Acceptance was rerun after the
fixes: still identical.
Limits:   the Forge makes forecasts only when asked; nothing yet asks for a recipe the Studio
did not propose. Module and version-file names keep the old stage names.
Next:     the site in the new order (step 0), then the scripted PM and the knowledge layer
(step 2).
Evidence: F88, flywheel/signals.py, flywheel/explore.py, flywheel/run.py,
tests/flywheel/test_skeleton.py
Tags:     experiment, flywheel

## 20261122T1648 — Flywheel v1.6.0: a scripted PM, a knowledge layer, skills through the same referee (ADR-0038)

Context:  step 2 of ADR-0037. Bars fixed in advance: the PM's true skill approved in at least
13 of 20 seeds, the skill on the decoy theme in at most 2; no insight reads ahead.
Tried:    first a quarterly simulation on development seeds 100-119, before touching the
package. Five formulations failed (F89): with theme shocks spread over a year inside a 5%
total, the true skill was approved in 0 to 11 of 20 seeds, and in the first formulation the
decoy skill in up to 9, because its issuers are simply safer than average. Three things
changed (ADR-0038): the event cause sits on top of the leverage cause and falls in the fourth
quarter after a shock, on 10 issuers a theme; a skill is scored only where it fires, against
the same issuers when it did not; one true skill names both real themes. Then built:
`world.py` (themes, shocks, exposure and event records), `pm.py` (three skills, ten links,
three views), `know.py` (digest, layer, reach, insights with paths, a skill's history),
`explore.py` (the audit, in a family of its own), `learn.py` (insight and view outcomes),
`run.py` (conditions 8 and 9).
Result:   development seeds 100-119: nine conditions hold, true skill 18 / 20, decoy 0. Seeds
0-19 (3 minutes a run): nine conditions hold. True skill 18 / 20, decoy skill 0, no skill
approved in the no-cause world; 16,342 insights and no record read ahead; factor 18 / 20;
active return after costs above zero in 19 / 20, median 2.32% of NAV (F90). 123 flywheel
tests; seven deliberate breaks of the new code, each caught by a test after two tests were
added. Two fresh reviews of the diff followed. The first found the views graded nine quarters
late (stated at quarter 60, before the first turn; now at quarter 72), two tests that could
not fail and five behaviours untested. The second, a methodology review with its own null
simulation on 400 fresh worlds, found that the judge alone passed 2.4% to 3.3% of skills with
no effect, nearly all of them skills whose firing lowered the rate: the level was being held
by a check after the verdict. The direction now sits inside the forecast, a property test
holds the null rate, and seeds 0-19 were run a second time: the verdict is the same in every
count. 130 flywheel tests.
Caught:   on development seeds the scripted PM chose one issuer for two views and the store
refused the second note; one view per name now.
Limits:   the lag of the event cause is exactly four quarters, on purpose. A skill's evidence
rests on 20 issuers. Downgrades are 6.9% a year while Systematic Credit still assumes 5% for
an issuer no shock reaches, and the Forge's leverage scores are biased upward by downgrades
its fit cannot explain. The skill alone can now meet the active-return condition (seed 0
found no factor and earned 2.33%); the return is not split by source until step 5. The skills
are a family of three, where Benjamini-Hochberg cannot bind; as one family of 25 the true
skill would pass in 16 of 20. The acceptance seeds were run twice. Views are graded and
nothing reads the grade. The factor is not found in seed 0, which the site showed.
Next:     the site's numbers and walk-through from this run; then step 3 (spreads and text).
Evidence: F89, F90, ADR-0038, flywheel/know.py, flywheel/pm.py, flywheel/explore.py,
tests/flywheel/test_knowledge.py
Tags:     decision, experiment, flywheel

## 20261122T1830 — Flywheel v1.7.0: the score's edge over its reference, and an account per source (ADR-0039)

Context:  ADR-0038 left two limits: the Forge's leverage scores called "biased upward", and
an active-return condition a skill alone could meet. The owner chose to settle both before
step 3, which builds on the same probability. Bars fixed before any run: the factor's own
account above zero after costs in at least 13 of 20 seeds; accounts sum to the book.
Tried:    first the diagnosis, on development seeds 100-105, before changing anything. The
planted recipe's mean score is 0.042 without shocks and 0.057 with them, and its reference
(the downgrade rate of the rows its fit used) moves with it: a logistic fit reproduces the
rate of its rows. The scores were right for an issuer of unknown theme. What was stale was
Systematic Credit, which compared them with 0.10 and 0.05, constants built on a 5% world: the
constant entry let through 6.0% of scores without shocks and 10.0% with them, an edge of 0.05
over the reference 7.6% in both (F91). So the Forge was left alone. Built: `invest.py` trades
on `p - ref` (enter above 4 x cost / loss, restore below zero) and names each underweight's
sources; `learn.py` keeps one account per source from the identity active return = sum of
active weight x (name's return - book's return); `run.py` adds conditions 10 and 11.
Result:   development seeds 100-119: eleven conditions hold, factor's account 20 / 20. Seeds
0-19 (3 minutes a run; run twice, see Review): eleven hold. Factor's account above zero in
18 / 20, every seed that found it; largest gap between accounts and book 1.4e-17. Over the 20 seeds the leverage
signal earned 0.290 of NAV before costs and paid 0.066 (23%), the true skill 0.206 and 0.013
(6%), the narrowed skill 0.031 and 0.002. Median after costs 2.34% (2.32% before the change).
Surprise: ADR-0038 guessed the higher scores explained the number of trades. Wrong: the
median is 3,972 decisions a seed against 3,978 and total costs are unchanged, because the
turnover cap binds in 89% of turns and sets the trading, not the entry level (F92). Where the
leverage cause stops the median falls from 1,816 to 1,272.
Caught:   the first development run died writing its verdict: a numpy scalar in the accounts
(3 minutes lost). The accounts are plain floats now and a test serializes a run's summary and
the verdict.
Limits:   ownership by who opened the position is a convention, and the accounts say what a
source's positions earned, not what the book would lose without the source. A name outside
every theme is still scored about 1.5 points high, with its reference: the edge is unaffected
on average, the Brier score is not. The turnover cap binding in most turns was observed and
left alone.
Review:   a fresh review of the diff found no wrong number and one weak check: condition 11
compared each turn's parts with the book and never read the accounts, so an account that
overwrote its return passed (shown on a scratch copy), and two parts of the check had no test
that could fail. The gap now includes the accounts' returns and costs against the book's over
the run and fails on a value that is not a number; `Learn` updates the book inside the
ownership step, refuses an overweight and books the cost of a trade in an unowned name to an
account of its own; three tests build states in which the gap must be large. Seeds 0-19 were
then run a second time on the tightened check: the verdict and every per-seed summary of the
three worlds are identical, except the gap, 4.1e-16 where it was 1.4e-17 (it now adds up a run).
The review also asked for softer words: "earns on its own" is "its positions pay for
themselves", since the skill shares the book and the turnover cap in every such seed.
Next:     the site's numbers and an "who earned it" view from this run; then step 3 (spreads
and text), now system v1.8.0.
Evidence: F91, F92, ADR-0039, flywheel/invest.py, flywheel/learn.py, flywheel/run.py,
tests/flywheel/test_skeleton.py, tests/flywheel/test_acceptance.py
Tags:     decision, experiment, flywheel

## 20261122T1915 — Flywheel v1.8.0: the Forge reads a spread series and a quarterly text (ADR-0040)

Context:  step 3 of ADR-0037 (after 5a). The Forge made recipes on financial fields only.
The condition was fixed in ADR-0037: the spread recipe and the tone recipe each approved in
at least 13 of 20 seeds, decoys at most 10% of approvals. Added before any run: no text may
change its tone when its issuer names and dates are masked.
Tried:    two choices against the design's wording, both recorded in ADR-0040. (1) The
spread is not the true hazard plus noise: that would carry the event cause too, including the
theme only the PM knows. It is 100 bp x the quarter's leverage plus 36 bp of noise, public at
the quarter end, 45 days before the report. (2) The masked variant is not a second traded
recipe: a reader that counts words from a fixed list gives the same number with and without
names, so it would be one trial entered twice. It is an invariant checked on every text. The
noise was set once, from a count: a decision at t is labelled by four quarters whose drivers
share 3, 2, 1, 0 quarterly steps with the report's feature (1.5) and 4, 3, 2, 1 with a series
public at t (2.5, times its correlation): 0.7 for the spread, 0.6 for the tone. Built: world
(`spread`, `text`, own random stream), kernel (`momentum`, `volatility`), Forge (27 recipes,
`tone`, `length`, `mask`), run (condition 12). Decoys: the text's length, and the spread's
volatility (see Review).
Result:   nothing tuned. Development seeds 100-105, then 100-119: spread and tone 20 / 20,
no decoy. Seeds 0-19, run once (5 minutes; 3 before): twelve conditions hold. Spread change
19 / 20, tone 20 / 20, 448,000 texts unchanged by masking, 0 decoys in 77 approvals, factor
19 / 20, active return after costs above zero in 20 / 20 (F93).
Surprise: two more inputs bought approval and, where a signal on the cause was already
approved, no money. Before costs the 20 seeds earn 0.554 of NAV against 0.527 in v1.7.0,
costs 0.088 against 0.080, median after costs 2.35% against 2.34%. In the 18 seeds where the
leverage recipe is approved in both versions the return before costs is 0.502 in both; the
whole difference is seeds 0 and 1, which had no approved recipe before. All four approved
recipes (momentum passes too, 19 / 20) read one cause. Where the cause stops there are four
to withdraw instead of one: median 0.79% against 1.00%, a median of 2,744 decisions a seed
against 1,272 (F94).
Review:   a fresh review recomputed every number from the two saved runs and found none
wrong, and two claims too strong. (1) I had written that volatility is independent of the
cause by construction. It is independent of the 4-quarter change to the decision date only:
the label covers the next four quarters, which contain the window's last steps, and the
hazard is convex. On 4 million simulated rows its correlation with the label is 0.008
(spread change 0.19). It stays counted as a decoy, the strict side, and the record, the
answer key and a test now say what it is. (2) I had attributed the +5% to three more
signals; the split by seed above shows they added nothing where one was already approved.
Also fixed: a test of "the rest of the world is unchanged" that could not fail (now pinned
to values from the v1.7.0 generator), `mask` for issuer ids of more than three digits,
medians called medians, the development run kept under `data/flywheel/runs/`, and two
limits stated: more true recipes make Benjamini-Hochberg and the decoy-share condition
more lenient.
Limits:   no new input reads the event cause. Systematic Credit takes the largest edge of
four noisy ones and nothing combines them. The masked check cannot fail for a word list; no
language-model reader is built. In the world whose cause holds the tone recipe was withdrawn
in 1 seed of 20 and momentum in 1; only the leverage recipe's false stops are in a condition.
The `claude -p` Idea agent still chooses from financial fields only.
Next:     the site's pages for the three families; then step 4 (the Studio's hypotheses,
catalogue and teams), system v1.9.0.
Evidence: F93, F94, ADR-0040, flywheel/world.py, flywheel/kernel.py, flywheel/signals.py,
flywheel/run.py, tests/flywheel/test_forge_inputs.py, tests/flywheel/test_acceptance.py
Tags:     decision, experiment, flywheel

## 20261122T2010 — Correction to ADR-0040: 0.554 is 0.553

Context:  the site review recomputed the book's return before costs over seeds 0-19 of the
v1.8.0 run.
Result:   0.553464 of NAV. ADR-0040, the entry of 20261122T1915 and F94 say 0.554: I rounded
a figure already rounded to four places (0.5535). The site shows 0.553. Nothing else changes;
the comparison with v1.7.0 (0.527) and the split by seed (0.502 in both) stand.
Evidence: reports/flywheel/summary.json, docs/decisions/0040-flywheel-forge-reads-spreads-and-text.md
Tags:     fix, flywheel

## 20261122T2026 — Step 4: the Studio works in teams; the first run failed and the event cause was made stronger

Context:  step 4 of ADR-0037. The Studio was one Idea agent and a skill audit wired by hand.
Tried:    ADR-0041. A hypothesis (signal or event) is the unit of work; a team is an ordered
list of entries of a catalogue of seven scripted agents, refused unless the Evaluator comes
before the Reporter; each team's hypotheses are one family. Four teams a seed: Signal Search
(27 trials), Skill Audit (3), an Event Impact Study whose Event Reader proposes one hypothesis
per theme with published exposures (`event-energy` true, `event-trade` decoy; an approved one
trades as a skill does), and a team the scripted PM picked for a question on the theme whose
links only the PM holds (an answer, never traded). Condition 13 fixed before any run: teams
complete with every trial registered in every seed of the three worlds, `event-energy`
approved in at least 13 of 20, the decoy in at most 2, nothing in more than 2 no-cause seeds.
Result:   failed first. Development seeds 100-119 on the world of v1.8.0: teams complete in
60 of 60 runs, decoy 0, but `event-energy` approved in 11 of 20 (F96). Where it was turned
down it fired at 33% to 46% against 3% to 9%: the effect is there and the evidence is not.
One theme has 10 issuers and about 8 shocks in the tested span; at a hazard of 0.3 a shock
hits 2 or fewer of the 10 with probability 0.38 and then scores worse than the reference.
The design had named this risk and said a shortfall is stated before the run on seeds 0-19;
it was, and the owner chose one change: the hazard, 0.3 to 0.5 (probability 0.055), a rough
estimate from that count, made once. The same development seeds then give 17 of 20. Seeds 0-19, run once:
thirteen conditions hold; teams complete in 60 of 60, `event-energy` 16 of 20, decoy 0,
no-cause world 0, the question answered yes in 19 (F95). The leverage recipe was withdrawn
although its cause holds in 2 seeds, which is exactly the bar.
Review:   a fresh review found the old and new ledgers of Signal Search and Skill Audit
identical and every count reproducible, and five things to fix. A picked team could hold the
Idea agent, and a signal it approved would have traded although the record said an answer
never trades: a picked team with an agent that proposes is now refused. The teams check
compared the Evaluator's list with what the Evaluator had just written; it now counts the
report's lines, and a run of one seed tests it. The 0.38 is a per-shock estimate, not what
the judge sees: measured, 14.8% of yearly blocks with a firing counted against the
hypothesis at 0.3, 5.9% at 0.5 (9.6% on seeds 0-19); two of the nine failing development
seeds had too few such blocks to pass at all, and in some seeds the test that binds is the
issuer test on 10 clusters, not the sign-flip. Each question is a family of one, so
questions are not corrected against each other.
Learned:  an event hypothesis is tested by events, and the judge's yearly blocks need more of
them than one theme of 10 issuers gives in 112 quarters. Pooling two themes, as the PM's
skill does, was enough at 0.3 (18 of 20). The world is now a different world: downgrades are
about 8% a year and the book's 0.780 before costs cannot be set against v1.8.0's 0.553. On
development seeds, same code, the book earned 0.549 at 0.3 and 0.723 at 0.5.
Limits:   one value was tried after a failure: one tuning trial, on development seeds. No
agent is a language model. The picked team has the same members as Skill Audit. The rule
`event-energy` shares every position with the PM's skill, so its account (0.055 before costs
in 16 seeds) is not what it added. A test that counts events was not built.
Next:     the site's pages for teams and the catalogue; then step 5b, system v1.10.0.
Evidence: F95, F96, ADR-0041, flywheel/teams.py, flywheel/explore.py, flywheel/run.py,
tests/flywheel/test_studio_teams.py, tests/flywheel/test_acceptance.py
Tags:     decision, experiment, failure, flywheel

## 20261122T2150 — Step 5b: Systematic Credit in seven parts with a theme cap; the book earns about half

Context:  step 5b of ADR-0037, the last. Systematic Credit was one function with a per-name
limit and a turnover limit; a skill that fired on a whole theme put 5% of the book on one
event.
Tried:    ADR-0042. The seven parts are named functions of `invest.py`. The risk model scales
each theme's target weights by one factor so their sum is at most 2.5% of the book; the
themes are the knowledge layer's links at the turn, published or the PM's; issuers linked to
no theme have no group cap (the owner's choice). The cap is half a turn's turnover, set
before any run and not searched. Condition 14 fixed before the run: no theme above the cap at
any turn of any run of the three worlds, read from the book Outcomes builds from the
decisions' sizes, and the cap binds
in at least one seed.
Result:   development seeds 100-119: fourteen conditions hold; the book before costs 0.404 of
NAV against 0.723 on the same seeds at v1.9.0. Seeds 0-19, run once: fourteen hold; largest
theme weight 2.5%; the limit scaled a target in 89% of turns of the world, in all 20 seeds;
before costs 0.403 against 0.780, costs 0.088 in both, median after costs 1.67% against
3.43%, lowest seed 0.91%, above zero in 20 of 20; where the leverage cause stops the median
is 0.60% against 1.82%. The PM's skill earned 0.097 against 0.254, `event-energy` 0.020
against 0.055, spread change 0.101 against 0.157 (F97).
Learned:  the sources that fire on themes earned 0.357 of the 0.780 at v1.9.0 and account
for 0.222 of the 0.377 lost; the leverage, spread and tone sources lost the other 0.155, a
third or more each, and why that much was not measured (return by whether a position sits in
a theme was not split out). Trading did not fall (76,880 decisions against 74,380): the
turnover limit still binds. That the freed trading went to positions that earned less is
inferred from those totals, not measured.
Limits:   the cap is a convention, not a measured risk: a wrong underweight here loses only
its trading, so there is no loss to size it from, and the run shows what the cap costs but
not what it protects against. The world has no theme call that goes wrong in a way that
hurts the book. The cap holds after execution only because no link arrives after the first
turn. The no-cause world holds nothing, so the cap is never tested there. The site still
shows the v1.9.0 run.
Evidence: `docs/decisions/0042-flywheel-systematic-credit-seven-parts-theme-cap.md`,
`flywheel/invest.py`, `tests/flywheel/test_risk_model.py`; runs
`data/flywheel/runs/20261123T0215_v1100_dev100` and `20261123T0240_v1100` (untracked).

## 20261126T2138 — The loop split into a core and four rings; alone, the leverage signal passes less often

Context:  after the five build steps of ADR-0037 the loop carried signals on three inputs,
a PM's notes, four teams, event rules and a theme cap in one path, and fourteen conditions
were read from that one run. A review from first principles named what a systematic process
cannot do without (time, counting, economics, accounting, feedback) and found nothing could
be run or checked without everything else.
Tried:    ADR-0043. `run_seed` and `accept` take `rings`; the core (no ring) is the default
and `--rings all` is the loop of v1.10.0. Rings: `inputs` (spread and text recipes), `pm`,
`events`, `theme-cap`. A ring that is off leaves no trace: its notes are not stored, its
team is not called, its recipes are not registered. The core has eight of the fourteen
conditions, bars unchanged; a ring adds its own. No stage, contract or constant changed.
A review after the first runs found that one ring alone could pass unchecked (`events`
alone could approve the decoy rule everywhere): condition 13 is now split when its two
rings are not both on, which gives the core a ninth condition (every trial registered and
ended), condition 10 applies with any ring that adds a source, and `accept` refuses runs of
other rings than it is asked about.
Result:   all rings on, seeds 0-19: equal to the accepted v1.10.0 run in the verdict and in
every field of the 60 run summaries. Core, development seeds 100-119: all conditions hold
(factor 17 / 20). Core, seeds 0-19: nine of nine; factor 16 / 20 (20 with all rings), no
decoy among 16 approvals, no-cause world 0, outcomes 40,521 of 40,521 on time and none
early, above zero after costs in 16, withdrawn although the cause holds in 2 (the bar),
withdrawn where it stops in 16; book before costs 0.276 against 0.403, costs 24% of it,
median after costs 1.22% against 1.67%; median where the cause stops -0.15% (F98). Seeds
0-19 were run twice in each configuration, before and after the review's changes: every
field equal except the core's count of texts read again, now zero.
Learned:  the leverage signal has the same p-value in both runs and is approved in four
fewer seeds alone. Benjamini-Hochberg passes the k-th smallest p-value at k x 0.10 / m:
alone among 22 the signal needs 0.0045; fourth among 27, behind three recipes that read the
same cause, it needs 0.0148 (seeds 0, 1, 12; in seed 5 it is second and needs 0.0074). So a
ring changed a core result through a shared family, and "more signals" had raised the
approval rate of the first one. ADR-0040 had stated the mechanism and one such seed; it was
overlooked here, and the first draft of the record said the smaller family would have the
lower bar. The run measures it as four seeds of 20. The core's four seeds without an approval hold
nothing and end at exactly zero, and the same 16 withdraw the signal where its cause
stops: conditions 1, 5 and 7 are one fact in the core, counted three times.
Limits:   the core's economics are unchanged and weak: every issuer earns the same carry, so
an underweight gives up nothing (ADR-0042). The core passes with less room than the full
loop: 16 against a bar of 13, and false withdrawals at their bar. A ring that is off is not
checked, and no ring was run alone on 20 seeds. The ninth core condition was added after its
result was known (a ledger identity; it held in all 60 runs). The site still shows the all-rings run of v1.10.0.
Next:     the world's economics, with the rings off: carry that differs with the spread, so
that an underweight has a price. Design and plan first.
Evidence: `docs/decisions/0043-flywheel-core-and-rings.md`,
`docs/design/flywheel/reports/v1.11.0.md`, `flywheel/run.py`, `tests/flywheel/test_rings.py`;
runs `data/flywheel/runs/20261126_v1110_all`, `20261126_v1110_core_dev100` and
`20261126_v1110_core` and their repeats `..._all_b`, `..._core_b` (untracked).
Tags:     decision | experiment

## 20261127T1302 — The core's book in a PM's units: a small book whose trading limit cuts most turns

Context:  the core passes nine conditions, which say the process can be trusted and not
whether the book is worth running. The owner asked for the view of a PM of a systematic
credit book. Five questions were set out from the job (what to trade and at what cost, where
the risk is, which signals earn, whether the backtest can be believed, how judgement gets
in); the core answers the fourth well and the first two poorly, which is the weak economics
of ADR-0043 seen from the other side. The list is a synthesis, not from asking PMs.
Decision: ADR-0044. Before the world is changed, a scorecard: six numbers from the turn log
(active return, tracking error, information ratio, maximum drawdown, turnover, cost share),
for every run, measured and not judged. No bar, because none could be set before the numbers
were known. Each turn now logs its turnover. Written to the owner before the run: the
information ratio would be too high to believe and the drawdown near zero.
Result:   core, development seeds 100-119 first, then seeds 0-19; both repeated unchanged
after the review added `turnover_scaled`, with equal results. The verdict and the
60 run summaries equal v1.11.0 apart from the new keys. Seeds 0-19, cause holds: active
return 0.111% a year, tracking error 0.078%, information ratio 1.42 (0.78 to 1.82) in the 16
seeds with a book, largest drawdown 0.143%, turnover 19.7% a year, cost share 25%. Cause
stops: -0.014% a year, ratio -0.54, median drawdown 0.171% against 0.053%. Development
seeds: ratio 1.59, tracking error 0.076%.
Learned:  the prediction was right about size and wrong about the ratio: 1.42 is high, not
absurd. What was not predicted: the turnover limit (5% a turn) scales the trades in 608 of
704 turns of the seeds with a book. That trading, not risk, limits the book is a hypothesis;
no run was made with another limit and nothing was changed.
Review:   an independent review recomputed every figure and corrected four claims of the
first draft. The standard error of one seed's ratio is 0.34, not 0.43 (the formula was
applied to the annual ratio with years as the count). The ratio rests on the sqrt(4) rule,
which the data contradict: lag-1 autocorrelation 0.20, and 1.11 from yearly sums. "The
drawdown shows what the mean hides" compared an 11-year figure with a yearly one: the
stopped book's drawdown is mostly its total loss (-0.155%) restated. "Trading is the constraint"
was an inference from turns at the limit; the limit's check is now logged each turn. Both
runs were repeated after this, with equal results.
Next:     the world prices risk (carry that differs with the spread), reported in these six
numbers against this baseline. Design and plan first.
Evidence: `docs/decisions/0044-flywheel-pm-scorecard.md`,
`docs/design/flywheel/reports/v1.12.0.md`, `flywheel/learn.py`, `flywheel/run.py`,
`tests/flywheel/test_scorecard.py`; runs `data/flywheel/runs/20261127_v1120_core_dev100`
and `20261127_v1120_core`, and their repeats `..._dev100_b`, `..._core_b` (untracked).
Tags:     decision | experiment

## 20261127T1420 — The flywheel paused at v1.12.0; the next step's options written down, not chosen

Context:  the next step was to make the world price an underweight. A measurement of the world
on development seeds 100-109 (no loop run) showed that if carry followed the spread, a picked
name would give up about 0.25% of carry a quarter against 0.93% of expected loss avoided, and
that the spread level barely tracks the hazard (correlation 0.09), because the spread follows
the level of leverage and the hazard its change. Three options were drafted: carry from the
existing spread (A), a spread that prices a share of expected loss (B), spread changes in the
return (C).
Decision: none of them. The choice turns on questions of credit economics (how much of a spread
is expected loss, whether the hazard should follow leverage's level, what moves spreads together,
how a credit book's risk is measured) that the owner wants to study before deciding. Work is
paused; the options, the measurement and those questions are in
`docs/design/flywheel/plans/v1.13.0_options.md`. Milestone M9 closes the flywheel prototype at
system v1.12.0, tagged `flywheel-v1.12.0`. Two corrections recorded there: the step is v1.13.0
under the version rules, not v2.0.0 as first said; and the recommendation (A) was neither
accepted nor rejected.
Evidence: `docs/design/flywheel/plans/v1.13.0_options.md`, `README.md` (M9),
`docs/design/flywheel/README.md`.
Tags:     decision | cut


## 20261207T2115 — A Context Layer prototype: pasted text becomes a dated graph, on its own

Context:  the owner asked for a small context layer for the Knowledge Engine: paste news or notes
about issuers and bonds, see them become a graph at once, search it, keep several graphs, with a
page on the institute site that works once deployed on Vercel. Graphiti, a pip-installed graph
database, no Docker, Claude, no PDF for now, nothing shared with the flywheel.
Decision: ADR-0045. Graphiti on FalkorDB: the embedded Lite file locally, FalkorDB Cloud when
deployed, because a serverless function keeps nothing between requests. Embeddings through
OpenRouter (Anthropic has none). A separate package `context_layer/` and its own Vercel project;
the page on the institute site behind a passcode, with daily limits. Docling dropped: pasted text
needs no parsing and Docling would not fit in a function.
Result:   20 tests on a real FalkorDB Lite file with a fake in place of the models, and a browser
check of the page against the local API on an invented demonstration graph. A first review found
four things, fixed: a background index build on every read, a dated search crowded out by later
facts, no limit on searches, totals that ignored the date. A second review found two more, fixed:
the deployed dependencies lacked the FalkorDB client, and a dated view still leaked later texts
through a fact's sources, its end date and entity summaries. Not yet run with the real models (the
keys are not in this repository's environment) and not yet deployed.
Learned:  FalkorDB has no `EXISTS` subquery, so the date filter collects the episodes published by
then first; Graphiti's FalkorDB driver builds indices in the background whenever a driver is made.
Next:     a live ingest to measure calls, time and quality; then deployment.
Evidence: `docs/decisions/0045-context-layer-prototype.md`, `docs/design/09_context_layer.md`,
`context_layer/`.
Tags:     decision | experiment


## 20261207T2129 — Context Layer: two small leaks closed after the third review

Context:  the third review of the Context Layer (ADR-0045) passed with one issue below the bar
and one note: a dated request for an entity's neighbours named an entity first mentioned after
the date (with no facts), and `Graphiti.search` writes its result count into a recipe shared by
the process, so a dated search (100) and an undated one (20) at the same time could swap counts.
Fix:      neighbours as of a date return the entity only through a fact known by then; search
goes through `search_` with a private copy of the recipe. Two tests; 22 in all.
Evidence: `context_layer/context_layer/store.py`, `context_layer/tests/test_store.py`,
`docs/design/09_context_layer.md` (section 9).
Tags:     fix


## 20261207T2340 — Context Layer v0.2.0: when a fact ended and why, a timeline, search near an entity

Context:  the owner asked for a more professional context layer, looking back at what Graphiti
offers. The proposal had three tiers; the first was built: a workbench page over time. Earlier
in the same work, entity types, a sample loader and a simulated bond market (no model calls)
were added so the page could be shown at scale.
Decision: Graphiti does not record which text ended a fact, so the store infers it from system
times: the last text ingested before the fact's `expired_at`. As of a date an end shows only if
that text was published by then. Search near an entity orders the matches by closeness (on the
entity, on a neighbour, the rest); Graphiti's node-distance reranker was rejected because it
scores only a fact's source end, and many credit facts point at the issuer, and its
breadth-first search because it returns near facts that do not answer. The page holds the full
graph and filters by date in the browser, so playing a year moves nothing.
Result:   on the simulated market (481 texts, 622 entities, 1,858 facts, 181 ended) the page's
totals equal the store's at every date; "R1 rates C1 BBB-" is shown ended by "R1 downgrades C1"
on 31 Aug. Three live ingests through the page took 8 to 9 seconds each. A fresh review found a
look-ahead: a dated search near an entity took its neighbours from all time, so a link stated
later reordered it; fixed with a test that fails without the fix. 33 tests.
Learned:  every input to an ordering must obey the date, not only the results it orders.
Graphiti can mark an ending event ('resigned') as ended by its own text; recorded, not handled.
Next:     deploy (owner: domain, hosted store, two Vercel projects).
Evidence: `docs/design/09_context_layer.md`, `docs/design/context_layer/v0.2.0.md`,
`context_layer/context_layer/store.py`, `context_layer/tests/test_store.py`.
Tags:     decision | experiment | fix


## 20261207T2345 — The Context Layer page moves to the Crediverse site and opens for reading

Context:  ADR-0045 put the page on another site behind a passcode for every route. The owner
decided that the platform's pages belong on the Crediverse site at its own domain, and chose,
among three options, that anyone may read and search while adding needs the passcode.
Decision: ADR-0046. The page moves to `web/app/context/`, in the menu, built into the static
export and calling the service. Design 07's rule that the site computes nothing stands for report
pages; this page is the one exception and its footer says so. The other site's page is left
unmerged and unpublished.
Result:   in a browser against the local service: no passcode to read; a wrong passcode refused,
the right one accepted, then the form; both themes. The site's static build includes the page.
A review of the page found that a fact ended by a newly added text stayed drawn as live (the
redraw added new facts but never refreshed old ones); fixed and checked in the browser. Before
that, a new entity with one or two facts was not drawn after an add because only the 300
best-connected are; the added text's own entities and facts are now merged.
Evidence: `docs/decisions/0046-context-layer-on-the-crediverse-site.md`,
`docs/design/07_site_and_reports.md`, `web/app/context/`, `web/components/context/`.
Tags:     decision | fix



## 20261208T0110 — The hosted store refuses one big write; the simulated market is written in parts

Context:  deploying the Context Layer, the simulated bond market was written into the hosted
store (free tier) instead of the local one.
Result:   the write failed: "Query's mem consumption exceeded capacity". `simulate.py` wrote each
kind of row (texts, entities, mentions, facts) in one query, and 1,858 facts with their 1,024-wide
vectors exceeded the tier's per-query memory.
Fix:      write each kind in parts of 200 rows (`WRITE_ROWS`, about 1 MB of vectors), in the same
order as before, since facts join on the entities written before them. The hosted store then held
481 texts, 622 entities, 1,858 facts, 181 ended, the same counts as the local run. Three smaller
graphs were copied from the local store as they were, with no model calls.
Learned:  a hosted tier's limits are per query as well as per store; a bulk writer must bound its
query size, not only its total.
Evidence: `context_layer/context_layer/simulate.py`.
Tags:     failure | fix


## 20261208T0117 — The product becomes CrediTorque at creditorque.com; the menu is grouped

Context:  the owner chose a new name, CrediTorque, and bought creditorque.com. The header had
three flat links for about twenty pages.
Decision: ADR-0047. A new mark (an open ring that reads as a C and as a clockwise arrow around a
hub; the same drawing is the site icon) and a wordmark. The menu has four items, Platform,
Flywheel, Context Layer (marked Live) and Lab Notebook; each item with pages opens a panel naming
them with a one-line note; on a phone one sheet lists every page.
Result:   after the domain was added the Context Layer page showed no graphs: the service allowed
only the old origin (CORS). Adding both creditorque.com origins to `CONTEXT_ALLOWED_ORIGIN` and
redeploying the service fixed it. The menu was checked in a browser on hover, click, Escape and a
click outside, and at 390 px in both themes with no horizontal scroll; the static build passes.
Evidence: `docs/decisions/0047-product-name-creditorque.md`, `web/components/Nav.tsx`,
`web/components/Mark.tsx`, `docs/design/07_site_and_reports.md`.
Tags:     decision | fix


## 20261208T0130 — The Context Layer graph can be turned in 3D

Context:  the owner asked for a 3D graph. Sigma.js, the page's renderer, is 2D only.
Decision: ADR-0048. A second view, not a replacement: a `3D` button loads 3d-force-graph (three.js)
on request and draws the same state with its own 3D force layout; 2D stays the default because
depth hides marks and leaves no room for fact labels.
Result:   in Chrome on the simulated market: rotation, hover names, a selection flown to, the
timeline playing with the newest facts lit, both themes, the selection kept across a switch.
Two faults found while checking: dimmed entities drawn as solid grey spheres hid the selection
(now see-through), and the first fit after the layout settled pulled the camera away from a
selection (now skipped when something is selected). A review then found that hiding an entity type left
its facts drawn to empty space; a fact now needs both entities shown, as in 2D. three.js is 416 KB compressed, in its own
chunk; without WebGL the view says so.
Evidence: `docs/decisions/0048-context-layer-3d-view.md`, `web/components/context/GraphCanvas3D.tsx`,
`docs/design/09_context_layer.md`.
Tags:     decision | experiment | fix


## 20261208T0150 — The site is rewritten for PMs and AI team leads

Context:  the owner found the menu repetitive and the flywheel material too long for its readers,
PMs and AI team leads. The five-stage story was told on four pages; the home page ran to
about 1,700 words.
Decision: ADR-0049, the owner's choice of three options. Three menu items (Capabilities, Context
Layer, Evidence); a home page of about 350 words; capability pages of about 250 words with the
rest collapsed; Evidence holds prototype results, module results and what worked; an appendix
holds the long pages and the record. Every page keeps its address.
Result:   visible words: home 1,701 to 351, capability pages 559-1,682 to 203-245, prototype
results 1,092 to about 460 of prose. No number changed. No page scrolls sideways at 390 px in
either theme. On a phone the home loop was first shown twice (the ring folds into a list above
the list of steps); the ring is now hidden there.
Evidence: `docs/decisions/0049-site-for-pm-readers.md`, `docs/design/07_site_and_reports.md`,
`web/app/page.tsx`, `web/app/capabilities/[id]/page.tsx`, `web/app/appendix/page.tsx`,
`web/components/Nav.tsx`.
Tags:     decision


## 20261208T0151 — Context Layer v0.3.0: shapes for entity types, a back trail, the 3D view redrawn

Context:  the owner judged the first 3D view not good enough to show, and asked for a better
legend, a way back when moving between entities, and shapes for entity types.
Decision: ADR-0050. Each type has a shape as well as a colour (circle, square, diamond,
triangle, hexagon, pentagon), the same in 2D, 3D and the legend. The inspector keeps a trail
("← Back to R1"). The legend explains each kind and gains "only" and "show all". The 3D view is
redrawn with lit solids, names at one screen size for the hubs and around a selection, fog for
depth, an outlined selection and a slow turn until touched.
Result:   in Chrome: shapes in both views; R1 in 3D with its named neighbours; Back through a
fact and C62 to R1; both themes. Names were first invisible (fog blended them into the
background, and they were about 7 px at the camera's distance) and a selected entity outside a
hovered neighbourhood showed as a solid disc; both fixed. Review found three more (arrow colours
reset by the library on each date step, "only" missing kinds not yet known, Back reopening a
closed selection); fixed.
Learned:  in 3D, labels need a fixed screen size and no fog, or depth that helps the marks
erases the names.
Evidence: `docs/decisions/0050-context-layer-entity-shapes.md`,
`docs/design/context_layer/v0.3.0.md`, `web/components/context/GraphCanvas3D.tsx`,
`web/components/context/shapes.ts`.
Tags:     decision | fix


## 20261208T0157 — Short pages keep their failures: claims tied to the acceptance data

Context:  a review of the PM rewrite (ADR-0049) noted that the short pages' "passes its tests"
and "finds the real cause" were fixed text, and two limits had moved to the appendix.
Fix:      the claims now show only while every acceptance condition holds; otherwise the page
says how many failed. The two limits (the theme limit about halves the return and is not shown to
prevent a loss; the withdrawal check can withdraw a working signal) are back on the prototype
results page. A module page now marks Module results in the menu. The Context Layer timeline's
last month label no longer pushes a phone page 2 px wide.
Evidence: `web/app/page.tsx`, `web/app/flywheel/page.tsx`, `web/components/Nav.tsx`.
Tags:     fix


## 20261208T1211 — Capability pages in three tabs; three readers on the home page; a lessons page by role

Context:  a capability page kept everything past its first screen in one fold; the owner asked
for value stated for quant researchers and leadership too, for the AI team shown as the
operator of the loop, and for one page of what the build taught, split by role.
Decision: ADR-0051. Methodology, Experiments and Evaluation tabs on each capability page, the open
tab in the URL hash. The home page gives one line each to PMs, quant researchers and leadership;
the AI team runs the loop and PMs tell, ask, receive and sign off. A page at `/lessons/`,
first under Evidence: five lessons for everyone, then leadership, engineering and AI team
tabs, five takeaways each, every takeaway with its findings folded beneath.
Result:   in Chrome, tabs and hashes work; the lessons page reads 111 findings (47 worked, 24
mixed, 17 failed, 23 caught). Its build failed at first on a stale `site.json`, as designed; a
draft claim that failures outnumbered successes was false and was rewritten.
Learned:  a summary page needs the same check as a result: each claim against the counts it
summarises.
Evidence: `docs/decisions/0051-capability-pages-in-three-tabs.md`, `web/components/CapTabs.tsx`,
`web/app/lessons/page.tsx`, `web/app/page.tsx`.
Tags:     decision


## 20261208T1212 — One name, the Context Engine; the 3D view stops turning

Context:  capability 1 had four names (Knowledge Engine, Context Layer, knowledge layer, context
graph); the live page used unexplained terms; the 3D view turned by itself, so facts were hard to
click.
Decision: ADR-0052. Context Engine for the capability and the live graph, fact graph and decision
memory for its stores; code names, paths and committed records unchanged. Tooltips, kind tags, a
key that names are codes, Live and Ended tags. The 3D view no longer turns; the fact under the
pointer lights and a click opens it in the inspector.
Evidence: `docs/decisions/0052-one-name-context-engine.md`,
`web/components/context/GraphCanvas3D.tsx`, `web/components/context/controls.tsx`.
Tags:     decision | fix


## 20261209T0607 — Slides at /deck/, with a PDF

Context:  the owner asked for slides condensing CrediTorque for leadership, PMs and quant
researchers, with technical detail in a second part, as a web page with a downloadable PDF.
Decision: ADR-0053. Ten slides and a nine-slide appendix as a page of the site; counts read from
`site.json`, other numbers cite findings, unknown ids fail the build. `make deck` prints the PDF
with headless Chrome. The lesson text moves to `web/lib/lessons.ts`, shared with `/lessons/`.
An important notice (prototype, simulated market, public data only, not investment advice)
sits above the deck, on the cover, in every slide's footer, on a last slide and in the site footer.
The limits slide became "Scope of the evidence": each limit is kept, paired with the step that
addresses it; the agent lesson now leads with what agents did (the planted cause in every market,
no false pass) and names discovery on unseen years as the next test.
Slides is a top-level menu item, a plain link between Context Engine and Evidence.
A self-critique of the deck found topic titles ("Discipline", "What we learned") that a reader
skimming the titles learns nothing from, a story with no summary up front, and claims made in
words that a chart would show at a glance. Every title now states its conclusion; a summary slide
gives four numbers and the next step; five charts were added (trials as squares, gross against
net Sharpe, twenty markets as dots against the pre-set bar, the p-value floor by time periods,
before and after break-even entry); costs and the time-period lesson moved into the main part.
The deck is now 13 slides, a divider, a nine-slide appendix and the notice: 24 pages.
A second pass made the titles say what AI does in the team's day: language models file what the
team knows, agents propose ideas, code referees them. The first wording said AI agents ran the
simulated loop; its agents are scripted stand-ins (only the idea agent of F81 calls a model), so
those titles now name the loop agents plug into.
The problem slide read as a criticism of how credit teams work; it became "The opportunity": the
team's judgement is the edge, and AI keeps its facts, tests more of its ideas and records each result.
A title slide and a disclaimer slide now open the deck; the disclaimer (one source,
`web/lib/disclaimer.ts`) adds that this is a personal learning project, not affiliated with or
endorsed by any firm, and provided as is. The last-slide notice was folded into it: 25 pages.
The code link waits on a public repository address (`REPO` in the same file).
The loop slide now shows the home page's flywheel ring (the same `Flywheel` component, sized in
em for the slide) beside one line per step that names the AI in it; the deck says "LLM" rather
than "language model", the word readers know.
Site wording made generic: "the AI team" for the team that runs the loop, and the step after the
prototype described as the next test on real data rather than a pilot.
Result:   in Chrome, present mode steps through all 21 slides; a measured check found four slides
overflowing at the first text size, fixed; the PDF has 21 pages at 16:9. After the rewrite the
same measure found seven slides overflowing; shorter labels and bullets fixed them, and the PDF
has 24 pages.
Evidence: `docs/decisions/0053-slides-on-the-site.md`, `web/app/deck/page.tsx`,
`web/components/DeckCharts.tsx`, `scripts/deck_pdf.sh`.
Tags:     decision

## 20261209T0836 — The live Context Engine on a slide

Context:  the owner asked for the Context Engine, which is live, to have a place in the slides
with pictures of its graph, not only the appendix slide on how it is built.
Decision: a main slide after Capabilities: two images captured from the live page (the whole
year's graph; one issuer, C67, with its ratings, customers and bonds lit and its timeline open)
beside four things a reader can do: read a text, ask in plain words, follow an issuer, rewind
to a day. `scripts/context_shots.py` (`make deck-shots`) captures them with headless Chrome at
twice the pixel density; the images are committed under `web/public/deck/`, like the PDF, and
are redone when the live graph changes.
Result:   the gstack headless browser timed out on the moving graph and once saved a blank image;
a fixed-region capture after a wait worked. The first layout (two images above four cards) pushed
the footer off the slide; one row with image columns in proportion to their shapes fits. The deck
has 26 pages. The force layout differs on each load, so a new capture places nodes differently.
Evidence: F118, `scripts/context_shots.py`, `web/app/deck/page.tsx`, `web/app/deck/deck.css`.
Tags:     site

## 20261209T0850 — A risk slide

Context:  the owner asked the slides to show how the framework handles risk, with the word.
Decision: a main slide after Costs first, in three stages, each with one measured number read
from the acceptance run: before a trade (model risk: bars set before the run, every try counted,
decoys and a no-cause market; 0 / 20 false finds), in the book (portfolio risk: underweights only,
at most one name's weight, 5% of the book traded a turn, entry above break-even, a 2.5% cap per
theme because issuers tied to one theme fail together; largest theme weight 2.5%, and the cap
halves the return and stays, F97), after a trade (live risk: each signal's own account, withdrawn
after three periods at or below zero; 20 / 20 dead signals withdrawn, a working one by mistake in
2 / 20, F86; the first stop rule that cut the true signal in 10 of 20 markets, F83, is named).
The title says the PM signs off the limits and no agent can change them: the agents' output is a
hypothesis for the referee, and the limits are constants of Invest. The loop's Invest step now
says "risk limits".
Result:   the first draft overflowed the slide by 190 px; two bullets per stage and a shorter
title fit it. The deck has 27 pages.
Evidence: `web/app/deck/page.tsx`, `flywheel/invest.py`, F83, F86, F97.
Tags:     site

## 20261210T2038 — Page views counted with Vercel Web Analytics

Context:  the owner wants to see whether the links shared to the site are opened.
Decision: `@vercel/analytics` 2.0.1 (pinned) and its `<Analytics />` component in the root
layout, as the host's setup page describes; it counts page views without cookies, and the site
footer now says so. The slides' PDF is unchanged (it prints slides only).
Result:   the type check and the static build pass; counts appear in the Vercel dashboard after
the next deploy.
Evidence: `web/app/layout.tsx`, `web/package.json`, design 07 §5.
Tags:     site

## 20261213T1410 — A preview card for shared links; the live Context Engine found down

Context:  the site travels as a link in chat and email, where it showed as a bare address. Before
sharing it again, every live address it leads to was checked.
Decision: Open Graph and Twitter card tags in the root layout with `web/public/og.png`
(1200 x 630: brand, tagline, three lines on what the site holds, the Context Engine graph from
the slides), rendered by `scripts/share_card.py` (`make share-card`) and committed. `robots.txt`
now allows the link-preview bots by name, since some obey it; every other crawler stays
disallowed and every page stays `noindex`. The robots test now parses the groups: `*` disallows
everything and only preview bots are allowed.
Result:   the built pages carry the tags with the absolute image address. The check found the
site, the slides and the analytics script answering, and every route of the Context Engine
service (`crediverse-api`) returning 500: at import its database driver cannot resolve the
database host (`getaddrinfo` fails), so the service never starts and the Context page shows no
graph. The cause: the store's free tier stops an instance after one day without use (and
deletes it, with no backup, after seven); nothing had read it since the 10th.
Fix:      the owner started the instance; its name resolved again after about two minutes and
every graph was intact. A GitHub Actions job now reads the graph list through the live service
every six hours, so the store stays in use and a failed run shows an outage before a reader does.
The store also held two graphs added by hand on the 9th as tests; they are removed through a new
`DELETE /api/graphs/{g}` (passcode; no page offers it, and browsers may not call it), because the
store password was no longer at hand and the deployed service holds it.
Learned:  a free tier's idle rules are an outage waiting for a quiet week; whatever a shared link
depends on needs a scheduled check that fails loudly.
Evidence: `scripts/share_card.py`, `web/app/layout.tsx`, `web/public/robots.txt`,
`.github/workflows/context-keepalive.yml`, `context_layer/context_layer/app.py`, F119.
Tags:     site, context, failure, fix

## 20261216T0440 — The keep-alive skipped most of its runs; the store stopped again

Context:  the keep-alive job (20261213T1410) was scheduled every six hours. Its run at 02:19 UTC
on the 16th failed: the service returned 500 and the store's host name no longer resolved.
Result:   GitHub had run the schedule once a day in each repository (about 02:00 UTC), not four
times. The runs before the failure were 24.6 hours apart, just over the free tier's one day
without use; the gap before that, 22.8 hours, had not stopped the store, so reads through the
service do count as use. The job did its other duty: it turned red before a reader saw the outage.
Fix:      two independent schedulers. GitHub is asked hourly, so a skipped run costs an hour, not
six; a daily Vercel cron on the service (`context_layer/vercel.json`, 14:00 UTC) reads the graph
list half a day away from GitHub's observed runs. The owner starts the stopped instance again;
data survives a stop for seven days.
Learned:  a scheduler's asked-for interval is not its worst-case gap; size the gap against the
deadline and do not rely on one best-effort scheduler.
Evidence: `.github/workflows/context-keepalive.yml`, `context_layer/vercel.json`, F120;
failed run 49700479383.
Tags:     context, failure, fix
