# Findings: what we tried, what worked, what did not

<!-- Generated from docs/findings.toml by `make site`. Edit the TOML, not this file. -->

Every idea tried in this project, including the ones that failed. Failures are kept: they
are as much a result as the successes. Full narrative: [journal](journal.md); decisions:
[decision records](decisions/README.md).

Worked: 53 · Did not work: 18 · Mixed: 25 · Caught before it mattered: 24

## Gist: worked

- **F01** Sharing the data layer and the referee is what makes the scope fit the time, and every result faces the same tests.
- **F02** A check that fails on day one is working: fix the input, never bypass the check. Pattern guards see text, not intent, so test them with a table of should-block and should-allow cases.
- **F07** Computing what each number implies (a standard error, a count, a cost) is where design errors show up.
- **F08** Each classic backtest error produces a convincing number; a fixed referee rejects all four.
- **F11** Corrections for 'less information than it looks' always cost power on honest data; measure the cost.
- **F22** Pre-registration makes a disappointing result a clean one: what was expected, and by how much it missed, is on record.
- **F25** Simple heading rules find most sections; the misses are structural (exhibits, unusual headings) and are counted, not guessed.
- **F28** The quote failure rate rose off the tuning set, as expected; it is the first honest rate. Precision still needs the labelled sample.
- **F30** A missing section on the control issuer would bias the false-alarm baseline; coverage of the replay pair matters more than the overall rate.
- **F32** A merge rule in a view can be wrong and fixed later; a merge written into the store cannot.
- **F42** The event definition is clear enough that two different models give the same answer on almost every filing, so the reference set can score cheaper classifiers; two thirds of the LLM route are events.
- **F43** The cheapest classifier was also the most accurate here, and a strict quote check, not model judgment, caused the Claude candidates' lower recall.
- **F44** Choosing the classifier on a labelled sample first turned a 7-hour subscription job into a few-minute, $0.38 run whose error rate was already measured.
- **F45** The event is common enough to model and rare enough to be informative, and its rate moves with the rate cycle: high in the 2020-21 refinancing wave, low after rates rose.
- **F48** Real but modest skill. Which features carry it is measured in F49 (permutation importance), not here; an earlier version of this line named the rate level, which F49 withdrew.
- **F52** Components, default escaping and type checks against the exported data replace string templates, while the site stays plain files that compute nothing.
- **F53** One scene that performs a real result says more than four static cards; keeping motion in CSS and off the technical pages keeps the site plain files that compute nothing.
- **F54** Badges plus a role picker show who works where without the fifteen crossing lines a role-to-capability graph would need.
- **F55** A reader deciding on a pilot needs the ask and the failures on the first screen; a landing page sells, a briefing lets the reader decide.
- **F56** Mixing what is built with what is designed made both harder to read; the home page now shows only the design.
- **F57** A diagram earns trust when every arrow names what crosses it, and a design reads clearer when it serves one user.
- **F58** A searchable document store answers what was written; the PM needs a layer that says when a premise breaks.
- **F59** Keep the exploration loop with the builders; the PM sees only what survived testing.
- **F60** Draw the work as a loop the team runs; the PM touches it at three points and gets the value.
- **F61** A filter is not a flywheel stage: keep the referee, draw it where the testing happens.
- **F64** Components that evolve separately need their own numbers; the system number still names the snapshot that holds them.
- **F66** Key the review to the exact staged diff, so a fix made after the review cannot slip through unreviewed.
- **F73** The loop closes on a world with a visible answer: finds the cause, rejects decoys and the null world, learns each outcome when it is known. (Overstated per family; see F77.)
- **F75** The loop runs end to end without inflating itself; on this panel costs and turnover decide before any factor does, as in p1.
- **F76** Growth in volume is easy to show and easy to oversell; the page puts ideas passed next to ideas judged, and a rerun that changes only provenance counts as a clean reproduction.
- **F80** The planted cause was never too weak, the world was too short: evidence is counted in time blocks, and 13 or 14 blocks support what 3 could not. A prototype that carries only what it uses is tested in seconds.
- **F81** A smaller, reasoned family passes more easily than 22 blind specs, but the field name gives the cause away: the agent has shown it can propose, not that it can discover.
- **F82** A forecast is worth what its decision earns after the cost of the change: the ranking is real, and a one-threshold rule hands most of it back in trading.
- **F84** A trading threshold is a statement about costs: for a position held over the forecast's horizon, compute it as base rate + round-trip cost / loss avoided, and hold until the name is no riskier than average.
- **F85** A threshold written as a formula of the cost moves when the cost does; the higher return is the assumption's, not the rule's.
- **F86** The rule that failed on single scores works on blocks: count live evidence in the judge's unit, and test a stop rule in two worlds, one for each kind of error.
- **F87** A model refitted on a dead cause keeps trading: its scores still cross the entry line. A stop rule earns its place by the costs it ends, so measure it against the same world with the rule off.
- **F88** Move responsibilities before adding ideas, and demand identical output: a refactor that must reproduce every number has only one way to be right.
- **F90** What a PM knows can go through the same examiner as a signal: file it as data, test it where it speaks, trade it only after a verdict, and grade it afterwards.
- **F92** Split a book's return with an identity, not with reruns: weights times return in excess of the book sum exactly, and then each source has to pay its own way.
- **F93** Mock a new input by what makes it different from the old one (when it is known, how noisy it is) and give it a decoy that is independent by construction, not by hope.
- **F95** Make a team a list of names you can refuse before it runs, and make registration the Evaluator's job whatever the team is: then the trial count cannot depend on who was picked.
- **F98** A procedure that controls the share of false discoveries passes a true signal more easily when the family holds other true signals, so a part judged alone can look weaker than the same part judged in company; run the core alone to see what it does by itself.
- **F102** When a library records that something changed but not why, its own timestamps can name the cause, as long as the order of events it saw matches the order they happened.
- **F104** To show a graph interface at scale, generate the data by rules with the same shapes the real pipeline writes; it costs nothing and its planted causes give the reader something to find.
- **F107** A menu that names each page with a note lets the reader see where a page sits before opening it.
- **F109** For busy readers, tell each idea once, put the proof one click away and the full record two clicks away; shortening comes mostly from removing repetition, not from cutting evidence.
- **F112** Do not move what the reader must click; show what a click will hit before it lands.
- **F113** When a page answers three questions, name them as tabs; a fold hides what a reader does not know is there.
- **F114** Rename what readers see and keep what code and records use; explain a term where it is used, not on another page.
- **F116** Make a deck a page that reads the same data as the site, and print the PDF from it; check overflow by measuring, not by eye.
- **F117** A slide title is the claim, not the topic; a chart earns its place when the claim is a count or a comparison, and its labels must say exactly what was measured.
- **F118** A picture of a live tool shows what it does faster than a description; capture it by a committed script so it can be redone when the tool changes.

## Gist: did not work

- **F06** Check CI after every push; 'docs-only' is not a reason to skip lint.
- **F09** PBO measures whether selection helps, not whether the strategy works; when every variant is good it sits near 0.5 or above.
- **F13** Writing the bounds down first turns a failed fix into a clean result instead of a search for a window that passes.
- **F15** A proxy needs a pre-stated 'wrong if' test; this one had it, and it fired.
- **F20** In credit, trading costs decide the result before the factor does; a monthly quintile sort on noisy scores turns its book over every two months.
- **F23** For investment-grade issuers the Merton hedge ratio is close to 0, so equity moves cannot rank their bond returns.
- **F33** Lead time on the one issuer that failed means nothing when most peers get the same alert; the pre-registered base rate caught it, and the cause was an event rule without direction.
- **F36** Masking is a claim to be tested: names and years were hidden, but people, address and products still told the model whom it was reading.
- **F40** A recognition probe must first recognise something: on short excerpts it named nobody even with lender and subsidiary names left in, so passing it proved nothing, and one event cannot settle memory against signal.
- **F68** The null rate is sound but the out-of-sample judgement lacks power that a bigger world or stronger cause alone does not buy; examine the test before changing the world. (Overstated per family; see F77.)
- **F70** More history makes the judgement stricter on the null without steadily finding the cause; find why skill does not grow with history before changing p2.
- **F72** A 40-quarter demo world cannot give 95% power through a strict 22-spec test; the bar, a convention, asks too much of a demonstration.
- **F74** A smaller family makes BH less strict for every member, so the decoys pass more often; 8 of 140 is within noise of 5% but the bar was fixed first, so it fails.
- **F78** A rule fixed before the run is followed even when the miss is two events; and both honest tests say the same thing: three or four time blocks cannot support a discovery in a family of 22.
- **F83** One decision date is one time block whatever the number of issuers: a rule that acts on it is a coin toss, and a 12-turn run never holds more than two. Count a rule's errors over every turn it acts in, not at the end.
- **F89** A world of ten downgrades a year cannot carry two diffuse causes; and a rule must be compared with the same cases when it did not fire, or membership of a group passes for skill.
- **F96** An event rule is tested by the number of events, not the number of rows: a large effect on ten names and eight shocks is still eight noisy observations.
- **F120** A best-effort scheduler is not a guarantee: keep the worst-case gap, not the asked-for interval, under the deadline, and use two independent schedulers.

## All findings

### F01 · 20261119T2030 · platform — Five research directions as layers of one platform

**Outcome: Worked.** Sharing the data layer and the referee is what makes the scope fit the time, and every result faces the same tests.

- Tried: One shared point-in-time data layer and one validation engine (the referee) for all modules, instead of five independent demos.
- Result: Scaffold, point-in-time guard with tests, CI green on the first commit.
- Evidence: `docs/decisions/0001-one-platform-shared-layers.md`

### F02 · 20261119T2041 · process — Guardrails before code

**Outcome: Worked.** A check that fails on day one is working: fix the input, never bypass the check. Pattern guards see text, not intent, so test them with a table of should-block and should-allow cases.

- Tried: A pre-commit term scan, a tool hook that blocks history rewrites and skipped hooks, and a read-only release auditor.
- Result: The pre-commit hook blocked its first real commit (an unformatted hook script). A later guard edit was blocked by the guard itself, because the command text contained the pattern it blocks; the cases moved into a table-driven test run in CI.
- Evidence: `tests/hooks/test_guard_bash.sh`, `docs/journal.md`

### F03 · 20261119T2119 · design — Independent review of the design documents before commit

**Outcome: Caught before it mattered.** A rule stated twice (table and diagram) drifts unless one is derived from the other.

- Tried: Three read-only reviews (technical, clarity, project rules); diagrams rendered and inspected.
- Result: Five contradictions, e.g. a label-timing check that would have failed every valid row, and a verdict chart that disagreed with the verdict table.
- Evidence: `docs/design/02_p2_validation_engine.md`

### F04 · 20261119T2122 · p2 — Self-critique: who tests the referee?

**Outcome: Caught before it mattered.** 'It rejects the cheaters' is half a test; a referee also needs its false positive rate and power measured, and its rules fixed before results exist.

- Tried: Three critique rounds with different lenses: statistical validity, feasibility, steering risk.
- Result: Nothing measured the referee's own error rates; a calibration study was added (false positive rate on noise, power at known Sharpe). Thresholds and expectations are now pre-registered in committed documents.
- Evidence: `docs/design/reviews/round_1_statistical_validity.md`, `docs/design/reviews/round_3_steering_risk.md`, `docs/decisions/0006-pre-registration.md`

### F05 · 20261119T2131 · design — The self-critique had errors of its own

**Outcome: Caught before it mattered.** A fix written quickly is a new claim and needs the same scrutiny as the original.

- Tried: Recomputed every number and tested every new claim in the critique against the rest of the design.
- Result: 11 issues, several introduced by the critique itself (e.g. a ≤ 5 % bound that sampling error alone fails half the time; a PBO requirement my own learning note says is impossible for near-identical variants).
- Evidence: `docs/journal.md`

### F06 · 20261119T2132 · process — Skipped the CI check on a docs-only push

**Outcome: Did not work.** Check CI after every push; 'docs-only' is not a reason to skip lint.

- Tried: Pushed a Markdown-only commit without checking CI.
- Result: CI failed (the formatter also checks code blocks inside Markdown); found one commit later.
- Evidence: `docs/journal.md`

### F07 · 20261119T2301 · design — Every parameter argued from first principles

**Outcome: Worked.** Computing what each number implies (a standard error, a count, a cost) is where design errors show up.

- Tried: A 'Why these choices' table per design document, computing the consequence of each number.
- Result: Three design errors found: isotonic calibration on too few rows, a PBO sensitivity run of 2.7 M splits, and a holdout that could not confirm a modest effect.
- Evidence: `docs/design/00_overview.md`

### F08 · 20261119T2322 · p2 — Referee demo: four known cheats

**Outcome: Worked.** Each classic backtest error produces a convincing number; a fixed referee rejects all four.

- Tried: Synthetic cases with look-ahead, survivorship, shuffled cross-validation on overlapping labels, and the best of 200 noise strategies; 5 seeds each.
- Result: All REJECT on every seed. Naive results they would otherwise report: Sharpe 8.8–10.0 (look-ahead), 0.64–0.98 vs −0.26–0.09 on the honest universe (survivorship), AUC 1.00 (leaky CV), best noise Sharpe 1.17–1.64.
- Evidence: `reports/p2_demo/summary.md`

### F09 · 20261119T2322 · p2 — Pre-registered PBO rule rejected a clean strategy

**Outcome: Did not work.** PBO measures whether selection helps, not whether the strategy works; when every variant is good it sits near 0.5 or above.

- Tried: Case 4: a family of eight good variants, expected PASS.
- Result: REJECT on 2 of 5 seeds (PBO 0.83 and 0.67) although the selected variant was profitable out of sample in 100 % of splits. Fixed by ADR-0007: high PBO alone now gives INCONCLUSIVE; the pre-registered expectation was left as written.
- Evidence: `docs/decisions/0007-pbo-reject-needs-oos-failure.md`, `docs/learn`

### F10 · 20261120T0215 · p2 — Quant review 1: the referee trusted its caller

**Outcome: Caught before it mattered.** A referee tested only on honest inputs has shown only that it agrees with honest inputs.

- Tried: A reviewer probed p2 as a careless or adversarial caller would.
- Result: Four ways to PASS, e.g. a survivors-only strategy declaring the honest universe, look-ahead hidden by stamping features at the decision date, re-evaluating a finished trial on a better series. All fixed with regression tests (ADR-0008).
- Evidence: `docs/decisions/0008-harden-verdict-against-careless-callers.md`

### F11 · 20261120T0330 · p2 — ADR-0007 tested against its own falsification criteria

**Outcome: Worked.** Corrections for 'less information than it looks' always cost power on honest data; measure the cost.

- Tried: Whole-family simulation (case 6b) with pass criteria committed before the run.
- Result: Noise families 0 % PASS; all-good families 0–0.5 % REJECT; one good among noise 63 % PASS. All criteria met, so ADR-0007 stands. Cost of the hardening: 5-year fat-tailed power fell from 58 % to 44 %.
- Evidence: `reports/p2_demo/summary.md`

### F12 · 20261120T0500 · p2 — Quant review 2: seven more paths to PASS

**Outcome: Caught before it mattered.** Each 'trust the caller less' fix creates a new input the caller can omit; the defaults for missing inputs matter as much as the checks.

- Tried: Second adversarial probe of the hardened referee.
- Result: Fabricated net returns, losing months set to missing, abandoning 195 of 200 noise trials and finishing near-copies of the best, among others. Every probe now gives INCONCLUSIVE, REJECT or a refusal.
- Evidence: `docs/decisions/0009-statistics-against-selective-completion.md`

### F13 · 20261120T0600 · p2 — Pre-registered fix for smoothed returns

**Outcome: Did not work.** Writing the bounds down first turns a failed fix into a clean result instead of a search for a window that passes.

- Tried: A flat lag window instead of Bartlett weights for the effective sample size, with pass bounds committed first.
- Result: Failed: 5 of 13 cells above the 7 % false positive bound. Bartlett kept; an 8–9 % false positive rate on smoothed returns is an accepted, documented limit.
- Evidence: `docs/decisions/0009-statistics-against-selective-completion.md`, `reports/p2_demo/summary.md`

### F14 · 20261120T0630 · p2 — Quant review 3 and a stopping rule

**Outcome: Mixed.** A prototype referee needs a stopping rule too: list and date the remaining gaps instead of chasing them.

- Tried: Third review before declaring p2 done.
- Result: Understated turnover (×0.05) turned a REJECT into a PASS; fixed (turnover now comes from the weights). Signal verdicts have an overconfident bootstrap; not fixed, labelled uncalibrated and moved to the backlog.
- Evidence: `docs/backlog.md`

### F15 · 20261120T0640 · common — Plan C: bond returns modelled from equity (Merton)

**Outcome: Did not work.** A proxy needs a pre-stated 'wrong if' test; this one had it, and it fired.

- Tried: Without free bond data in view, model issuer bond returns from stock returns and a Merton hedge ratio (ADR-0010).
- Result: Later rejected as a proxy (F23). Real bond returns from an open-source TRACE panel replaced it as the main return source (ADR-0011).
- Evidence: `docs/decisions/0010-d1-issuer-level-credit-panel.md`, `docs/decisions/0011-real-bond-returns-osbap.md`

### F16 · 20261120T0715 · common — Public data sources: what the history really covers

**Outcome: Mixed.** Check how far back each series really goes, and coverage by exit status, before designing on it; equity-based factors are survivorship-exposed.

- Tried: Fetched FRED, SEC company facts and public prices.
- Result: Rating-bucket credit indices start only in 2023 (fallback: long-history Moody's yields and ETF prices). One price source answered with a bot check (not bypassed). Prices cover 85 % of current issuers but 40 % of exited ones.
- Evidence: `docs/data_sources.md`, `docs/design/01_common_data_layer.md`

### F17 · 20261120T0745 · common — Linking bond CUSIPs to SEC issuers by name

**Outcome: Mixed.** Audit a fuzzy link by hand, and validate the fix on a fresh sample, not the one the rules were written from.

- Tried: Match issuer CUSIPs to CIKs through 13F filings and SEC company names.
- Result: 'Drop on any conflict' kept 29 % of universe-months (13F filers mistype names). A weighted vote kept 65 %; a review made the vote stricter (54 %). A hand audit of 50 links found 10 % wrong; two rules fixed it and a fresh sample of 50 had 0 wrong (729 linked issuers).
- Evidence: `common/cusip_map.py`, `tests/common/test_common.py`

### F18 · 20261120T0720 · common — Universe missed a very large borrower

**Outcome: Caught before it mattered.** Check a universe against names you know should be in it, not only for internal consistency.

- Tried: Checked the issuer universe against names known to belong in it.
- Result: One of the largest borrowers was absent: it tags debt only under a tag the universe did not read. Ranked fallback lists of debt tags fixed it; the smallest member's debt rose from $435 M to $1.0 B.
- Evidence: `common/universe.py`

### F19 · 20261120T0930 · p1 — Pre-run code review of the p1 backtest

**Outcome: Caught before it mattered.** A default for missing data is a position: 'missing = worst' quietly builds a short book.

- Tried: Review before any result was computed.
- Result: Missing EBITDA was scored as the worst leverage, pushing issuers with missing filings into the short leg; momentum was missing for the first year; the last bond month was dropped. All fixed before the run.
- Evidence: `p1_systematic_credit/factors.py`, `tests/p1/test_p1.py`

### F20 · 20261120T1000 · p1 — Multi-factor credit composite, monthly quintile long-short

**Outcome: Did not work.** In credit, trading costs decide the result before the factor does; a monthly quintile sort on noisy scores turns its book over every two months.

- Tried: Value, quality, momentum and low risk, sector-neutral z-scores, Q5 − Q1, 30 bps one way, 8 pre-registered variants on real bond excess returns (2010-08 to 2025-03).
- Result: All REJECT. Gross Sharpe 0.14–0.48 (best t ≈ 1.8, not significant); one-way turnover 5–6.6× a year costs about 3.5 % a year against a gross spread of about 0.4 %; net Sharpe −0.41 to −1.23.
- Evidence: `reports/p1/summary.md`, `reports/p1/validation`

### F21 · 20261120T1000 · p1 — Single factor groups on real bond returns

**Outcome: Mixed.** Spread relative to peers (value) is the only group with a visible gross edge; 'quality' loses because safer issuers pay less spread.

- Tried: Each group alone, Q5 − Q1, same settings (4 pre-registered trials).
- Result: Gross % a year: value +1.2 (strongest), momentum +1.0 (but 9.7× turnover, worst net), low risk +0.6, quality −1.4. All REJECT after costs.
- Evidence: `reports/p1/summary.md`

### F22 · 20261120T1000 · p1 — Pre-registered expectations scorecard

**Outcome: Worked.** Pre-registration makes a disappointing result a clean one: what was expected, and by how much it missed, is on record.

- Tried: Four expectations committed (214cc92) before any p1 backtest ran.
- Result: 3 of 4 right. Wrong: expected a small positive net bond return; costs made it negative.
- Evidence: `docs/design/03_p1_systematic_credit.md`

### F23 · 20261120T1000 · p1 — Plan C as a stand-in for bond returns

**Outcome: Did not work.** For investment-grade issuers the Merton hedge ratio is close to 0, so equity moves cannot rank their bond returns.

- Tried: Same 12 trials on plan C modelled returns; compared with real bond returns month by month.
- Result: Cross-sectional dispersion 11× smaller than real bonds (0.0015 vs 0.0169), issuer rank correlation 0.16, long-short correlation 0.00. ADR-0010's 'wrong if' met; plan C also has a real survivorship bias (current tickers only).
- Evidence: `reports/p1/summary.md`, `docs/decisions/0010-d1-issuer-level-credit-panel.md`

### F24 · 20261120T1030 · p1 — Quant review of p1: verdicts hold, the explanation was wrong

**Outcome: Caught before it mattered.** An absolute threshold cannot tell a coverage gap from selection; compare exited issuers with survivors.

- Tried: Line-by-line review of the p1 run and its write-up.
- Result: No leakage. The first write-up blamed survivorship; for bonds that FAIL measures data coverage (exited issuers scored 82 % of months vs survivors 88.5 %, flat near exit), because p2's rule compares with an absolute 1 %. Turnover is real (Q5 churns 25 % a month).
- Evidence: `docs/decisions/0012-p1-v0-simplifications.md`, `docs/backlog.md`

### F25 · 20261120T0840 · p4 — Rule-based section splitting of 2018–2019 filings

**Outcome: Worked.** Simple heading rules find most sections; the misses are structural (exhibits, unusual headings) and are counted, not guessed.

- Tried: Headings matched by rules (liquidity, numbered debt note ending at the next note number), longest span to skip the table of contents; Exhibit 13 appended when a 10-K incorporates it.
- Result: 12 of 15 sections without the exhibit, 14 of 15 with it. The one miss is a 10-Q with no liquidity heading. Footnote markers like '(1)' first ended a debt note early; fixed by requiring the next note in the same numbering style.
- Evidence: `reports/p4/pilot/summary.md`, `p4_knowledge_layer/sections.py`

### F26 · 20261120T0840 · p4 — Extraction prompt v1 → v3 on the pilot

**Outcome: Mixed.** Prompt fixes trade one error for another; turn each rule into a mechanical check (value in quote, date in quote) instead of trusting the prompt.

- Tried: One combined schema per section (metrics, instruments, commitments, events), quotes verified; two template revisions from inspecting the pilot items.
- Result: v1: 4 wrong of 114 kept (wrong period, wrong metric name, a computed midpoint, wrong event type). v2 fixed those and broke exact dates (3). v3: every exact date matching, 2 of 136 values not inside their quote (inferred facility sizes, flagged by a check in code; a first ad-hoc check had missed them by matching digits inside longer numbers), 1 type error seen. Training-set check only.
- Evidence: `docs/design/05_p4_knowledge_layer.md`, `p4_knowledge_layer/prompts/section_facts.py`

### F27 · 20261120T0840 · p4 — The checker misread a table

**Outcome: Caught before it mattered.** Labels are measurements too: check table column headers, and have the precision sample labelled by someone who did not tune the prompt.

- Tried: Hand-inspection of pilot v2 items against the filing text.
- Result: A current-portion-of-debt figure was marked wrong; the table's columns run prior year → current year, so the model was right and the checker was not.
- Evidence: `docs/journal.md`

### F28 · 20261120T0917 · p4 — Extraction at scale: 30 issuers, template v3 unchanged

**Outcome: Worked.** The quote failure rate rose off the tuning set, as expected; it is the first honest rate. Precision still needs the labelled sample.

- Tried: Every 10-K, 10-Q and credit-relevant 8-K (item filter) of the 30 issuers in the 24 months before the replay event: 612 documents, 648 calls, 4 in parallel, in batches of 10 issuers.
- Result: 0 failed calls, about 15 minutes, $31.39 at list price. 4,224 items, 81 quotes not found (1.9 %, against 0 of 136 on the tuned pilot), 4,143 kept, 71 values not in their quote (1.7 %). Sections: 10-K 104/112, 10-Q 159/171, 8-K 385/385.
- Evidence: `reports/p4/full/summary.md`, `docs/design/05_p4_knowledge_layer.md`

### F29 · 20261120T0917 · p4 — Value-in-quote check missed whole-dollar amounts

**Outcome: Caught before it mattered.** A new kind of document breaks the checker before it breaks the model: sample the flags before trusting the flag rate.

- Tried: The value-in-quote check on the 30-issuer run.
- Result: 259 items flagged; a sample showed most were right: 8-Ks write "$750,000,000" and the check only converted by a factor of 1,000. Adding the whole-dollar scale (and a relative float tolerance) left 60, then 71 after more sections; the rest are real mismatches (face value against carrying value, a number from outside the quote).
- Evidence: `p4_knowledge_layer/extract.py`, `tests/p4/test_p4.py`

### F30 · 20261120T0917 · p4 — Fallback liquidity headings

**Outcome: Worked.** A missing section on the control issuer would bias the false-alarm baseline; coverage of the replay pair matters more than the overall rate.

- Tried: Five issuers' 10-Qs (one of them the replay control issuer) had no 'Liquidity and Capital Resources' heading. A fallback list (bare 'Liquidity', 'Financial condition and liquidity', 'Capital resources, uses and liquidity', 'Liquidity of ...') tried only when the standard heading is absent, so no section already found changes.
- Result: 10-Q sections 140 → 159 of 171, 10-K 102 → 104 of 112; all of the control issuer's 10-Qs found. Two issuers' 10-Qs are still missed (no heading at all in the text).
- Evidence: `p4_knowledge_layer/sections.py`, `reports/p4/full/summary.md`

### F31 · 20261120T0950 · p4 — Precision labelled by two independent LLM agents

**Outcome: Mixed.** Precision looks high where labellers agree, but a fifth of the sample is unclear and the labellers are machines; the floor is reported beside the point estimate.

- Tried: No person labels in this prototype (ADR-0014). 30 kept items per kind from the 25 non-pilot issuers, seed fixed; two Opus agents labelled each row from a written guide and the quote with its context only; a row is scored where both agree, a disagreement counts as unclear.
- Result: Agreement 90 % of rows. Precision 0.939 on 98 agreed rows (Wilson 0.873 to 0.972): commitments 23/23, debt instruments 19/21, events 23/25, metrics 27/29. 22 unclear; floor 0.767 if all were wrong. Errors: a lender-side facility as own debt, net debt to capitalisation as net leverage, unsupported secured flag, value from outside the quote, a computed sum, wrong event type.
- Evidence: `reports/p4/precision/summary.md`, `docs/decisions/0014-p4-precision-labelled-by-agents.md`

### F32 · 20261120T1000 · p4 — Entity resolution as a view over the fact store

**Outcome: Worked.** A merge rule in a view can be wrong and fixed later; a merge written into the store cannot.

- Tried: Merge facts that state the same thing without rewriting the append-only store: metric by (issuer, metric, period, latest recorded value wins), instrument by (issuer, coupon, maturity year) only when both are stated, commitment by (issuer, metric, target, deadline), event by (issuer, type, date).
- Result: 4,143 facts to 2,923 entities (541 instrument, 449 event, 124 metric, 106 commitment facts merged); 21 metric entities with values more than 5 % apart.
- Evidence: `p4_knowledge_layer/resolve.py`, `reports/p4/replay/summary.md`

### F33 · 20261120T1000 · p4 — Replay of a standard thesis: the base rate failed

**Outcome: Did not work.** Lead time on the one issuer that failed means nothing when most peers get the same alert; the pre-registered base rate caught it, and the cause was an event rule without direction.

- Tried: One standard thesis for all 30 issuers (liquidity covers 12-month maturities, net leverage at most 6.0x, falsifiers default and covenant amendment) with expectations E1-E4 committed before any alert (ADR-0015, 1ed3bfe); alerts at each document date from facts known then.
- Result: Event issuer alerted 712 days before the event (E1 yes, unmasked), control not at all (E2 yes), but 22 of 28 other issuers also alerted (E3 no), 21 of them only through the undirected covenant-amendment falsifier. The 712 days is the window's first checkpoint (censored, no timing information); the event issuer was a pilot issuer, the control was not. A review caught one event in two sections firing twice (peers' falsifier alerts 73 to 63, E3 unchanged).
- Evidence: `reports/p4/replay/summary.md`, `docs/decisions/0015-p4-standard-thesis-and-alert-rules.md`

### F34 · 20261120T1000 · p4 — Premises blind for lack of same-period metrics

**Outcome: Mixed.** Point-in-time correctness held, coverage did not: measure how often a rule can run before judging what it says.

- Tried: Evaluate each premise on the latest period, at most 200 days old, at which every metric it names is known; never mix periods.
- Result: Premises could be evaluated at 28 % (liquidity) and 18 % (leverage) of 522 checkpoints; for the event issuer at 1 and 0 of 13. Net leverage is stated by 6 of 30 issuers. One premise breach in the whole run, so the thresholds were never tested.
- Evidence: `reports/p4/replay/summary.md`, `p4_knowledge_layer/theses.py`

### F35 · 20261120T1005 · p4 — Pilot-issuer confound in the replay: checked, not found

**Outcome: Mixed.** Before re-running an expensive step to remove a confound, check whether the confound changes the answer; here no sign of a miss at the control, but a keyword proxy over the extracted sections cannot prove a true negative (quant review).

- Tried: The event issuer was a pilot issuer the template was tuned on, the control was not. Instead of re-extracting (same template, cached answer) or re-picking the control (a choice made on the outcome), check without an LLM call whether the control's zero alerts is an extraction miss: alerts from tuning documents, yield of pilot vs other issuers, and a keyword recall proxy for covenant amendments.
- Result: 0 of the event issuer's 4 alerts come from tuning documents; pilot issuers yield 6.1 facts per document against 8.4 for the rest; the control has 6 amendment sentences, none dated early enough to fire in the window (all retell one amendment older than the window). One non-pilot peer has 15 dated in-window sentences and 1 fact, so misses exist and lower peers' counts.
- Evidence: `reports/p4/confound/summary.md`, `p4_knowledge_layer/confound.py`

### F36 · 20261120T1035 · p4 — Masked replay: alerts survived, masking did not hide the issuers

**Outcome: Did not work.** Masking is a claim to be tested: names and years were hidden, but people, address and products still told the model whom it was reading.

- Tried: Re-extract the event and control issuers with name words, tickers and subsidiary abbreviations replaced and years shifted +12, replay with peers unchanged, and ask a probe which company and year a masked section is from (ADR-0016, pre-registered).
- Result: Event issuer 5 relevant alerts (4 unmasked), first 712 days before; control none (M1-M3 yes). The probe named both issuers with high confidence (M4 no), so the pass is not evidence against memory. Dates survived the shift unchanged. 39 calls, $2.90.
- Evidence: `reports/p4/replay_masked/summary.md`, `docs/decisions/0016-p4-masked-replay.md`

### F37 · 20261120T1050 · p4 — Quant review of p4: nothing blocking, three claims too strong, one dating bug

**Outcome: Caught before it mattered.** A rule that is right on dated events can be wrong on undated ones: a missing date filled with the filing period turns old history into news every quarter.

- Tried: A read-only methods review of the whole p4 module before closing it for the milestone: point-in-time handling, masking and the year shift, ledger records, whether conclusions follow from the evidence, tests.
- Result: No point-in-time leak; E3 and M4 failures stand. Found: an undated event in a 10-Q or 10-K is dated at the period end, so it passes the 200-day filter and can fire again each quarter (9 of the 30 falsifier alerts from 10-Q/10-K filings; E3 barely moves, 22 to 21 of 28); the unmasked replay trial stores no hash of facts or rule parameters; the confound check and the masked replay claimed more than they show (true negative; memory cannot invent events). Claims reworded, the ledger completion fixed, the rest in the backlog for the v2 thesis.
- Evidence: `docs/design/05_p4_knowledge_layer.md`, `docs/backlog.md`, `p4_knowledge_layer/run.py`

### F38 · 20261120T1135 · p4 — Thesis v2: fixing the falsifier dating leaves E3 failing (21 of 28)

**Outcome: Mixed.** The dating bug was real but small; the alerts fail to single out the event issuer because an undirected covenant-amendment event fires at 20 of 28 peers.

- Tried: ADR-0017: ADR-0015's thesis with one rule changed, an event from a 10-Q or 10-K is a falsifier only if the text states its date (the fallback was the period end, so a retold old event fired again each quarter). Pre-registered with E1-E4 unchanged; not blind, the quant review had counted the effect. Inputs hash on the trial; tests for the 200-day filter, the fallback and the point-in-time prefix property.
- Result: As previewed: E1, E2, E4 met, E3 failed with 21 of 28 other issuers alerting (was 22). Falsifier alerts 67 to 59; the event issuer keeps its 4, the first 712 days before the event; the control stays at zero. 20 of 28 peers still have a falsifier alert; 53 of the peers' 55 falsifier alerts are covenant amendments.
- Evidence: `docs/decisions/0017-p4-thesis-v2-falsifier-dating.md`, `reports/p4/replay_v2/summary.md`, `p4_knowledge_layer/alerts.py`

### F39 · 20261120T1148 · p4 — Thesis v3: directed amendments pass E1-E4, resting on one amendment

**Outcome: Mixed.** Giving an event a direction removed the false-alarm base rate, but one label decides the event issuer and the model that chose it may know the issuer, so it is a conditional pass.

- Tried: ADR-0018: a covenant amendment is a falsifier only if one LLM call on a masked excerpt labels it distress (98 calls, pilot of 20 from peers only, prompt unchanged after review). E1-E4 pre-registered word for word; a pass counts only after a stronger-masking check.
- Result: Labels routine 81, unclear 12, distress 5. E1-E4 met: event issuer 1 alert, 712 days before; control none; 6 of 28 peers alert (v2: 21); unclear-as-distress sensitivity 9 of 28. The event issuer's pass is one amendment retold in 5 filings, labelled distress 2, unclear 2, routine 1.
- Evidence: `docs/decisions/0018-p4-thesis-v3-directed-amendments.md`, `reports/p4/replay_v3/summary.md`, `p4_knowledge_layer/direction.py`

### F40 · 20261120T1226 · p4 — Stronger-masking check of v3: the probe had no power, thread stopped

**Outcome: Did not work.** A recognition probe must first recognise something: on short excerpts it named nobody even with lender and subsidiary names left in, so passing it proved nothing, and one event cannot settle memory against signal.

- Tried: ADR-0019: mask every capitalised word used by fewer than 10 of 30 issuers, run the identification probe first (with ADR-0018's excerpts as a positive control), then relabel all 98 amendments.
- Result: Probe 26 calls: positive control named the event issuer in 0 of 13 excerpts, level 1 in 0 of 13. The trial was abandoned before relabelling (ADR-0020); v3 stays 'separates this one event, look-ahead not ruled out'.
- Evidence: `docs/decisions/0019-p4-v3-stronger-masking-check.md`, `docs/decisions/0020-p4-stop-thesis-thread-at-v3.md`

### F41 · 20261120T1415 · p3 — Full-text search finds the notices, but leaves 7,100 filings for the LLM

**Outcome: Mixed.** Searching an index instead of screening downloads worked, and dropping contract exhibits halved the candidates, but a phrase cannot tell a redemption notice from a new issue's terms, so the classification step still needs a labelled set before any full run.

- Tried: ADR-0021's search for nine phrases in 8-Ks since 2009-04, then ADR-0022: notice documents only (8-K body, EX-99), one document per filing, a keyword pre-filter before the LLM.
- Result: 224,758 hits in 89,002 8-Ks; 13,606 candidate filings of 1,167 issuers, 13,604 downloaded. Rule events 2,075, pre-filter drops 4,429, LLM calls needed 7,100 (ADR-0021 alone: about 20,000). Median document 1,547 words, 100 M words in all.
- Evidence: `docs/decisions/0022-p3-one-notice-document-and-llm-prefilter.md`, `reports/p3/candidates/summary.json`, `reports/p3/docstats/summary.json`

### F42 · 20261120T1435 · p3 — Two agents from different models agree on 98 % of sampled LLM-route filings

**Outcome: Worked.** The event definition is clear enough that two different models give the same answer on almost every filing, so the reference set can score cheaper classifiers; two thirds of the LLM route are events.

- Tried: ADR-0023: 150 LLM-route filings stratified by route, labelled independently by Opus 5.5 and Fable 5.2 from one guide on the classifier excerpt, as the reference for choosing the classifier.
- Result: Agreement 0.98 (expectation L5: at least 0.85). Agreed: 96 events, 51 non-events, 3 unclear; new-issue 8-Ks split 29 of 60, tender-only 48 of 56, other 19 of 31.
- Evidence: `docs/decisions/0023-p3-reference-labels-and-classifier-choice.md`, `reports/p3/reference/summary.json`

### F43 · 20261120T1459 · p3 — A decision model matches the agent reference set best and costs least

**Outcome: Worked.** The cheapest classifier was also the most accurate here, and a strict quote check, not model judgment, caused the Claude candidates' lower recall.

- Tried: ADR-0023: Haiku 5.5 and Sonnet 5.5 (Batches API, ADR-0021 prompt and quote check) and Jev (OpenRouter decision endpoint, threshold 0.5) on 147 agreed reference filings.
- Result: Precision / recall: Jev 0.979 / 0.979, Sonnet 0.976 / 0.865, Haiku 0.910 / 0.740. Jev chosen; about $0.40 for the 7,100. Every Claude miss was a correct call whose quote failed the verbatim, 40-word check. L6 held, L7 was wrong.
- Evidence: `docs/decisions/0023-p3-reference-labels-and-classifier-choice.md`, `reports/p3/compare/summary.json`

### F44 · 20261120T1508 · p3 — Jev labels 7,100 filings for $0.38 with no failure

**Outcome: Worked.** Choosing the classifier on a labelled sample first turned a 7-hour subscription job into a few-minute, $0.38 run whose error rate was already measured.

- Tried: ADR-0023's chosen classifier on every LLM-route filing, one decision call each, threshold 0.5, excerpt offsets kept as the source span.
- Result: 7,100 labelled, 0 failures, 4,865 events (68.5 %; reference sample 65 %); 9.1 M input tokens, $0.38, a few minutes. 722 filings have p between 0.3 and 0.7.
- Evidence: `reports/p3/classify/summary.json`, `reports/p3/compare/report.md`, `docs/decisions/0023-p3-reference-labels-and-classifier-choice.md`

### F45 · 20261120T1532 · p3 — One issuer-quarter in eight is followed by an announced redemption or tender

**Outcome: Worked.** The event is common enough to model and rare enough to be informative, and its rate moves with the rate cycle: high in the 2020-21 refinancing wave, low after rates rose.

- Tried: ADR-0021 labels: rule events plus Jev events as one event table, issuer-quarter rows 45 days after quarter end, label 1 if an event is announced in the next 182 days.
- Result: 30,500 issuer-quarters (61 decisions, 2011-2026), 3,938 labelled 1 = 12.9 % (L3: 5-40 %, holds); rule events alone 5.6 %; by year 8.6 % (2023) to 20.9 % (2020).
- Evidence: `reports/p3/labels/summary.json`, `docs/decisions/0021-p3-event-labels-and-text-source.md`

### F46 · 20261120T1532 · p3 — Label audit: the gate holds, the rule misses its own expectation

**Outcome: Mixed.** The labels may feed a model, but the rule is the noisier labeller: an item test cannot see a new issue filed under Item 8.01 or an earnings release recounting past redemptions.

- Tried: ADR-0021/0022 audit: Opus 5.5 and Fable 5.2 label 120 filings in five strata (15 rule events, 15 Jev events, 30 Jev non-events, 30 filtered out, 30 non-candidate 8-Ks before a debt prospectus).
- Result: Agreement 117 of 120. Gate 28 of 30 = 0.933 (holds); rule 13 of 15 (L1 wrong); Jev 15 of 15; Jev non-events 1 miss of 30; filtered 0 of 30 (L4 holds); recall stratum 0 of 30, recall interval 0.31-1.0.
- Evidence: `reports/p3/audit/summary.json`, `docs/journal.md`

### F47 · 20261120T2210 · p3 — Pre-run review catches a ticker look-ahead in the equity return

**Outcome: Caught before it mattered.** A missing value carries no timestamp, so the look-ahead check could not see this leak; only a review of where the missingness comes from could.

- Tried: Independent methodology review of the pre-registered p3 feature and model code before any fit.
- Result: Tickers are as of retrieval, so a missing 3-month equity return marked issuers that later stopped trading, often after a change of control that triggers a tender. Dropped from the model inputs by ADR-0025 before the first fit; four smaller code-vs-ADR mismatches fixed.
- Evidence: `docs/decisions/0025-p3-drop-equity-return-before-fit.md`

### F48 · 20261120T2210 · p3 — Structured event model beats the naive history (p2 PASS)

**Outcome: Worked.** Real but modest skill. Which features carry it is measured in F49 (permutation importance), not here; an earlier version of this line named the rate level, which F49 withdrew.

- Tried: ADR-0024 family p3_events_v1: logit and depth-3 GBM on 15 point-in-time features, purged walk-forward, 41 test decisions 2016-2026, scored against size decile x past-event frequency.
- Result: GBM Brier skill 0.028 [0.016, 0.042], AUC 0.737, PASS; logit 0.014 [0.000, 0.029], PASS. Naive history beats the overall rate by 0.072. Skill holds in both regimes (0.021 before 2022, 0.043 after). All five expectations held.
- Evidence: `reports/p3/model/summary.json`, `reports/p3/validation/p3_events_v1.gbm.md`

### F49 · 20261120T2227 · p3 — Permutation importance: past events dominate; a claim from coefficients withdrawn

**Outcome: Caught before it mattered.** Coefficients had suggested the rate level mattered; permutation could not confirm it (and can barely test a feature equal across issuers), so the claim is withdrawn as unsupported, not refuted. Past events carry most of what the models use.

- Tried: Out-of-fold permutation importance for the registered logit and GBM: each fold's model refit exactly (gap 0.0), one feature or group shuffled 20 times on each test block, rise in Brier; logit coefficient sign stability across folds.
- Result: Past events: Brier rise 0.016 (GBM) and 0.014 (logit), 11/11 folds. Balance-sheet group about 0.001, 11/11 in both; size next. Rates: no measurable reliance (shuffles within a 4-decision block mix only 4 values, so understated by construction), despite a logit coefficient with the same sign in 11/11 folds. Coupon gap: nothing alone.
- Evidence: `reports/p3/importance/report.md`, `docs/journal.md`

### F50 · 20261120T2302 · p3 — Quant review: GBM skill is mostly ranking; the logit's is mostly the event rate

**Outcome: Mixed.** The GBM result holds up; the logit's PASS is borderline and mostly rate-tracking. Binomial calibration intervals had overstated the logit's miscalibration.

- Tried: Descriptive checks on the stored p3 predictions after the quant review: skill against a reference shifted to the model's mean in each test block (no labels), calibration intervals from a date-block bootstrap, the skill interval across bootstrap seeds and block lengths, and a null test with labels independent of features.
- Result: GBM keeps 0.0245 of its 0.0284 skill against the mean-matched reference, the logit 0.0032 of 0.0136. The logit's PASS lower bound is 0.0002 with p2's seed and about -0.001 with other seeds. Wider date-block intervals leave 1 logit decile outside, not 5. The reference's own estimation noise is worth about 0.0014 of free skill.
- Evidence: `reports/p3/diagnostics/summary.json`, `reports/p3/figures/README.md`, `docs/journal.md`

### F51 · 20261121T1529 · design — Site home rebuilt around four capabilities, each with its evaluation and risks

**Outcome: Mixed.** Fewer, clearer capabilities, each paired with an evaluation and a risk table; the evidence is uneven (the Studio's orchestration and the PM-skill half of the Knowledge Engine are not built), and the pages say so.

- Tried: Replaced the module-card overview with a capability story. A six-capability draft (data, knowledge, events, strategies, referee, autonomous research) was cut by asking of each: if it were removed, would the others cover its value? Data became an input (bought, not built), the referee became the Evaluator step inside autonomous research, and the rest were named after the research areas they serve.
- Result: Four capabilities: Agent Studio (entry point, autonomous research), Knowledge Engine and Signal Forge (the engines), Systematic Credit (the outlet). Each page has the same sections: problem, what it does, how it works, how we evaluate it, risks and controls, prototype evidence, honest limit. Every number is still read from the committed reports; old capability routes redirect.
- Evidence: `web/lib/capabilities.ts`, `docs/design/07_site_and_reports.md`, `docs/journal.md`

### F52 · 20261121T1557 · design — Site moved to Next.js with static export; same data, same pages

**Outcome: Worked.** Components, default escaping and type checks against the exported data replace string templates, while the site stays plain files that compute nothing.

- Tried: Ported the hand-written single page (740 lines of HTML string templates, hash routes) to Next.js App Router with TypeScript and static export (ADR-0026). The exporter writes web/data/site.json instead of a script; pages read it at build time.
- Result: 14 routes pre-rendered as static HTML, each with its content before any script runs; filters, expandable trial rows and the legacy hash redirect work; no console errors; no horizontal scroll at 390 px; typecheck and build pass. Every number is the same as on the old page; old hash links redirect to the new paths.
- Evidence: `docs/decisions/0026-site-nextjs-static-export.md`, `web/app/layout.tsx`, `docs/design/07_site_and_reports.md`

### F53 · 20261121T1627 · design — Home page as a product landing page, with motion only where it explains a result

**Outcome: Worked.** One scene that performs a real result says more than four static cards; keeping motion in CSS and off the technical pages keeps the site plain files that compute nothing.

- Tried: Renamed the site to Crediverse (name in one file, web/lib/brand.ts) with an original mark, and rebuilt the home page as a landing page: a hero scene that plays the Signal Forge result from the p3 report, a proof strip, banded sections and auto-advancing capability tabs. Motion is CSS-only (web/app/motion.css); a small script only marks when a scene is visible. Notebook and capability pages stay static.
- Result: The hero scene types the question, grows the ten decile bars, draws the issuer-history reference and lands the Evaluator verdict, all from report numbers. Tabs advance every 8 s and pause on hover. With reduced motion every element shows in its final state. Nothing overflows at 1280 or 390 px on any of the 12 pages; light and dark both checked. No animation library and no third-party requests.
- Evidence: `web/app/page.tsx`, `web/app/motion.css`, `docs/journal.md`, `docs/design/07_site_and_reports.md`

### F54 · 20261121T1642 · design — Architecture diagram with the roles that use each capability

**Outcome: Worked.** Badges plus a role picker show who works where without the fifteen crossing lines a role-to-capability graph would need.

- Tried: Replaced the home page's box-and-arrow map with a hand-drawn SVG architecture diagram: inputs at the bottom, Knowledge Engine and Signal Forge, the Evaluator as a gate with a check where each result crosses it, Agent Studio and Systematic Credit at the top. Each capability lists the roles that use it (AI team, quant research, portfolio manager, credit analyst, trader, risk); the diagram shows them as badges, and picking a role highlights its capabilities and lists what it does in each. Phones get a separate narrow drawing.
- Result: Reads at 1280 and 390 px with no horizontal scroll; the right drawing shows at each width; light and dark checked; selecting a role dims the capabilities it does not use. The same roles appear on the home tabs (Used by) and on each capability page (Who uses it).
- Evidence: `docs/design/07_site_and_reports.md`, `web/lib/capabilities.ts`

### F55 · 20261121T1647 · design — Home page rewritten from a landing page into a briefing for a pilot decision

**Outcome: Worked.** A reader deciding on a pilot needs the ask and the failures on the first screen; a landing page sells, a briefing lets the reader decide.

- Tried: Replaced the landing page (hero scene, auto-advancing tabs, dark band, call-to-action buttons) with a briefing: a memo strip (status, proposed next step, decisions asked for), a four-point summary, the proof strip, one exhibit with a scorecard of what passed, what is not ready and what failed, the architecture diagram, a capabilities-at-a-glance table, the controls, the staged proposal with the pilot's scope, needs, measures and gate, and the decisions asked for.
- Result: Every number still comes from the reports. The failures (factors below their costs, noisy alerts, orchestration not built) sit next to the passes in the first screens. Build passes; no page-level horizontal scroll at 1280 or 390 px; the table scrolls inside its own box on phones.
- Evidence: `web/app/page.tsx`, `web/app/globals.css`, `docs/design/07_site_and_reports.md`

### F56 · 20261121T1652 · design — Home page reduced to the architecture, without build progress

**Outcome: Worked.** Mixing what is built with what is designed made both harder to read; the home page now shows only the design.

- Tried: Removed the briefing's status strip, summary, proof numbers, exhibit scorecard, pilot stages and asks. The home page now holds the architecture diagram, one card per capability (delivers, used by, checked by, key risk), how a request flows, and the design rules. The unused hero scene was deleted.
- Result: One page reads as the design alone; results and status remain on the capability pages and in the Lab Notebook. Build passes; no horizontal page scroll at 1280 or 390 px.
- Evidence: `web/app/page.tsx`, `docs/design/07_site_and_reports.md`

### F57 · 20261121T1730 · design — Architecture diagram rebuilt with labelled connectors, one user, colours and icons

**Outcome: Worked.** A diagram earns trust when every arrow names what crosses it, and a design reads clearer when it serves one user.

- Tried: Replaced the SVG diagram with a CSS-grid diagram: inputs, the two engines, the Evaluator band (ledger, failures published), the Agent Studio and Systematic Credit, with the PM at both ends (asks and gets an evidence pack; signs off a strategy). Every connector names its payload (question, research task, checked facts, test results, passed signals only, strategy with costs and limits). Each capability got a colour and an icon, tags got colour by meaning (check, risk, failure). Users cut from six roles to one, the PM: the role picker and badges were removed, and each capability states what it gives the PM.
- Result: The vague labels ("questions in, sourced results out", "results") are gone; every arrow says what crosses it. Typecheck and build pass; no horizontal page scroll at 1280 or 390 px; phones get the layers as one chain in reading order.
- Evidence: `docs/design/07_site_and_reports.md`, `web/components/Icon.tsx`, `web/lib/capabilities.ts`

### F58 · 20261121T1735 · design — Knowledge Engine defined as an active knowledge layer

**Outcome: Worked.** A searchable document store answers what was written; the PM needs a layer that says when a premise breaks.

- Tried: Added the knowledge-layer design to the Knowledge Engine page and its capability data: four kinds of knowledge (documents, knowledge graph, definitions, decision traces), a maturity ladder L0 to L4 with L4 (active) as the target, five alert triggers, a thesis record with monitored premises and bitemporal dates, an illustrative alert from thesis to decision trace, four ways to capture unwritten PM judgement, and two new risks (stale theses, non-public information).
- Result: The engine's job is now stated as telling the PM when the reason behind a position stops holding, not only as fact extraction; the prototype's evidence (fact precision, noisy alerts) is unchanged and stays on the page.
- Evidence: `web/components/KnowledgeLayer.tsx`, `web/lib/capabilities.ts`, `docs/design/07_site_and_reports.md`

### F59 · 20261121T1750 · design — Agent Studio renamed Autonomous Agent Studio and moved off the PM's path

**Outcome: Worked.** Keep the exploration loop with the builders; the PM sees only what survived testing.

- Tried: Renamed the Agent Studio to Autonomous Agent Studio and made it the AI team's research workbench rather than the PM's entry point: the diagram's top-left now shows the team posing ideas and getting back an evidence pack; the PM's end shows premise alerts, briefs, signals and strategy sign-off. The request flow starts from the team's idea; the Studio's page says the PM never operates it.
- Result: The PM's touchpoints are only outputs that passed the Evaluator; the exploration loop, with its many failed trials, stays with the team. Typecheck, build and tests pass.
- Evidence: `docs/design/07_site_and_reports.md`, `web/lib/capabilities.ts`, `web/app/page.tsx`

### F60 · 20261121T1820 · design — Architecture redrawn as a flywheel run by the AI team

**Outcome: Worked.** Draw the work as a loop the team runs; the PM touches it at three points and gets the value.

- Tried: Replaced the layered diagram with a six-stage platform flywheel (Know, Explore, Test, Signal, Invest, Learn) with the AI team at the hub and three light PM touchpoints; drew the Autonomous Agent Studio as a five-stage inner flywheel (Propose, Build, Test, Report, Remember) with its components marked built or planned; drew the Knowledge Engine as a bottom-up stack: sources, vendor knowledge graph, the team's knowledge layer, the context graph of decision traces, and services.
- Result: The loop shows where compounding comes from (decision traces and outcomes into the context graph, failed trials into the ledger). Typecheck, build and tests pass; no horizontal page scroll at 390 px on the home, Studio and Knowledge Engine pages.
- Evidence: `web/components/Flywheel.tsx`, `web/components/Platform.tsx`, `web/app/page.tsx`, `docs/design/07_site_and_reports.md`

### F61 · 20261121T1850 · design — Evaluator removed as a stage of the main flywheel

**Outcome: Worked.** A filter is not a flywheel stage: keep the referee, draw it where the testing happens.

- Tried: Asked whether Test needs to be its own stage on the platform flywheel. Kept the Evaluator but dropped the stage: the wheel is now Know, Explore, Signal, Invest, Learn; the Evaluator stays step 3 of the Studio's inner flywheel (tagged independent) and appears as a referee tag at the hub. A checkpoint drawn on the Explore to Signal arc was considered and rejected.
- Result: The wheel no longer draws the same step twice; the check is still visible and still independent of the proposer. Build and tests pass.
- Evidence: `web/components/Platform.tsx`, `docs/design/07_site_and_reports.md`

### F62 · 20261121T1910 · p1 — Systematic Credit retargeted: agent judgement inside fixed rails

**Outcome: Mixed.** Let agents supply the judgement and code supply the discipline, and judge the agent only on years it has not read.

- Tried: Set the target for Systematic Credit beyond agents operating a fixed engine: level 2 (agent judgements from filings, calls and news enter as factors) and level 3 (an agent writes a thesis per position and proposes entries and exits), with accounting, costs and limits fixed code at every level and the PM approving rules and limits. Agent books are judged forward (paper trading, post-cutoff dates) against the rules-based book; masked backtests are a weak check. Name kept. ADR-0027.
- Result: Design only; nothing of levels 1 to 3 is built. The page states what exists (engine, Evaluator, ledger) and what does not (the agent loop).
- Evidence: `docs/decisions/0027-p1-agent-judgement-fixed-rails.md`, `docs/design/03_p1_systematic_credit.md`, `web/components/CreditAgents.tsx`, `web/lib/capabilities.ts`

### F63 · 20261121T2020 · design — Flywheel prototype design cut to what the first turn reads

**Outcome: Caught before it mattered.** Keep a part only if the first turn reads it; the cut also exposed a test that needed look-ahead to pass.

- Tried: Reviewed the v0.1.0 prototype design with one test per part: does a stage of the first full turn read it, or does the acceptance test need it? Cut the Know extractor, entity graph and premise monitor, the Invest simulator (one kernel clock instead), the duplicate Brier in Signal, thesis and PM rating fields, spreads and bonds in the mock world, and the liquidity rail. Added one A.B.C version for the whole prototype with a bump script.
- Result: v0.2.0 has 4 kernel parts and fewer moving pieces per stage. The review also caught two acceptance errors: turn two could not see turn one's 4-quarter outcome without look-ahead (now turn t+4), and a one-seed noise test was luck (now rates over 20 seeds).
- Evidence: `docs/design/flywheel/20261121T2020_v0.2.0_flywheel_prototype_en.html`, `docs/design/flywheel/VERSION`, `scripts/bump_version.sh`, `.claude/skills/prototype-stage/SKILL.md`

### F64 · 20261121T2115 · design — Flywheel components versioned independently of the system

**Outcome: Worked.** Components that evolve separately need their own numbers; the system number still names the snapshot that holds them.

- Tried: Added one A.B.C version file per flywheel component (seven, all at 0.2.0) next to the system version, a make target to bump one component, a Components table in the snapshot README for each component's history, and the component version in each snapshot heading. The system version still names each snapshot and moves by the largest part any component moved.
- Result: Snapshot v0.2.1 (a patch: no component changed). Bumping reuses the existing script unchanged; a test fails if a version file is not A.B.C or is missing from the README table.
- Evidence: `docs/design/flywheel/README.md`, `docs/design/flywheel/20261121T2114_v0.2.1_flywheel_prototype_en.html`, `Makefile`, `.claude/skills/prototype-stage/SKILL.md`

### F65 · 20261121T2149 · flywheel — Mock world's planted cause was published after its effect

**Outcome: Caught before it mattered.** A planted cause must be public before its effect, or the acceptance test rewards look-ahead.

- Tried: Built flywheel step 1: a mock world (200 issuers x 40 quarters, one planted cause, ten random-walk decoys) and an append-only PIT store, with look-ahead tests; then a quant review of both.
- Result: The review found a quarter-q downgrade driven by leverage published 45 days after q, so an honest model passed about 14 of 20 seeds and a leaky one passed easily; the store also allowed back-dating. Fixed: the cause is the change to q-1 and the downgrade falls after its report; appends carry the clock time. Honest power now: median clustered t 3.5, 18 of 20 seeds, exactly the acceptance bar. Ten decoys pooled pass 22% with ordinary errors and 4% clustered.
- Evidence: `flywheel/world.py`, `flywheel/store.py`, `tests/flywheel/test_world_and_store.py`, `scripts/flywheel_honest_power.py`, `docs/design/flywheel/20261121T2147_v0.2.2_flywheel_prototype_en.html`

### F66 · 20261121T2150 · process — Code commits gated on a self-critique and three review rounds

**Outcome: Worked.** Key the review to the exact staged diff, so a fix made after the review cannot slip through unreviewed.

- Tried: Added a pre-commit gate: a commit that stages code needs a review record (self-critique, rounds 1 to 3, round 3 clean) keyed by the hash of the exact staged diff; the self-review skill gives the procedure.
- Result: Tests cover a missing record, a diff changed after review, an incomplete record and docs-only commits. First use is the step 1 commit.
- Evidence: `scripts/review_gate.py`, `.githooks/pre-commit`, `.claude/skills/self-review/SKILL.md`, `tests/test_review_gate.py`

### F67 · 20261121T2231 · flywheel — Walking skeleton runs; the real factor passes in 6 of 20 seeds

**Outcome: Mixed.** Out-of-sample judging at quarter 28 has far less power than the in-sample power check suggested; fix power in step 3 as a recorded trial.

- Tried: Built flywheel step 2: kernel clock and one shared feature and label definition, the five stages (scripted Idea agent with 22 specs judged once by the p2 Evaluator, logistic Signal, one-rule Invest with two rails and costs, Learn appending traces to the PIT store), and a 20-seed run.
- Result: The loop closes: all 632 resolved traces are in the Context at t+4 and none earlier. Decoys pass 12 of 400 trials (3%), but the real factor passes in only 6 of 20 seeds against the 18 needed. A unit test caught a family closed before all its specs had history; the quant review caught traces reaching Know one turn late behind a check that could not fail.
- Evidence: `flywheel/run.py`, `flywheel/explore.py`, `flywheel/learn.py`, `tests/flywheel/test_skeleton.py`, `docs/design/flywheel/20261121T2228_v0.3.0_flywheel_prototype_en.html`

### F68 · 20261121T2253 · flywheel — No judging time, world size or cause strength in the grid gives acceptance power

**Outcome: Did not work.** The null rate is sound but the out-of-sample judgement lacks power that a bigger world or stronger cause alone does not buy; examine the test before changing the world. (Overstated per family; see F77.)

- Tried: Measured Explore's p2 judgement on 40 seeds held out from acceptance over judging quarter {28, 32}, issuers {200, 400} and b {2, 3, 0}, with a decision rule fixed before the run (factor >= 38 / 40, decoys and b = 0 specs <= 5%).
- Result: No setting qualifies. Best: b = 3, 400 issuers, quarter 32: factor 31 / 40. At b = 2 judging later adds nothing (6 / 40 both); 400 issuers gives 23 / 40. Decoys 0.8-3.3% and b = 0 specs 0.7-3.3% in every cell.
- Evidence: `scripts/flywheel_evaluator_power.py`, `docs/journal.md`

### F69 · 20261121T2314 · flywheel — The real factor fails p2 on interval width; the pre-fixed gate rule misread ties

**Outcome: Caught before it mattered.** Power is lost to a wide interval on a weak Brier signal with ~3 independent test blocks, not to BH; a diagnosis rule needs a tie-break before it decides.

- Tried: Re-judged the F68 worlds (seeds 100-139, quarter 28, issuers {200, 400}, b {2, 3}) keeping both Brier skill intervals, BH and checks per factor spec, with a rule fixed first: classify each failure by the first gate the factor spec with the smaller BH p fails.
- Result: The rule says 'score' (31 of 51 at b = 2), but 60 of 85 failures tie on BH p (59 at p = 1) and fall to the level spec, which has no skill. On the change spec (post hoc) the interval binds in 23 of 34 failures at 200 issuers, b = 2; BH in 2. In-sample ceiling BSS is 0.005; the test sees about 3 independent 4-date blocks.
- Evidence: `scripts/flywheel_power_diagnosis.py`, `docs/journal.md`

### F70 · 20261121T2325 · flywheel — Five times the test dates does not give acceptance power, and power is not monotone in history

**Outcome: Did not work.** More history makes the judgement stricter on the null without steadily finding the cause; find why skill does not grow with history before changing p2.

- Tried: Judged the real factor in 80-quarter worlds (200 issuers, b {2, 0}, seeds 100-139) at quarters 28, 44, 60 and 76 (12 to 60 test dates), with a rule fixed first: smallest q with factor >= 38 / 40 and decoys and b = 0 specs <= 5%.
- Result: None qualifies. Factor passes 17, 11, 14, 26 / 40; decoys fall from 2.5% to 0% and b = 0 specs from 2.5% to 0%.
- Evidence: `scripts/flywheel_history_power.py`, `docs/journal.md`

### F71 · 20261121T2334 · flywheel — Skill holds with history; p2's bootstrap interval barely narrows and BH binds later

**Outcome: Caught before it mattered.** Not the world: p2's few-block bootstrap interval and its p-value resolution under BH limit power; the next step is an ADR on p2's skill test.

- Tried: Re-judged the F70 worlds at b = 2 (seeds 100-139, quarters 28 to 76) keeping the change spec's skill, interval and p-values beside an in-sample ceiling, with a rule fixed first: skill erodes, width does not shrink, or noise.
- Result: Rule: width does not shrink. Median skill 0.0038 to 0.0066 and ceiling 0.006-0.007 hold, but the median 95% width only falls 0.0112 to 0.0090 (0.80 x) while the cross-seed spread falls 0.41 x. BH (raw p needs about 0.002) binds in 0, 9, 13, 6 failures at q28 to q76.
- Evidence: `scripts/flywheel_skill_by_quarter.py`, `docs/journal.md`

### F72 · 20261121T2349 · flywheel — No cause strength up to b = 6 gives 38 / 40; stop tuning and restate the bar

**Outcome: Did not work.** A 40-quarter demo world cannot give 95% power through a strict 22-spec test; the bar, a convention, asks too much of a demonstration.

- Tried: Raised the mock world's cause strength b in {4, 5, 6} (intercept re-solved for 5% annual downgrades), seeds 100-139, quarter 28, 200 issuers, rule fixed first: smallest b with factor >= 38 / 40 and decoys <= 5%.
- Result: None qualifies: factor 23, 26, 31 / 40; decoys 2.6%, 1.6%, 1.9%.
- Evidence: `scripts/flywheel_choose_b.py`, `docs/journal.md`

### F73 · 20261122T0010 · flywheel — The walking skeleton passes acceptance on seeds 0-19 (system v1.0.0)

**Outcome: Worked.** The loop closes on a world with a visible answer: finds the cause, rejects decoys and the null world, learns each outcome when it is known. (Overstated per family; see F77.)

- Tried: Revised the world to b = 6 and set a demonstration bar before the run (ADR-0029): factor >= 13 / 20, noise specs <= 5%, b = 0 world <= 5%, traces at t+4 and none at t+3; ran acceptance once.
- Result: Passed: factor 15 / 20, decoys 3.0%, b = 0 world 2.3%, traces 3,844 / 3,844 at t+4, none early.
- Evidence: `flywheel/run.py`, `docs/decisions/0029-flywheel-demo-acceptance-bar.md`, `docs/journal.md`

### F74 · 20261122T0627 · flywheel — The claude -p Idea agent finds the cause but its decoys pass 5.7%, just over the bar

**Outcome: Did not work.** A smaller family makes BH less strict for every member, so the decoys pass more often; 8 of 140 is within noise of 5% but the bar was fixed first, so it fails.

- Tried: Replaced the scripted Idea agent with one claude -p call (ADR-0030: field names and one line each, no world data, at least 2 negative controls); it proposed 9 specs (net_leverage level and change, 4 exploratory decoy specs, 3 controls). Ran the unchanged ADR-0029 bar once on seeds 0-19 and the b = 0 world.
- Result: Failed on one condition: decoys 8 / 140 = 5.7% (bar 5%). Factor 17 / 20 (scripted agent: 15), b = 0 world 5 / 180 = 2.8%, traces 4,247 / 4,247 at t+4, none early. A reproduction (identical) breaks the 8 down: 6 from the agent's exploratory hypotheses (field_01 and field_02 change, 3 each) and 2 from a control (field_10 change); all on the change transform (8 / 80 change-decoy trials, 0 / 60 level).
- Evidence: `flywheel/idea.py`, `docs/decisions/0030-flywheel-llm-idea-agent.md`, `docs/journal.md`

### F75 · 20261122T0656 · p5 — p5 minimum run: 30 LLM hypotheses, all parsed, all REJECT, as pre-registered

**Outcome: Worked.** The loop runs end to end without inflating itself; on this panel costs and turnover decide before any factor does, as in p1.

- Tried: One claude -p call proposed 30 credit-factor expressions over p1's bond-plan fields; all registered in one closed p2 family before parsing; p1 Q5 - Q1 backtest at 30 bp on real bond excess returns, discovery 2011-08 to 2021-12; one critic call without rationales (ADR-0031, pre-registered in d4a7256).
- Result: E1 held: 30 proposed = 0 not parsed + 0 crashed + 30 evaluated, equal to the ledger. E2 held: 30 REJECT, survivorship among the reasons in all 30; DSR at most 1e-9, family PBO 0.53; 11 of 30 had a positive gross Sharpe (best 0.46, -delta(leverage, 6)) but only 1 a positive net Sharpe (0.07, 95% interval -0.54 to 0.67). E3 held: a warm rerun gave identical outputs and no new ledger entries. No hypothesis reached the holdout.
- Evidence: `p5_autonomous_research/run.py`, `docs/decisions/0031-p5-minimum-run.md`, `reports/p5/p5_5f2ba578fb/funnel.json`, `docs/journal.md`

### F76 · 20261122T0757 · site — Capability history: release snapshots from tags and a logged end-to-end run

**Outcome: Worked.** Growth in volume is easy to show and easy to oversell; the page puts ideas passed next to ideas judged, and a rerun that changes only provenance counts as a clean reproduction.

- Tried: Counted each release tag's committed files with git (modules with a reproduce command, referee trials and verdicts, test functions, findings, decisions) and logged the first end-to-end run of every reproduce command plus the tests (ADR-0032); a Progress page shows both.
- Result: v0.1.0 to v1.0.0: modules 0 to 7, ideas judged 0 to 56 (2 passed), test functions 5 to 278, findings 0 to 75, decisions 0 to 31. The run at 535b542: all six offline commands and the site export exited 0, 352 tests passed, 5.6 minutes; 71 report files rewritten with no verdict or metric changed, only provenance fields.
- Evidence: `site_export/capability.py`, `docs/decisions/0032-capability-history.md`, `reports/capability/releases.json`, `reports/capability/runs.jsonl`, `docs/journal.md`

### F77 · 20261122T0846 · flywheel — The referee's signal test passes a no-cause world in 34% of families; F68 and F73 overstated

**Outcome: Caught before it mattered.** A null rate must be counted in the unit the test controls: 2% per spec looked sound, 34% per family is not; a bootstrap over 3 blocks cannot support a p-value of 0.001.

- Tried: After v1.0.0, an independent review ran the unchanged Explore judgement (quarter 28, 22 specs, Benjamini-Hochberg at q = 0.10) on 304 seeds never used before (200-503), in the b = 0 and the b = 6 world. Nothing was tuned; the check script is not committed.
- Result: b = 0: 102 / 304 seeds pass at least one spec (34%, 95% interval 28-39%) against at most 10%; per spec 2.0%, which is why the per-spec acceptance bar passed. Raw p-values are calibrated at 0.05 (3.96%) but not in the tail (1.8% at or below 0.0045, nominal 0.45%). b = 6: factor found in 70% of seeds; decoys are 147 / 387 passes (38%). Cause: the block bootstrap resamples only 3 or 4 blocks and its percentile p-value reaches 0.001. Also, no stage reads what Learn writes.
- Evidence: `p2_research_validation/stats.py`, `flywheel/explore.py`, `flywheel/run.py`, `docs/decisions/0029-flywheel-demo-acceptance-bar.md`, `docs/journal.md`

### F78 · 20261122T0944 · p2 — A t-test on block means misses its decoy limit by two passes; the sign-flip test replaces it

**Outcome: Did not work.** A rule fixed before the run is followed even when the miss is two events; and both honest tests say the same thing: three or four time blocks cannot support a discovery in a family of 22.

- Tried: ADR-0033 option 3: Student's t on per-block mean loss differences (B - 1 degrees of freedom), time test alone, on development seeds 200-503 with the unchanged flywheel Explore at quarter 28 (3 or 4 blocks). Conditions fixed before the run: at most 10% of b = 0 seeds with any pass, decoys at most 10% of passes at b = 6.
- Result: b = 0: 2 / 304 seeds pass a spec (0.7%), met. b = 6: 19 passes, 2 decoys = 10.5%, not met; the factor's change spec passes in 5.3% of seeds, against 68% under the old bootstrap. By the fixed rule the fallback, a sign-flip test, replaces it: on the same seeds nothing passes in any world, because 3 or 4 blocks cannot give a p-value below 1/8.
- Evidence: `reports/p2_calibration/option3_t_test_development.json`, `reports/p2_calibration/signflip_stage1_development.json`, `p2_research_validation/stats.py`, `scripts/flywheel_referee_null.py`, `docs/decisions/0033-p2-signal-test-few-blocks-and-issuers.md`

### F79 · 20261122T1016 · p2 — The sign-flip and issuer tests hold on unused seeds; p3 keeps one PASS and the flywheel can pass nothing

**Outcome: Mixed.** An exact test is honest by construction and needs no simulation sweep to show it: below 6 time blocks nothing can pass, so a 40-quarter mock world cannot make a discovery and p3's one PASS is the result that counts.

- Tried: ADR-0033 confirmation, once per stage, on seeds 1000-1303: the sign-flip test over time blocks alone, then with the issuer-clustered t-test, in a no-cause world, the planted-cause world and a no-cause world with a persistent issuer effect. Then p3's two trials judged again once on the same predictions.
- Result: 0 of 304 seeds pass any spec in every world; the issuer test alone is at or below 0.05 in 0.36% of specs under the issuer effect. Power for the planted factor is 0: 3 or 4 blocks cannot give p below 1/8. p3 (20 blocks, 870 issuers): gradient boosting stays PASS (p 0.0001, was 0.001); the logistic model becomes REJECT (p 0.042 clustered by issuer, was 0.025). The seven sweeps cost about 45 minutes and mostly confirmed arithmetic.
- Evidence: `reports/p2_calibration/signflip_stage1_confirmation.json`, `reports/p2_calibration/signflip_stage2_confirmation.json`, `reports/p3/validation/p3_events_v1.logit.json`, `reports/p3/validation/p3_events_v1.gbm.json`, `scripts/flywheel_referee_null.py`, `docs/decisions/0033-p2-signal-test-few-blocks-and-issuers.md`

### F80 · 20261122T1039 · flywheel — The flywheel with its own judge and an 80-quarter run passes acceptance: factor 19 / 20, no false pass

**Outcome: Worked.** The planted cause was never too weak, the world was too short: evidence is counted in time blocks, and 13 or 14 blocks support what 3 could not. A prototype that carries only what it uses is tested in seconds.

- Tried: ADR-0034: the flywheel imports nothing else from the repository; its judge is a sign-flip test over time blocks plus a t-test clustered by issuer, with Benjamini-Hochberg across the closed family of 22. The run's world is 80 quarters with the first turn at quarter 68 (13 or 14 blocks). Bar fixed before the run and counted per family; seeds 0-19 run once.
- Result: Factor found in 19 / 20 seeds (needs 13); decoys 0 of 19 passes (needs at most 10%); no-cause world 0 of 20 seeds with a pass (needs at most 2); traces 5,071 / 5,071 on time. Development seeds 200-219 gave the same picture. Acceptance takes 34 s; the flywheel's 85 tests take 20 s.
- Evidence: `docs/decisions/0034-flywheel-stands-alone.md`, `flywheel/judge.py`, `flywheel/run.py`, `tests/flywheel/test_judge.py`, `docs/design/08_flywheel_prototype.md`

### F81 · 20261122T1103 · flywheel — The LLM Idea agent passes acceptance under the flywheel's own judge: factor 20 / 20, no false pass

**Outcome: Worked.** A smaller, reasoned family passes more easily than 22 blind specs, but the field name gives the cause away: the agent has shown it can propose, not that it can discover.

- Tried: Step 4's acceptance run repeated once on seeds 0-19 with the ADR-0034 judge and bar, nothing tuned: the `claude -p` Idea agent proposes 9 specs once per run (cached), each seed's family is judged whole.
- Result: Factor found in 20 / 20 seeds (needs 13); decoys 0% of passes (needs at most 10%); no-cause world 0 of 20 seeds with a pass (needs at most 2); traces 5,192 / 5,192 on time. The run takes 25 s. Under the old referee and per-trial bar the same step failed at 5.7% decoys against 5% (F74).
- Evidence: `flywheel/run.py`, `flywheel/idea.py`, `docs/decisions/0034-flywheel-stands-alone.md`, `docs/design/08_flywheel_prototype.md`

### F82 · 20261122T1118 · flywheel — Acting on the scores pays after costs in 17 of 20 worlds, and costs take 72% of the gross

**Outcome: Worked.** A forecast is worth what its decision earns after the cost of the change: the ranking is real, and a one-threshold rule hands most of it back in trading.

- Tried: ADR-0035: Learn settles a fully invested book each quarter (active return = book minus equal weight), Invest charges 25 bp on both legs of a trade. Condition fixed before the run: active return after costs above zero in at least 13 of 20 seeds. Seeds 0-19, run once, nothing tuned.
- Result: 17 / 20 seeds above zero (passed); median gross 0.37% of NAV over the run, median net 0.09%. Costs take 72% of the gross; the turnover rail binds on every turn in 10 seeds. One seed found no factor and did not trade, two traded and lost after costs. The other four acceptance conditions are unchanged.
- Evidence: `docs/decisions/0035-flywheel-active-return.md`, `flywheel/learn.py`, `flywheel/invest.py`, `flywheel/run.py`, `docs/design/08_flywheel_prototype.md`

### F83 · 20261122T1140 · flywheel — A stop rule on one turn's live scores suspends the true factor in 10 of 20 worlds

**Outcome: Did not work.** One decision date is one time block whatever the number of issuers: a rule that acts on it is a coin toss, and a 12-turn run never holds more than two. Count a rule's errors over every turn it acts in, not at the end.

- Tried: Learn stored each resolved score's loss difference against the event rate, Know summed them per spec as of t, Signal suspended a spec with at least 200 resolved scores and a mean not above zero. Bar fixed before the run: the planted factor suspended in at most 2 of 20 seeds. Seeds 0-19, run once.
- Result: The factor was suspended at some turn in 10 of 20 seeds, 8 of them at the first turn a record existed. Suspended specs came back as earlier scores resolved, against the design, so a counter reading only the last turn said 2. Acceptance still passed, with the active return above zero in 15 seeds against 17 without the rule. The code was withdrawn.
- Evidence: `docs/design/08_flywheel_prototype.md`, `docs/journal.md`, `flywheel/judge.py`

### F84 · 20261122T1158 · flywheel — Entering only above the break-even of a round trip halves the share of return lost to costs

**Outcome: Worked.** A trading threshold is a statement about costs: for a position held over the forecast's horizon, compute it as base rate + round-trip cost / loss avoided, and hold until the name is no riskier than average.

- Tried: Invest's single threshold (0.10, a convention) replaced by two derived from costs: a round trip costs 4 x 25 bp = 1% of the position and a downgrade avoided saves 8%, so enter above base rate + 12.5 points = 0.175; holding is free, so restore only below the 5% base rate. Fixed before the run: acceptance passes and the median net active return exceeds 0.09%. Seeds 0-19, run once, no search.
- Result: Active return after costs above zero in 19 / 20 seeds (17 before); median net 0.14% of NAV (0.09%), median gross 0.23% (0.37%); costs take 35% of the gross (72%); 644 decisions, 385 of them old enough to leave a trace against 5,071 before; the turnover rail never binds. The other four acceptance conditions hold. 130 of 387 underweights are still open at the end and their way back is not charged: with it, costs take 41%, the median net is 0.13% and the count is 18 / 20. The base rate and the loss are the mock world's parameters, given to Invest as assumptions.
- Evidence: `flywheel/invest.py`, `tests/flywheel/test_skeleton.py`, `docs/design/08_flywheel_prototype.md`, `docs/journal.md`

### F85 · 20261122T1216 · flywheel — At 10 bp the entry falls to 0.10 by the same formula and the net active return rises to 0.33%

**Outcome: Worked.** A threshold written as a formula of the cost moves when the cost does; the higher return is the assumption's, not the rule's.

- Tried: Trading cost lowered from 25 bp to 10 bp per leg by the owner's choice (a convention of the mock world). The entry follows: 0.05 + 4 x 10 bp / 8% = 0.10. Fixed before the run: the five acceptance conditions hold. Seeds 0-19, run once.
- Result: Passed: active return after costs above zero in 19 / 20 seeds; median gross 0.42% of NAV, median net 0.33%; costs take 25% of the gross (30% with the way back of the 1,100 names still underweight); 6,243 decisions against 644; the turnover rail binds on 165 of 240 turns.
- Evidence: `flywheel/invest.py`, `docs/design/08_flywheel_prototype.md`, `docs/journal.md`

### F86 · 20261122T1229 · flywheel — Counted in blocks of one horizon, the live record stops a dead signal in 19 of 20 worlds and a live one in 1

**Outcome: Worked.** The rule that failed on single scores works on blocks: count live evidence in the judge's unit, and test a stop rule in two worlds, one for each kind of error.

- Tried: ADR-0036: Learn stores each resolved score's loss difference, Know gathers them into blocks of 4 decision dates, Signal suspends a spec after 3 consecutive blocks at or below zero. Run lengthened to 112 quarters (44 turns); a third world whose cause stops at the first turn. The 3 set on development seeds 100-119; bars fixed before the run: at most 2 false stops, at least 13 real stops in 20. Seeds 0-19, run once.
- Result: Passed: the factor was suspended in 1 / 20 seeds of the world and in 19 / 20 where the cause stops (the other seed found no factor), 15 of them at turn 15, the earliest possible. The five earlier acceptance conditions hold. On development seeds a block was at or below zero 7% of the time with the cause and 87% without.
- Evidence: `docs/decisions/0036-flywheel-live-record-suspension.md`, `flywheel/signals.py`, `flywheel/know.py`, `flywheel/learn.py`, `docs/design/08_flywheel_prototype.md`

### F87 · 20261122T1414 · flywheel — Suspending a dead signal halves the loss, 0.41% to 0.19% of NAV, and the saving is trading cost

**Outcome: Worked.** A model refitted on a dead cause keeps trading: its scores still cross the entry line. A stop rule earns its place by the costs it ends, so measure it against the same world with the rule off.

- Tried: The world whose cause stops at the first turn, run with the suspension rule and with it switched off (--no-suspend), seeds 0-19, paired. Fixed before the run: the rule saves money if the net active return is higher with it in at least 13 of 20 seeds. Run once, nothing tuned.
- Result: Higher with the rule in 18 / 20 seeds (one seed found no factor and is equal; one is lower by 0.01% of NAV by chance). Median net -0.19% with the rule, -0.41% without; median costs 0.17% against 0.34%; median gross -0.02% against -0.05%; median decisions 652 against 987.
- Evidence: `flywheel/run.py`, `docs/design/08_flywheel_prototype.md`, `docs/journal.md`

### F88 · 20261122T1605 · flywheel — Reordering the stages (Forge before Studio) reproduces v1.4.0 in every output

**Outcome: Worked.** Move responsibilities before adding ideas, and demand identical output: a refactor that must reproduce every number has only one way to be right.

- Tried: ADR-0037 step 1. The Signal Forge became independent (recipes, history, score for any recipe, no verdict); the Studio calls it for each spec's forecast history and took over the live check that withdraws a spec after 3 blocks at or below zero. No method changed. Fixed before the run: the seven acceptance conditions give the same numbers as v1.4.0. Seeds 0-19, three worlds, run once on the code before the change and once after.
- Result: acceptance.json and the per-seed summaries of the three worlds are byte-identical; the 60 ledgers are identical apart from timestamps. Factor 19 / 20, no decoy pass, no-cause world 0 / 20, traces 49,726 / 49,726, active return after costs above zero in 19 / 20, factor suspended in 1 / 20 and in 19 / 20 where the cause stops. A test caught one defect on the way: an empty live record was read as no record.
- Evidence: `docs/decisions/0037-flywheel-pm-forge-studio-redesign.md`, `flywheel/signals.py`, `flywheel/explore.py`, `flywheel/run.py`, `tests/flywheel/test_skeleton.py`

### F89 · 20261122T1648 · flywheel — A PM skill on a market event could not pass as first designed: five formulations failed on development seeds

**Outcome: Did not work.** A world of ten downgrades a year cannot carry two diffuse causes; and a rule must be compared with the same cases when it did not fire, or membership of a group passes for skill.

- Tried: ADR-0037 step 2, before any acceptance run, on development seeds 100-119 in a quarterly simulation outside the package. (1) Theme shocks multiply the leverage odds for a year, total downgrades kept at 5% a year, every issuer in one of three themes; a skill scored as a 0/1 feature on all issuers against the rate of all issuers. (2) Scored on the theme's issuers only. (3) Scored only on rows where it fired. (4) The effect on top of the leverage cause, the reference the same issuers when the skill did not fire. (5) The same with 10 or 20 issuers a theme hit harder.
- Result: True skill approved in 0-2, 2-6, 0-2, 5-7 and 4-11 of 20 seeds (bar: 13). In (1) the skill on the decoy theme was approved in up to 9 of 20: its issuers are downgraded less than average, so flagging them beats the rate of all issuers. The contrast between fired and not-fired rows was 4 points where 8 were needed, and blocks of dates at the edge of a shock counted against a true skill. The simulation script was scratch work, changed with each formulation, and was not kept.
- Evidence: `docs/decisions/0038-flywheel-pm-skills-and-event-cause.md`, `docs/design/08_flywheel_prototype.md`

### F90 · 20261122T1648 · flywheel — The PM's true skill is approved in 18 of 20 markets and the decoy skill in none; no insight reads ahead

**Outcome: Worked.** What a PM knows can go through the same examiner as a signal: file it as data, test it where it speaks, trade it only after a verdict, and grade it afterwards.

- Tried: ADR-0038. The event cause on top of the leverage cause: 10 issuers a theme, each downgraded with probability 0.3 in the fourth quarter after a shock on a real theme. A scripted PM provides three skills, ten links and three views; the Knowledge Engine digests them, fires insights with evidence paths, and the Studio judges each skill only where it fires, against the same issuers when it did not. Parameters set on development seeds 100-119 (true skill 18 / 20, decoy 0). Nine conditions fixed before the run; seeds 0-19 run twice, the second time after a review of the first found the judge could pass a skill that was reliably wrong about the direction and the forecast was corrected.
- Result: All nine conditions hold. True skill approved in 18 / 20 (needs at least 13), decoy skill in 0 (at most 2), no skill approved in the no-cause world; 16,342 insights, no record on any path published after its insight. Factor 18 / 20, no decoy spec, traces 60,194 / 60,194, active return after costs above zero in 19 / 20 (median 2.32% of NAV; costs 16% of the gross), factor suspended in 0 / 20 and in 18 / 20 where the cause stops. Live, 38% of the true skill's 7,540 graded insights were followed by a downgrade against 4% of the decoy skill's 3,590. The narrowed skill passed in 10 / 20. Downgrades are 6.9% a year, not 5%. Both runs give the same verdict in every count. A review's null simulation on 400 fresh worlds: the judge alone passed 2.4-3.3% of skills with no effect, nearly all in the wrong direction; the approval rule 0.2%. Limits: the skill alone can meet the active-return condition, and the Forge's leverage scores are biased upward by the event downgrades. One defect surfaced on development seeds: the scripted PM chose one issuer for two views and the store refused the second note.
- Evidence: `docs/decisions/0038-flywheel-pm-skills-and-event-cause.md`, `flywheel/know.py`, `flywheel/pm.py`, `flywheel/explore.py`, `flywheel/world.py`, `tests/flywheel/test_knowledge.py`

### F91 · 20261122T1830 · flywheel — The Forge's scores were not biased: Systematic Credit compared them with a constant from a 5% world

**Outcome: Caught before it mattered.** Before fixing a biased forecast, check what it is compared with: a fit reproduces its own base rate, and a constant threshold goes stale the day the base rate moves.

- Tried: ADR-0038 recorded the Forge's leverage scores as biased upward by event downgrades. Before changing anything, the planted recipe's scores at every turn on development seeds 100-105, in the world and in the same world without shocks: mean score, reference (the downgrade rate of the rows the fit used), share above the constant entry 0.10, share with an edge over the reference above 0.05.
- Result: Mean score 0.042 without shocks and 0.057 with them; the reference is 0.042 and 0.058: a logistic fit reproduces the rate of its rows, so the scores are right for an issuer of unknown theme. The constant entry let through 6.0% of scores without shocks and 10.0% with them; the edge let through 7.6% in both. The stale part was the trading rule's assumed 5%, not the forecast. The Forge was not changed; the measurement script was scratch work and was not kept.
- Evidence: `docs/decisions/0039-flywheel-edge-over-reference-and-attribution.md`, `flywheel/invest.py`, `flywheel/signals.py`

### F92 · 20261122T1830 · flywheel — Trading on the edge over the reference, with one account per source: the leverage signal's positions pay for themselves in 18 of 20 markets

**Outcome: Worked.** Split a book's return with an identity, not with reruns: weights times return in excess of the book sum exactly, and then each source has to pay its own way.

- Tried: ADR-0039. Systematic Credit enters when a score's probability exceeds its own reference by 4 x cost / loss (0.05) and restores below zero; each underweight names the specs and skills that opened it; Outcomes splits each quarter's active return by owned weight using the identity active return = sum of active weight x (name's return - book's return). Two conditions fixed before the run: the factor's own account above zero after costs in at least 13 of 20 seeds; accounts sum to the book in every seed and turn. Development seeds 100-119 first, then seeds 0-19, twice: a review of the first run found the accounts check never read the accounts (an account that overwrote its return would have passed), the check was tightened with no trading rule changed, and the run was repeated.
- Result: Eleven conditions hold on both sets. Seeds 0-19: the factor's account is above zero in 18 / 20 (every seed that found the factor); the largest gap between accounts and book is 1.4e-17 under the first check and 4.1e-16 under the tightened one; the two runs agree in every other number. Summed over the 20 seeds the leverage signal earned 0.290 of NAV before costs and paid 0.066 in costs, the PM's true skill 0.206 and 0.013, the narrowed skill 0.031 and 0.002. Median active return after costs 2.34% of NAV (2.32% before). The guess that higher scores explained the number of trades was wrong: 3,972 decisions a seed at the median against 3,978, costs unchanged, because the turnover cap binds in 89% of turns. Where the leverage cause stops the median number of decisions fell from 1,816 to 1,272. Limits: ownership by who opened the position is a convention; the accounts are not what the book would lose without a source, and no run has the signal alone in the book; a skill's position can be kept open by the signal's hold zone.
- Evidence: `docs/decisions/0039-flywheel-edge-over-reference-and-attribution.md`, `flywheel/learn.py`, `flywheel/invest.py`, `flywheel/run.py`, `tests/flywheel/test_skeleton.py`, `tests/flywheel/test_acceptance.py`

### F93 · 20261122T1915 · flywheel — The Forge reads a spread and a text, both public before the report: each gives an approved recipe in 19 and 20 of 20 markets, with no decoy

**Outcome: Worked.** Mock a new input by what makes it different from the old one (when it is known, how noisy it is) and give it a decoy that is independent by construction, not by hope.

- Tried: ADR-0040, step 3 of ADR-0037. The mock world gains a spread per issuer and quarter (100 bp x the quarter's leverage plus 36 bp of noise, not the true hazard) and a templated text whose share of unfavourable sentences follows the 4-quarter change in leverage with correlation 0.6, both public at the quarter end, 45 days before the financials. The Forge makes 27 recipes: 22 on financial fields, the spread's change, momentum and volatility, the text's tone and length, the text read by a fixed word list. Counted as decoys: the text's length (exact) and the spread's volatility (independent of the 4-quarter change to the decision date; a review measured a correlation of 0.008 with the label, against 0.19 for the spread's change, because the hazard is convex in later changes that share the window's last steps). The masked variant is an invariant checked on every text, not a second recipe. Noise derived once from how many of the next four quarters' drivers each feature shares, not searched. Condition fixed before the run: spread-change and tone recipes each approved in at least 13 of 20 seeds, no text changes its tone when masked. Development seeds 100-119 first, then seeds 0-19 once.
- Result: Twelve conditions hold on both sets with the first settings. Seeds 0-19: spread change approved in 19 / 20, tone in 20 / 20, momentum (weakly true, in no condition) in 19 / 20; 0 decoys among 77 approvals; 448,000 texts, none changes its tone when masked; no-cause world 0 / 20; leverage recipe 19 / 20 (18 in v1.7.0); active return after costs above zero in 20 / 20. Measured correlation with the cause: spread change 0.70, tone 0.59, volatility 0.009, length 0.004. Realized Brier: spread change 0.0528, leverage change 0.0530, momentum 0.0541, tone 0.0543. Limits: the masked check cannot fail for a word-count reader; no input reads the event cause; the tone recipe was withdrawn in 1 of 20 seeds of the world whose cause holds.
- Evidence: `docs/decisions/0040-flywheel-forge-reads-spreads-and-text.md`, `flywheel/world.py`, `flywheel/kernel.py`, `flywheel/signals.py`, `flywheel/run.py`, `tests/flywheel/test_forge_inputs.py`

### F94 · 20261122T1915 · flywheel — Three more approved signals on the same cause added nothing where one was already approved; the gain is two markets that had none

**Outcome: Mixed.** More signals on one cause is not more return: compare seed by seed before crediting a total, and count each extra signal as one more thing to switch off when the cause goes.

- Tried: The same run as F93, compared with v1.7.0 on the same seeds 0-19 (the new records come from their own random stream, so every other record of a seed is unchanged). In v1.7.0 the book traded one approved recipe (leverage change) and the PM's skills; in v1.8.0 it trades four recipes that read the same leverage cause (spread change, tone, leverage change, spread momentum) and the same skills, taking the largest edge per issuer under the same turnover cap.
- Result: Before costs the 20 seeds earn 0.554 of NAV against 0.527; costs 0.088 against 0.080; median after costs 2.35% against 2.34%. Split by seed: in the 18 seeds where the leverage recipe is approved in both versions, 0.502 before costs in both and costs 0.079 in both; the whole difference is seeds 0 and 1, where v1.7.0 approved no recipe (0.035 against 0.025, and 0.016 against 0). After costs the book is lower than in v1.7.0 in 6 of 20 seeds. Accounts before costs: the recipes together 0.371 (leverage change 0.085, spread change 0.136, tone 0.131, momentum 0.020) where the leverage recipe alone had 0.290; the true skill 0.159 where it had 0.206; each account is above zero after costs in every seed where it exists. Where the leverage cause stops, four signals have to be withdrawn: median after costs 0.79% against 1.00%, a median of 2,744 decisions a seed against 1,272, costs 0.061 against 0.049. A first draft of this finding credited the three signals with +5%; a review split it by seed. Not measured: a book with the new signals and without the leverage recipe; a combination of the signals into one probability.
- Evidence: `docs/decisions/0040-flywheel-forge-reads-spreads-and-text.md`, `docs/decisions/0039-flywheel-edge-over-reference-and-attribution.md`, `flywheel/invest.py`, `flywheel/run.py`

### F95 · 20261122T2026 · flywheel — The Studio as teams picked from a catalogue of agents: four teams register every trial in 60 of 60 runs, and a rule the Studio proposed itself is approved in 16 of 20 markets

**Outcome: Worked.** Make a team a list of names you can refuse before it runs, and make registration the Evaluator's job whatever the team is: then the trial count cannot depend on who was picked.

- Tried: ADR-0041, step 4 of ADR-0037. A hypothesis (signal or event) is the unit of work. Seven scripted agents are catalogue entries; a team is an ordered list of their names, refused before anything is registered unless it holds the Evaluator before the Reporter. Each agent acts once on a shared record of work; the Evaluator registers every hypothesis the team took up as one family, and one that no agent forecast ends as failed. Four teams a seed: Signal Search (27 recipes), Skill Audit (the PM's 3 skills), an Event Impact Study (one event hypothesis per theme with published exposures: one true, one decoy; an approved one fires insights and trades as a skill does) and a team the PM picked for one question (an answer, never traded; a picked team holding an agent that proposes hypotheses is refused, after a review found it could have traded a signal). Condition 13 fixed before the first run. Run on seeds 0-19 once, after the change of F96.
- Result: Thirteen conditions hold. Teams complete in 60 of 60 runs with 27, 3, 2 and 1 trials a seed; the true event hypothesis approved in 16 / 20, the decoy in 0, nothing in the no-cause world; the PM's question (true) answered yes in 19 / 20; the PM's true skill 20 / 20; factor 20 / 20, withdrawn although its cause holds in 2 seeds (the bar is 2); active return after costs above zero in 20 / 20. The Studio's rule has an account in 16 seeds, above zero in all, 0.055 of NAV before costs; it shares every position with the PM's skill, so that is not what it added. Limits: no agent is a language model; the picked team has the same members as Skill Audit; the world differs from v1.8.0's, so the book's return is not comparable.
- Evidence: `docs/decisions/0041-flywheel-studio-hypotheses-catalogue-teams.md`, `flywheel/teams.py`, `flywheel/explore.py`, `flywheel/run.py`, `tests/flywheel/test_studio_teams.py`

### F96 · 20261122T2026 · flywheel — An event hypothesis on one theme of 10 issuers failed the bar on development seeds (11 of 20) with a large measured effect; one world parameter was changed

**Outcome: Did not work.** An event rule is tested by the number of events, not the number of rows: a large effect on ten names and eight shocks is still eight noisy observations.

- Tried: The Event Impact Study's hypothesis on the real published theme, on development seeds 100-119 in the world of v1.8.0: 10 exposed issuers, a shock in a quarter with probability 0.15, each exposed issuer downgraded a year later with probability 0.3. Bar fixed before the run: approved in at least 13 of 20.
- Result: Approved in 11 / 20. In the 9 seeds that turned it down the downgrade rate was 33% to 46% where the rule fired against 3% to 9% where it did not, with p-values of 0.05 to 0.64. The PM's skill on two themes together, with twice the shocks, was approved in 18 / 20 on the same seeds. Cause: a shock that hits 2 or fewer of 10 issuers (probability 0.38 at 0.3) scores worse than the reference, and one theme has about 8 shocks in the tested span, so the sign-flip test over yearly blocks often cannot reach 0.025. Stated before any run on seeds 0-19. Counted afterwards: 14.8% of yearly blocks with a firing counted against the hypothesis; two of the nine seeds had 5 or fewer such blocks and could not pass; in one the issuer test on 10 clusters was the one that failed. The owner chose one change, a rough estimate from that count made once and not searched: hazard 0.5 (probability 0.055, blocks against 5.9%). The same seeds then give 17 / 20, and seeds 0-19 give 16 / 20; there the four seeds that turned it down fired at 50% to 55% against 2% to 7%. One tuning trial, counted. Not built: a test that counts events instead of yearly blocks.
- Evidence: `docs/decisions/0041-flywheel-studio-hypotheses-catalogue-teams.md`, `flywheel/world.py`, `flywheel/run.py`, `tests/flywheel/test_world_and_store.py`

### F97 · 20261122T2150 · flywheel — A cap of 2.5% of the book on one theme's active weight is never breached in the 40 runs that hold anything and halves the book's return

**Outcome: Mixed.** A concentration limit costs return wherever the concentrated bet was the good one; in a world where a wrong bet loses nothing the run can price the limit but cannot show what it buys.

- Tried: ADR-0042, step 5b of ADR-0037. Systematic Credit's risk model scales each theme's target weights by one factor so their sum is at most 2.5% of the book (half a turn's turnover; set before any run, one value, not searched); issuers linked to no theme have no group cap. Condition 14 fixed before the run: no theme above the cap at any turn of any run, read from the book Outcomes builds from the decisions' sizes, and the cap binds in at least one seed. Development seeds 100-119 first, then seeds 0-19 once, against v1.9.0 on the same world and seeds.
- Result: Fourteen conditions hold. Largest theme weight 2.5% over the 40 runs that hold anything (the no-cause world approves nothing and holds nothing); the limit scaled a target in 89% of turns of the world, in all 20 seeds. Before costs the 20 seeds earn 0.403 of NAV against 0.780, costs 0.088 in both, median after costs 1.67% against 3.43%, above zero in 20 / 20. By source before costs: PM's skill 0.097 against 0.254, event-energy 0.020 against 0.055, spread change 0.101 against 0.157, tone 0.089 against 0.146, leverage change 0.068 against 0.100. Decisions rose from 74,380 to 76,880. Development seeds: 0.404 against 0.723.
- Evidence: `docs/decisions/0042-flywheel-systematic-credit-seven-parts-theme-cap.md`, `flywheel/invest.py`, `flywheel/know.py`, `flywheel/run.py`, `tests/flywheel/test_risk_model.py`

### F98 · 20261126T2138 · flywheel — Split into a core and four rings, the loop reproduces v1.10.0 with all rings on; alone, the leverage signal is approved in 16 of 20 seeds, not 20

**Outcome: Worked.** A procedure that controls the share of false discoveries passes a true signal more easily when the family holds other true signals, so a part judged alone can look weaker than the same part judged in company; run the core alone to see what it does by itself.

- Tried: ADR-0043. One loop with switches: the core (store cut at t, 22 recipes on the financial fields, the judge, the book with its position and turnover limits and costs, one account per source, the live check) runs by default with nine conditions (eight of the fourteen and, after a review, the trial count taken out of the thirteenth); the rings inputs, pm, events and theme-cap run only when named and add their own conditions. Bars unchanged, nothing tuned. All rings on seeds 0-19 as a regression against the accepted v1.10.0 run; the core on development seeds 100-119, then on seeds 0-19 (both configurations run a second time after a review's changes, with equal results).
- Result: All rings: equal to v1.10.0 in the verdict and in every field of the 60 run summaries. Core, seeds 0-19: nine of nine conditions; factor 16 / 20 against 20 / 20 with all rings, no decoy among 16 approvals, no-cause world 0, outcomes 40,521 of 40,521 on time and none early, above zero after costs in 16, false withdrawals 2 (the bar), withdrawn where the cause stops in 16; book before costs 0.276 against 0.403, median after costs 1.22% against 1.67%, median where the cause stops -0.15% against 0.60%. The leverage signal's p-value is the same in both runs (the mechanism was stated in ADR-0040 for one seed; here it is four): alone among 22 it must reach 0.10 / 22 = 0.0045; fourth among 27 (seeds 0, 1, 12) it must reach 0.0148 and second (seed 5) 0.0074; those four seeds (p from 0.0057 to 0.0142) pass only in company. In the core the same 16 seeds find the factor, end above zero and withdraw it where the cause stops, so three of the nine conditions are one fact. Development seeds: factor 17 / 20.
- Evidence: `docs/decisions/0043-flywheel-core-and-rings.md`, `docs/decisions/0040-flywheel-forge-reads-spreads-and-text.md`, `docs/design/flywheel/reports/v1.11.0.md`, `flywheel/run.py`, `tests/flywheel/test_rings.py`, `tests/flywheel/test_acceptance.py`

### F99 · 20261127T1302 · flywheel — In a PM's units the core is a very small book with an information ratio of 1.42 (1.11 from yearly sums) whose turnover limit scales the trades in 86% of turns

**Outcome: Mixed.** Pass-or-fail conditions say a process can be trusted; the units of the person who runs the book show what it is doing, here a trading limit cut in most turns. A ratio annualised by a square-root rule is a claim about independence: check it against yearly sums.

- Tried: ADR-0044. A scorecard computed from each run's turn log: active return and tracking error a year (4 summed quarters, sqrt(4) deviations), information ratio, maximum drawdown of the cumulative active return, turnover, cost share. Measured, not judged: no condition and no bar. Predicted before the run: an information ratio too high to believe, a drawdown near zero, a very small tracking error. Core, development seeds 100-119 first, then seeds 0-19; both repeated unchanged after a review added the per-turn `turnover_scaled`, with equal results.
- Result: The verdict and 60 run summaries equal v1.11.0 apart from the new keys. Seeds 0-19, cause holds: active return 0.111% a year, tracking error 0.078%, information ratio 1.42 (0.78 to 1.82, above 1 in 14 of the 16 seeds with a book; standard error per seed about 0.34), largest drawdown 0.143%, turnover 19.7% a year against a limit of 20%, which scaled the trades in 608 of 704 turns, cost share 25%. The quarterly returns have a lag-1 autocorrelation of 0.20, and from yearly sums the ratio is 1.11. Cause stops: -0.014% a year (-0.155% over 11 years), ratio -0.54, median drawdown 0.171%, which is mostly the total loss restated. Development seeds: ratio 1.59 (0.26 to 2.43; 1.46 from yearly sums), tracking error 0.076%. The return, tracking error and drawdown are medians of 20 seeds, four of them flat at zero. The prediction held for size and failed for the ratio. A review corrected four claims of the first draft; whether a looser turnover limit would earn more was not run.
- Evidence: `docs/decisions/0044-flywheel-pm-scorecard.md`, `docs/design/flywheel/reports/v1.12.0.md`, `flywheel/learn.py`, `flywheel/run.py`, `tests/flywheel/test_scorecard.py`

### F100 · 20261207T2115 · context — Pasted text becomes a dated knowledge graph on Graphiti and FalkorDB; the date filter and the limits hold under test, the models are not yet measured

**Outcome: Mixed.** Time belongs to the text, not the fact: filter by when a statement was published, and make every field shown (totals, sources, end dates, summaries) obey the same date, or it leaks what came later.

- Tried: ADR-0045. A separate package: Graphiti with Claude Haiku for extraction and OpenRouter embeddings, FalkorDB Lite locally and FalkorDB Cloud when deployed, a FastAPI service with a passcode and daily limits, and a Sigma.js page on the institute site. A fact is known as of t when a text stating it was published by t.
- Result: 20 tests pass on a real FalkorDB Lite file with a fake in place of the models; the page draws an invented 11-entity, 16-fact graph and its 6-fact state as of an earlier date. Two reviews found six faults, all fixed: a background index build on every read, a dated search crowded out by later facts, unlimited searches, totals that ignored the date, a deployed service missing its database client, and a dated view that still showed later sources, end dates and summaries. Not yet run with the real models or deployed.
- Evidence: `docs/decisions/0045-context-layer-prototype.md`, `docs/design/09_context_layer.md`, `context_layer/context_layer/store.py`, `context_layer/tests/test_store.py`, `context_layer/tests/test_app.py`

### F101 · 20261207T2129 · context — A dated neighbour request could name a later entity, and concurrent searches could swap their result counts

**Outcome: Caught before it mattered.** A library's convenience call can keep state in module-level objects; in a server that answers requests concurrently, pass your own copy.

- Tried: After the third review of ADR-0045: neighbours as of a date return the entity only through a fact known by then; search uses Graphiti's search_ with a private copy of the RRF recipe instead of search, which sets the limit on the shared recipe before awaiting.
- Result: Two tests: a June entity is absent from an April neighbour request and present without a date; a dated and an undated search ask for 100 and 20 results and leave the shared recipe at its shipped limit of 10. 22 tests pass.
- Evidence: `context_layer/context_layer/store.py`, `context_layer/tests/test_store.py`, `docs/design/09_context_layer.md`

### F102 · 20261207T2340 · context — Which text ended a fact can be inferred from Graphiti's system times, and a dated view shows the end only once that text was published

**Outcome: Worked.** When a library records that something changed but not why, its own timestamps can name the cause, as long as the order of events it saw matches the order they happened.

- Tried: Graphiti stamps a fact's expired_at while it ingests the contradicting text but does not record which text. The store takes the last episode whose created_at is at or before expired_at as the ender, shows the end as of a date only if the ender was published by then, and builds a per-day timeline (texts, entities first named, facts first stated, facts ended) from the same rule. The simulator sets both stamps to the ending text's publication time.
- Result: Two tests: a fact ended by a June text is live and has no end as of April, and names the June text as its ender without a date; the timeline counts a March day (1 text, 3 entities, 2 facts) and a June day (1, 1, 2, 1 ended). On the simulated market the page's totals equal the store's at every date (481 texts, 622 entities, 1,858 facts, 181 ended), and 'R1 rates C1 BBB-' is shown ended by 'R1 downgrades C1'. Holds only if texts are added in publication order.
- Evidence: `context_layer/context_layer/store.py`, `context_layer/tests/test_store.py`, `docs/design/09_context_layer.md`

### F103 · 20261207T2340 · context — Search near an issuer: ordering the matches by closeness beat Graphiti's node-distance reranker and breadth-first search

**Outcome: Mixed.** Rank by relevance first and add nearness as an ordering of the relevant, and make every input to the ordering obey the as-of date, not only the results.

- Tried: A search with an entity selected. Graphiti's node-distance reranker; Graphiti's breadth-first search from the entity; and the matches of the ordinary hybrid search (a pool of 100) ordered in three groups (on the entity, on a neighbour, the rest), each in fused rank.
- Result: The node-distance reranker scores a fact by its source node only, so facts pointing at the issuer ('R1 rates C1') ranked as far. Breadth-first search brought in near facts that did not answer ('C1 is an energy company'). Closeness ordering put C1's own downgrade first for 'why was it downgraded' near C1. A review then found that the neighbours were taken from all time, so a link stated after the date reordered a dated search; neighbours are now known by the date, with a test that fails without it.
- Evidence: `context_layer/context_layer/store.py`, `context_layer/tests/test_store.py`, `docs/design/09_context_layer.md`

### F104 · 20261207T2340 · context — A simulated bond market built by rules fills the graph at scale with no model calls

**Outcome: Worked.** To show a graph interface at scale, generate the data by rules with the same shapes the real pipeline writes; it costs nothing and its planted causes give the reader something to find.

- Tried: simulate.py: a year of profiles and events for 100 companies (rating actions, new bonds, fund trades, management changes, acquisitions, lost contracts, covenant requests, distressed exchanges, missed coupons), some causing later ones, written straight into the store as Graphiti would; names say only what a thing is (C12, P40, F3, R1).
- Result: Seed 7: 481 texts, 622 entities, 1,858 facts, 181 ended, in about ten seconds, most of it one batch of embeddings (none with --no-embed). Three tests. The page drew it, played its year, and searched it; it showed a downgrade spreading to suppliers as planted.
- Evidence: `context_layer/context_layer/simulate.py`, `context_layer/tests/test_simulate.py`, `context_layer/README.md`

### F105 · 20261207T2345 · context — After a text was added, the page could fail to show it: a new thin entity was below the drawn top 300, and a fact it ended stayed drawn as live

**Outcome: Caught before it mattered.** A view that grows by merging must also update what it already holds; and a 'top N' view needs a path for what is new but not yet top.

- Tried: Reported as 'the graph needs a refresh to show new texts'. Reproduced with stubbed and live ingests: the reload worked on small graphs. Changed the add to redraw in place, merging the added text's own entities and facts; a review then found that a redraw never refreshed facts already drawn.
- Result: Three live ingests on a scratch graph: new entities and facts appeared without a reload, the canvas was not rebuilt, and the text opened in the inspector. A stubbed add that ended an existing fact drew it faint and labelled ended after the second fix.
- Evidence: `web/components/context/ContextLab.tsx`, `web/components/context/GraphCanvas.tsx`, `docs/design/09_context_layer.md`

### F106 · 20261208T0110 · context — Writing the simulated market in one query per kind failed on the hosted store's memory cap; parts of 200 rows worked

**Outcome: Caught before it mattered.** Bound the size of each write query, not only the total: a hosted tier can refuse one large query that a local store accepts.

- Tried: simulate.py into the hosted FalkorDB free tier: first as before, one bulk query per kind of row; then each kind in parts of 200 rows, in the same order.
- Result: One query per kind failed with the store's per-query memory error on 1,858 facts with vectors. In parts of 200 the write finished and the hosted graph held the same counts as the local one (481 texts, 622 entities, 1,858 facts, 181 ended); the three simulate tests still pass.
- Evidence: `context_layer/context_layer/simulate.py`

### F107 · 20261208T0117 · site — A grouped menu with a one-line note per page replaced three flat links

**Outcome: Worked.** A menu that names each page with a note lets the reader see where a page sits before opening it.

- Tried: Four menu items in the order a reader meets the work (Platform, Flywheel, Context Layer, Lab Notebook), each with a panel naming its pages and what each holds; the current item underlined and the current page marked; one sheet on a phone.
- Result: Every page of the site is one hover or tap from the header, where before the capability pages and the notebook's sections were reached only through index pages. Checked in a browser on desktop and at 390 px in both themes; the static build passes.
- Evidence: `web/components/Nav.tsx`, `web/app/globals.css`, `docs/design/07_site_and_reports.md`

### F108 · 20261208T0130 · context — A 3D view of the graph, loaded on request, shows its clusters; dimmed marks had to be see-through

**Outcome: Mixed.** In 3D, what is dimmed must also be see-through, or it hides what is lit; and keep 3D a second view, since depth costs the labels that reading needs.

- Tried: 3d-force-graph (three.js, d3-force in 3D) as a second view reading the same state as the 2D drawing; dimmed marks first in the solid border colour, then translucent; the camera fitted to the graph when the layout settles, then only when nothing is selected.
- Result: On the simulated market the clusters separated in depth and the timeline read as growth. Solid grey spheres in front hid the selected entity; translucent ones did not. The first fit pulled the camera away from a selection made during the layout; skipped when something is selected. three.js costs 416 KB compressed, fetched only when 3D is pressed.
- Evidence: `web/components/context/GraphCanvas3D.tsx`, `docs/decisions/0048-context-layer-3d-view.md`

### F109 · 20261208T0150 · site — Telling each idea once cut the home page from about 1,700 visible words to about 350 and each capability page to about 250

**Outcome: Worked.** For busy readers, tell each idea once, put the proof one click away and the full record two clicks away; shortening comes mostly from removing repetition, not from cutting evidence.

- Tried: A site for PMs and AI team leads: the loop told only on the home page, its evidence only on Evidence pages, each capability's long material collapsed under More detail, the record and the full detail in an appendix; three menu items instead of four with notes on every item.
- Result: Visible words: home 1,701 to 351; Knowledge Engine 1,682 to 245; Signal Forge 559 to 203; Agent Studio 867 to 243; Systematic Credit 1,158 to 210; prototype results 1,092 to about 460 of prose. No number changed and every page kept its address.
- Evidence: `web/app/page.tsx`, `web/app/capabilities/[id]/page.tsx`, `web/app/appendix/page.tsx`, `docs/decisions/0049-site-for-pm-readers.md`

### F110 · 20261208T0151 · context — Shapes for entity types, and names at a fixed screen size, made the 3D graph readable

**Outcome: Mixed.** Give a 3D graph depth cues for the marks but not for the words: names at a fixed screen size, outside the fog.

- Tried: Entity types by shape as well as colour in 2D, 3D and the legend; in 3D lit solids, names for the hubs and around a selection, fog for depth; names first drawn in world units with fog, then at one screen size without fog.
- Result: Types read without colour in both views. With fog and world-sized names, names vanished (blended into the background, about 7 px at the camera's distance); at one screen size and without fog they read at any zoom while fog still gave depth to the marks.
- Evidence: `web/components/context/GraphCanvas3D.tsx`, `web/components/context/shapes.ts`, `docs/decisions/0050-context-layer-entity-shapes.md`

### F111 · 20261208T0157 · site — Shortening pages for PMs dropped two limits and froze a pass claim; both restored and tied to data

**Outcome: Caught before it mattered.** When shortening, keep the limits next to the claims they qualify, and make every pass claim read the result it reports.

- Tried: A review of the rewrite for PMs, read against the rule that failures are reported.
- Result: The home page and the prototype results stated that the loop passes its tests as fixed text, and two limits had moved to the appendix. The claims now depend on the acceptance conditions and the two limits are back on the short page.
- Evidence: `web/app/page.tsx`, `web/app/flywheel/page.tsx`

### F112 · 20261208T1211 · context — A 3D view that turned by itself was hard to click; facts now light under the pointer and open on click

**Outcome: Worked.** Do not move what the reader must click; show what a click will hit before it lands.

- Tried: Stop the slow turn of the 3D view entirely; light the fact under the pointer, widen its hit distance from 2 to 5 world units, and open a clicked fact in the inspector as in 2D.
- Result: With the view still, a fact can be pointed at and clicked; the lit line shows which one the click will open, and the hover label says what it states and between whom.
- Evidence: `web/components/context/GraphCanvas3D.tsx`

### F113 · 20261208T1211 · site — Three tabs per capability page put the experiments one click away instead of inside a fold

**Outcome: Worked.** When a page answers three questions, name them as tabs; a fold hides what a reader does not know is there.

- Tried: Methodology, Experiments and Evaluation tabs on each capability page, one shown at a time and named in the URL hash, replacing one collapsed More detail; the long design lists folded inside Methodology.
- Result: Each page opens on Methodology; #experiments and #evaluation open their tabs from a link. No content was removed.
- Evidence: `web/components/CapTabs.tsx`, `web/app/capabilities/[id]/page.tsx`, `docs/decisions/0051-capability-pages-in-three-tabs.md`

### F114 · 20261208T1211 · site — One name for capability 1, with tooltips and kind tags, replaced four names for one concept

**Outcome: Worked.** Rename what readers see and keep what code and records use; explain a term where it is used, not on another page.

- Tried: Context Engine for the capability and the live graph (once Knowledge Engine, Context Layer, knowledge layer), its stores named fact graph and decision memory; code names, paths and committed records kept. Tooltips, coloured kind tags and a key that names are codes on the live page.
- Result: Reader-facing text uses one name; the package, the /context/ path and the capability id did not change, so no link broke.
- Evidence: `docs/decisions/0052-one-name-context-engine.md`, `web/components/context/controls.tsx`

### F115 · 20261208T1211 · site — A lessons page split by role, each takeaway tied to findings by id

**Outcome: Mixed.** Tie every takeaway to its findings and let the build check the ids; then check each summary claim against the counts it summarises.

- Tried: A page at /lessons/: the outcome counts of every finding, five lessons for everyone, then tabs for leadership, engineering and the AI team, five takeaways each with the findings behind them folded; an unknown id fails the build.
- Result: The build failed at once on a stale site.json (105 findings) and passed after make site. A draft claim that failures outnumbered successes was false (40 against 47) and was rewritten to more than a third.
- Evidence: `web/app/lessons/page.tsx`, `docs/decisions/0051-capability-pages-in-three-tabs.md`

### F116 · 20261209T0607 · site — Slides as a page of the site read every count from the data and print to a 21-page PDF

**Outcome: Worked.** Make a deck a page that reads the same data as the site, and print the PDF from it; check overflow by measuring, not by eye.

- Tried: Ten slides and a nine-slide technical appendix at /deck/, sizes in em of a font that follows the slide's width, a present mode, and a PDF printed by headless Chrome from the static export.
- Result: The PDF has 21 pages of 1280 x 720 px (about 1 MB), the last an important notice. A check of every slide's footer position found four slides whose content pushed the footer off the slide at the first text size; denser cards and shorter role lines fixed them. No count on a slide is typed by hand.
- Evidence: `web/app/deck/page.tsx`, `scripts/deck_pdf.sh`, `docs/decisions/0053-slides-on-the-site.md`

### F117 · 20261209T0745 · site — Slide titles that state the conclusion, and five charts drawn from the data

**Outcome: Worked.** A slide title is the claim, not the topic; a chart earns its place when the claim is a count or a comparison, and its labels must say exactly what was measured.

- Tried: A self-critique of the 21-slide deck, then every title rewritten as its conclusion, a summary slide added up front, and five charts in plain HTML and SVG: one square per referee trial, gross against net Sharpe for the eight factor composites, twenty simulated markets as dots against the pre-set bar, the smallest p-value by number of time periods, and before and after bars for break-even entry.
- Result: The deck has 24 pages; the titles alone read as the argument. The first render had seven slides whose content pushed the footer off the slide, and one chart key that pointed at red rows with no red dot in them; both were found by measuring and looking, and fixed. A label said the book beat the market where the measure is against an equal-weight book, and was corrected. A second pass put AI in the titles (what language models and agents do in the team's day); three titles first said agents ran the simulated loop, where its agents are scripted stand-ins, and were reworded to the loop agents plug into.
- Evidence: `web/app/deck/page.tsx`, `web/components/DeckCharts.tsx`, `docs/decisions/0053-slides-on-the-site.md`

### F118 · 20261209T0836 · site — The live Context Engine on a slide, as two images captured from the live page

**Outcome: Worked.** A picture of a live tool shows what it does faster than a description; capture it by a committed script so it can be redone when the tool changes.

- Tried: A main slide for the Context Engine with pictures of its graph: the whole year's graph and one issuer's profile with its timeline, captured from the live page by a script (headless Chrome, two times pixel density), beside four things a reader can do (read, ask, follow, rewind).
- Result: The first capture tool timed out on the graph, whose drawing keeps moving, and once returned a blank image; capturing a fixed region of the page after a wait worked. The first layout, two images above a row of four cards, pushed the footer off the slide; one row with the images in columns sized to their shapes and the four capabilities as a narrow column fits. The force layout differs on each load, so each capture places the nodes differently.
- Evidence: `scripts/context_shots.py`, `web/app/deck/page.tsx`, `web/public/deck/context-issuer.webp`

### F119 · 20261213T1410 · site — A preview card for shared links, and a health check that found the live Context Engine down

**Outcome: Caught before it mattered.** Check every live address a shared link leads to before sharing it; a service that connects to its database at import fails on every route, its health check included.

- Tried: Open Graph and Twitter card tags with a 1200 x 630 image rendered by a committed script from the brand and the slides' graph picture; robots.txt opened to link-preview bots by name; before that, a check of every live address the shared links lead to.
- Result: The built pages carry the card tags with an absolute image address. The check found the site, the slides and the analytics script answering, but every route of the Context Engine service failing at start-up: its database host name no longer resolved, so the service could not import and the Context page showed no graph. The store's free tier had stopped the idle instance; started again, it held every graph. A keep-alive job now reads the store every six hours and fails loudly.
- Evidence: `scripts/share_card.py`, `web/app/layout.tsx`, `.github/workflows/context-keepalive.yml`

### F120 · 20261216T0440 · context — The keep-alive asked for every six hours ran once a day, and the store stopped again

**Outcome: Did not work.** A best-effort scheduler is not a guarantee: keep the worst-case gap, not the asked-for interval, under the deadline, and use two independent schedulers.

- Tried: A GitHub Actions job scheduled every six hours to read the hosted store's graph list, so its free tier would never see a day without use.
- Result: GitHub ran the schedule once a day in both repositories, around 02:00 UTC. Two runs 24.6 hours apart left the store idle just over a day; it was stopped, its host name stopped resolving, and the run at 02:19 on the 16th failed with a 500, as designed. The reads did count as use: a 22.8-hour gap before it had kept the store running. The fix asks GitHub hourly and adds a daily Vercel cron at 14:00 UTC on the service itself, half a day from GitHub's runs.
- Evidence: `.github/workflows/context-keepalive.yml`, `context_layer/vercel.json`, `docs/design/09_context_layer.md`
