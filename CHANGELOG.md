# Changelog

Version format: `<compact timestamp>_v<semver>` (US Eastern).

## Unreleased

- **context_layer** v0.2.0 (F102-F105; design 09, report `docs/design/context_layer/v0.2.0.md`):
  five entity types; which text ended a fact and when; a per-day timeline; search near an
  entity; one text's view; a simulated bond market built with no model calls and a sample
  loader. Reads and searches are open; creating a graph or adding a text needs the passcode
  (ADR-0046). Not yet deployed.
- **site**: the Context Layer page moves to the Crediverse site at `/context/` (ADR-0046), with a
  timeline that plays, an entity profile, fact and text views, a search list and a drawer to add
  texts. The footer names it as the one page that reads a live service.
- **context_layer** v0.1.0 (ADR-0045, F100; design 09): a separate service that turns pasted
  text into a dated knowledge graph (Graphiti on FalkorDB, Claude extraction, OpenRouter
  embeddings), with several graphs, a view that grows by neighbours, search, a "known as of"
  date, a passcode and daily limits. Its page lives on another site. Not yet deployed.
- **flywheel** core and rings (ADR-0043, F98; system v1.11.0): the loop runs its core by
  default and each extension (`inputs`, `pm`, `events`, `theme-cap`) only when named with
  `--rings`; the acceptance test is over the conditions of what ran, nine for the core and
  fourteen with all rings. With all rings on the results equal system v1.10.0. Every minor
  version of the flywheel now has a report under `docs/design/flywheel/reports/`.
- **flywheel** scorecard (ADR-0044, F99; system v1.12.0): every run reports its book in a
  PM's units (active return, tracking error, information ratio, maximum drawdown, turnover,
  cost share), and an acceptance run writes `scorecard.json`. Measured, not judged: no
  condition was added and the core's results equal v1.11.0.
- **flywheel** paused at system v1.12.0 (milestone M9, tag `flywheel-v1.12.0`): the options for
  the next step are in `docs/design/flywheel/plans/v1.13.0_options.md`, not decided.
- **site**: `/flywheel/` is a short page and the detailed one is at `/flywheel/detail/`.

## 20261122T1249_v1.2.0 — the flywheel stands alone and its loop closes

The flywheel prototype (system v1.4.0) no longer uses the older modules, trades on a rule
derived from its costs, and suspends a spec whose live record turns against it. The older
modules are unchanged since v1.1.0. Two version numbers are in use: 1.2.0 is the repository's
release, and 1.4.0 is the flywheel's own system version (`docs/design/flywheel/VERSION`), which
moved five times since the last release.

- **flywheel** stands alone (ADR-0034, F80): its own judge (`flywheel/judge.py`: sign-flip
  over time blocks, t-test clustered by issuer, Benjamini-Hochberg at 0.10), ledger and
  point-in-time helper; it imports none of the older packages. This answers the limitation
  v1.1.0 announced: the judge needs 6 time blocks, so the run is longer and the first
  judgement is at quarter 68. The acceptance bar is counted per family.
- **flywheel** Idea agent (F81): the `claude -p` agent passes the acceptance test of ADR-0034, as
  the scripted one does; it was not rerun on the later conditions. Limit: the planted field's name gives the cause away, so this shows the agent
  can propose, not that it can discover.
- **flywheel** active return after costs (ADR-0035, F82): a fully invested book against an
  equal-weight benchmark, with costs charged per leg; a fifth acceptance condition.
- **flywheel** Invest (F84, F85): a name is underweighted only above the break-even of a
  round trip, base rate + 4 x cost / loss, and restored below the base rate; nothing trades in
  between. The cost assumption is 10 bp per leg (was 25 bp), which moves the entry level from
  0.175 to 0.10 by the same formula; the higher return after that change belongs to the
  assumption, not to the rule.
- **flywheel** the loop closes (ADR-0036, F86): Learn writes each resolved score's loss
  difference to the store, Know groups them per spec into blocks of one label horizon, and
  Signal suspends a spec after 3 consecutive blocks at or below zero. The run is 112 quarters
  (44 turns), and acceptance adds a world whose cause stops at the first turn. On seeds 0-19,
  run once: factor found in 19 of 20, no decoy pass, no pass in the no-cause world, every
  trace in context at t+4 and none at t+3, active return after costs above zero in 19 of 20,
  the factor wrongly suspended in 1 of 20 (limit 2) and suspended in 19 of 20 when the cause
  stops (minimum 13).
- **flywheel** a suspension rule on single scores failed its pre-set bar and was withdrawn
  (F83); the block rule above replaces it.
- **kernel**: the store checks new source ids by set lookup; an append was rebuilding the
  whole set, most of a seed's run time.

Known limitations: every flywheel number comes from a mock world, and the base rate and loss
in the entry formula are that world's own parameters. The suspension rule counts signs and
cannot act before turn 15; a cause that weakens but stays positive is kept; a suspension never
lifts; what suspension saved against never stopping was not measured, and where the cause
stops the median active return after costs is still below zero. The exit cost of positions
open at the end of a run is not charged. The 3-block rule was chosen on 20 development
seeds. There is no HTML design snapshot after flywheel v1.0.0: Design 08 is the current text.
The older modules' open items from v1.1.0 stand.

## 20261122T1028_v1.1.0 — the referee's signal test is replaced; p3 keeps one PASS

A fix to the referee, announced as needed in v1.0.1, and what it changes downstream.

- **p2** signal test (ADR-0033, F78, F79). What was wrong: the block bootstrap p-value passed a
  world with no cause in 34 % of families when it had 3 or 4 time blocks (F77), and it treated
  rows of one issuer as independent. Now the verdict uses the largest of four p-values: a
  sign-flip test over time blocks (exact under symmetry, never below 1 / 2^B) and a t-test
  clustered by issuer, each against the caller's reference and p2's past base rate. PASS needs
  p ≤ 0.025 and a Benjamini–Hochberg rejection; the bootstrap interval stays as a description.
  The record's first choice, a t-test on block means, missed its pre-set decoy limit on the
  development seeds (2 of 19 passes, 10.5 % against 10 %) and was dropped by the rule fixed
  before the run. On seeds never used before (1000-1303) no spec passes in a no-cause world,
  with or without a persistent issuer effect.
- **p2** ledger: a `rejudge` event records a completed trial judged again on the same inputs;
  stored p-values name their test, and a sibling stored under an older test counts as p = 1.
- **p3**: both trials re-judged once on the same predictions (20 time blocks, 870 issuers).
  Gradient boosting stays PASS (p = 0.0001). The logistic model is now REJECT (p = 0.042
  clustered by issuer; it was PASS at 0.025). Old p-values stay in the ledger and reports.
- **flywheel**: an optional issuer effect and world length in the mock world (defaults
  unchanged), and the calibration bench `scripts/flywheel_referee_null.py`.
- **site**: the p3 page text follows the new verdicts.

Known limitations: the signal test has no power below 6 time blocks, so the 40-quarter
flywheel world cannot pass any spec and its v1.0.0 acceptance bar no longer holds under this
referee; a new record is needed before further flywheel work. The strategy path (survivorship
threshold, Deflated Sharpe variance) is unchanged and has its own open review items. The
sign-flip test assumes block means symmetric about zero under no skill and independent across
blocks. One sentence of ADR-0033 overstates the 8-block minimum; the journal corrects it.
The site's one-line p2 status still reads "signal verdicts uncalibrated" (a string in the
exporter, left for the next code change), and the regenerated p2 demo signal report is stamped
with a dirty commit because it was written during the release.

## 20261122T0856_v1.0.1 — correction: the flywheel's null rate fails per family

A correction to what v1.0.0 claimed and one site addition; no change to any method, result
file or verdict.

- **flywheel** (F77): v1.0.0 recorded the prototype's null rate as sound (F68) and said the loop
  rejects decoys and the no-cause world (F73). That holds per spec trial, the unit the
  acceptance bar counted, and not per family, the unit Benjamini-Hochberg controls. On 304
  seeds never used before, the unchanged judgement passes at least one spec in 34 % of
  no-cause worlds (95 % interval 28 to 39 %) against at most 10 %, and decoys are 38 % of all
  passes in the world with a cause; the factor is found in 70 % of seeds. Why: the block
  bootstrap resamples only 3 or 4 blocks, and its percentile p-value is too small in the tail.
  The acceptance numbers stand as measured. Also recorded: no stage reads what Learn writes.
- **site** capability history (ADR-0032, F76): release snapshots counted from tags, a log of
  end-to-end runs (`make capability`, `make e2e`) and a Progress page.

Known limitations: the referee's signal test is not calibrated when there are few test blocks;
it is not fixed here (a decision record comes first). The check behind F77 is not a committed
script. p3's signal verdicts use the same test with about 22 blocks; their null calibration
has not been measured.

## 20261122T0717_v1.0.0 — every module built, site with every module page (milestone M8)

The reviewed v1.0.0 delivery: p1 to p5 each run end to end on public data, every trial is
judged by p2 and counted in one ledger, and the site shows every module from its report files.
The site is built locally (`make site-build`) and not yet published; the host is undecided.

- **p4** thesis v2 (ADR-0017, `--step replay_v2`): undated events in a 10-Q or 10-K are no
  longer falsifiers; E3 still fails (21 of 28 peers alert, was 22), a correction, not a blind
  test. Thesis v3 (ADR-0018): only covenant amendments showing distress fire; E1-E4 met, a
  conditional pass resting on one amendment. The stronger-masking check (ADR-0019) stopped after
  a probe with no power (ADR-0020).
- **p3** predictive signals (M6): event labels from 8-K notices (ADR-0021, ADR-0022; 12.9 %
  event rate, LLM gate precision 0.933 on a two-agent audit, ADR-0023); pre-registered features,
  models and walk-forward (ADR-0024, ADR-0025). Gradient boosting Brier skill 0.028 [0.016,
  0.042] over the naive history, AUC 0.737, PASS, mostly from ranking issuers; logistic 0.014,
  PASS by a hair. Permutation importance, calibration and regime diagnostics; text features not
  built.
- **p5** autonomous research (M7, ADR-0031, pre-registered in d4a7256): one LLM call proposed 30
  credit-factor expressions in a restricted language (ADR-0005 accepted); all registered in one
  p2 family before parsing; p1 Q5 − Q1 backtests on real bond excess returns. 30 parsed, 30
  REJECT: p2's survivorship check measures this panel's data coverage and was pre-registered to
  FAIL; DSR at most 1e-9; 11 of 30 positive before costs, 1 after. A warm rerun reproduces the
  run. Known limitation: tied scores are ordered by issuer, which can drive turnover.
- **p1** agent judgement inside fixed rails targeted (ADR-0027, design only).
- **flywheel** prototype on mock data (ADR-0028, Design 08): mock world and point-in-time store;
  a walking skeleton of five stages per quarter; acceptance passed on seeds 0-19 under a
  demonstration bar (ADR-0029: factor 15 / 20, decoys 3.0 %, b = 0 world 2.3 %, every trace at
  t+4), prototype system v1.0.0, tag `flywheel-v1.0.0`. The Idea agent can run on `claude -p`
  (ADR-0030); that run failed acceptance on the decoy rate (5.7 % against 5 %, F74) and the
  scripted agent stays the default. Separate versions, not the repository's.
- **site** rebuilt in Next.js with static export (ADR-0026); home around four capabilities;
  p3 and p5 pages; the platform drawn as a flywheel.
- **repo** renamed to Crediverse; a review gate blocks code commits without a self-critique and
  three review rounds; an A.B.C version script for the flywheel.
- **p1** reports regenerated by the release reproduce check: project-wide trial count 26 → 61
  (p3, p4 v2/v3 and the 30 p5 trials; ADR-0009 counts every registered trial), project DSR at
  most 0.0013 (was 0.0039); all 24 verdicts still REJECT, net Sharpes unchanged.
- Known limitations: p2's survivorship rule compares exited issuers' missing months with an
  absolute 1 %, so on the bond panel it measures data coverage; a rule relative to surviving
  issuers needs its own decision record. Whether p2's few-block bootstrap interval is calibrated
  (F71) is open. The site is not deployed.

## 20261120T1057_v0.6.0 — p4 knowledge layer prototype v0 (milestone M5)

- **p4** started (M5): ADR-0013 (sectors, 30 issuers, pilot, replay rule); `common/llm.py`; EDGAR
  filing index and documents; section splitter, extraction template v3, quote verification,
  bitemporal fact store; pilot report `reports/p4/pilot/`. Learning notes L08 and L09.
- **p4** extraction at scale (`--step full`): 30 issuers, 612 documents in the 24 months before
  the replay event, 648 calls, 4,143 facts with verified quotes (`reports/p4/full/`). 8-K
  section and item filter; liquidity fallback headings; `value_in_quote` accepts whole dollars.
- **p4** precision (ADR-0014): 30 items per kind from non-pilot issuers, labelled by two
  independent LLM agents; 0.939 on 98 agreed rows (Wilson 0.873–0.972), floor 0.767 if all 22
  unclear rows were wrong (`reports/p4/precision/`). No person labelled.
- **p4** entity resolution, standard thesis, alert rules and unmasked replay (ADR-0015,
  pre-registered in 1ed3bfe; `--step replay`, `reports/p4/replay/`): 4,143 facts → 2,923
  entities. Event issuer alerted 712 days before the event and the control not at all, but 22 of
  28 other issuers also alerted (E3 failed): the alerts do not separate the event issuer.
- **p4** pilot-issuer confound check (`--step confound`, `reports/p4/confound/`, no LLM call):
  no dated in-window amendment found in the control's extracted sections, so the control's
  zero is not an evident extraction miss (a keyword proxy cannot show a true negative).
- **p4** masked replay (ADR-0016, `--step masked`, `reports/p4/replay_masked/`): event and
  control re-extracted with names, tickers and abbreviations masked and years shifted; alerts
  unchanged (M1–M3 yes), but an identification probe still named both issuers (M4 failed).
- **site** p4 page (`#p4`): extraction, precision, replay expectations with falsifier alerts per
  issuer, confound check, masked replay and probe; read from the p4 step summaries.
- **p4** quant review: no blocking finding. Replay ledger completion keys on the trial's status;
  the confound and masked-replay claims weakened (F35 now mixed, F37). Known limitation: undated
  events in 10-Q/10-K filings take the period end as their date and can refire each quarter;
  fix belongs to the v2 thesis (backlog).
- **p1** reports regenerated by the release reproduce check: project-wide trial count 24 → 26
  (the two p4 replay trials; ADR-0009 counts every registered trial), project DSR at most
  0.0039 (was 0.0043); all 24 verdicts still REJECT.

## 20261120T0815_v0.5.0 — p1 systematic credit prototype v0 (milestone M4), findings and site v0

- **p1** prototype v0 (`python -m p1_systematic_credit.run`): value, quality, momentum and low-risk
  scores within sectors (financials excluded), quintile long–short at 30 bps one way, on real
  bond excess returns (2010-08 to 2025-03) and on plan C modelled returns. 24 trials in four
  families, registered and closed before any run; expectations pre-registered (Design 03 §12).
  **Result: all 24 REJECT.** Bond composite gross Sharpe 0.14–0.48 (not significant), net
  −0.41 to −1.23 after 5–6.6× yearly turnover; plan C fails as a bond-return proxy
  (ADR-0010's "wrong if"). Simplifications in ADR-0012.
- **common**: CUSIP → CIK links tightened after a hand audit (former names only if in use from
  2013; CUSIPs matched to two CIKs dropped; 729 linked issuers, 0 of 50 wrong on a fresh
  sample); prices gain `close_raw` (as traded) for market values.
- **Findings**: `docs/findings.toml|md`, every idea tried with outcome (worked / failed / mixed /
  caught) and a one-line lesson; 24 so far.
- **Site** v0 (`make site`, `make site-serve`): overview, journey, trials, p1, p2, journal and
  decisions, built only from committed report files; `reports/index.json`. Not deployed yet.
- Known limits (`docs/backlog.md`): p2's survivorship rule measures data coverage on the bond
  plan (ADR due before p3); plan C uses current tickers only; no exit rule, duration terciles
  or per-rating costs in p1 v0; journal entries 20261120T0930–T1030 are stamped about two hours
  ahead of the clock (left unedited, noted in the journal).

## 20261120T0725_v0.4.0 — common data layer (milestone M3)

- `common` prototype v0.3: NYSE calendar, cached rate-limited fetcher with fetch log, FRED
  market series (Treasury, Moody's Aaa/Baa), daily price snapshots, SEC company-facts bulk →
  `xbrl_facts` (first-reported flag), monthly top-500-by-debt universe, security master
  (`python -m common.run`). ADR-0010: bond data plan C.
- Real bond returns (ADR-0011): open-source TRACE monthly panel → `bond_returns`; issuer CUSIP →
  CIK by name through SEC Form 13F data sets (`issuer_cusip_map`, 54 % of universe-months from 2010-08 to 2025-03; a CIK wins a CUSIP
  only with ≥ 80 % of all its 13F reports).
- Debt totals read ranked fallback tag lists (total, noncurrent + current), so issuers that tag
  debt differently are no longer left out; the smallest universe member rose from $0.4B to $1.0B.
- Decision times cover complete months only; the unfinished current month is excluded.
- `docs/data_sources.md`: every external source with its access terms and citation.
- Known limits (in `docs/backlog.md`): stockless issuers have no prices; CUSIP matches not yet
  hand-audited; price levels are split-adjusted as of retrieval; bond panel ends 2025-03.

## 20261120T0619_v0.3.0 — p2 validation engine prototype v1 (milestone M2)

- p2 validation engine: experiment ledger, walk-forward and purged k-fold splits with leak
  re-check, PSR / DSR / PBO (CSCV) / Benjamini–Hochberg / Brier skill, bias checks (look-ahead in
  features and execution, survivorship, label leakage, implausible IC), verdict rules, JSON and
  Markdown reports, synthetic credit panel, demo cases 1–6 (`python -m p2_research_validation.run`).
- First demo results in `reports/p2_demo/`: cases 1, 2, 3, 5 match on 5 seeds; case 4 rejected on
  2 of 5 seeds by the PBO rule (ADR-0007 proposed, not applied).
- ADR-0007 accepted: PBO ≥ 0.6 rejects only when the in-sample winner also fails out of sample;
  otherwise INCONCLUSIVE. Case 4 is now PASS on 3 seeds and INCONCLUSIVE on 2; the demo summary
  lists every verdict that differs from its pre-registered expectation.
- p2 quant review 1 fixes: a ledger trial ends exactly once (locked check); failed or abandoned
  trials cannot be evaluated; completed trials are judged only on the stored returns (hash);
  missing feature timestamps FAIL; survivorship is checked on the scored entities; new
  out-of-fold prediction check; audit embargo defaults to the label horizon. ADR-0008 proposes
  the verdict-rule changes from the same review.
- ADR-0008 accepted and applied (Design 02 v0.6): unverified checks and zero-cost backtests cap
  the verdict at INCONCLUSIVE (waivers reported); delay canary; PBO counts a median tie as half;
  T_eff from 12 lags plus AR(1); signals need skill against p2's past base rate and BH across the
  family; families can be closed and open-family reports are provisional; case 6 adds a smoothed
  generator and case 6b tests ADR-0007 on whole families (all criteria met). Smoothed generator
  false positives 7.0–8.4 %, above the 7 % bound: open.
- p2 quant review 2 fixes: net returns reconciled with gross and the cost model; missing return
  periods FAIL; zero-cost from realised costs; only missing-input checks can be waived, with a
  reason, and waivers are printed; survivorship without features is not checked; signal inputs
  hashed at completion; every tested row needs one prediction; audit embargo cannot be shrunk;
  T_eff lag window = periods per year; reports carry `provisional` and `report.is_stale`.
  ADR-0009 proposes the statistics changes from the same review.
- ADR-0009 accepted and applied (Design 02 v0.8): the Sharpe variance used by DSR never falls
  below the null sampling variance; a project-wide DSR below 0.95 caps the verdict; verdicts on
  open families are capped at INCONCLUSIVE. The pre-registered flat-window fix for smoothed
  returns failed its test; Bartlett is kept and the 8–9 % false positive rate on smoothed returns
  is a documented limit.
- p2 prototype v1 (quant review 3): turnover is checked against the weights; the smoothing test is
  reproducible (`python -m p2_research_validation.smoothing_test`); the demo writes
  `reports/p2_demo/dashboard.html` (charts); `validate` skill updated to the current API.
  Signal verdicts are uncalibrated; open items moved to `docs/backlog.md`.

## 20261119T2301_v0.2.0 — design and tooling (milestone M1)

- `CLAUDE.md`: repository research rules (point in time, one referee, trial accounting, LLM caching).
- Claude Code skills: `release`, `validate`, `llm-extract`, `fetch-public-data`.
- Claude Code agents: `quant-reviewer` (methodology review), `release-auditor` (pre-release audit).
- Hooks: Stop runs tests when Python changed; SessionStart shows the local build schedule;
  the Bash guard also blocks `+refspec` pushes, branch deletion and history rewrites, with a table test in CI.
- `.env.example` for the SEC User-Agent and FRED API key.
- Design documents in `docs/design/`: platform contracts and one document per module.
- Design documents open with an "In plain words" summary of what each module does and why.
- Design documents gain a "Why these choices" table: first-principles rationale and revisit
  condition for each choice. p3 calibration switched to Platt scaling by default; p2 samples
  S = 24 PBO splits; p5 states what a 36-month holdout can show.
- Engineering journal, decision records (ADR-0001..0006) and learning notes in `docs/`.

## 20261119T2030_v0.1.0 — scaffold (milestone M0)

- Repository scaffold: five module packages, shared `common` package, site and report folders.
- `common.pit`: as-of filtering helper and look-ahead guard for point-in-time data.
- Tooling: uv-managed `pyproject.toml`, `Makefile`, ruff, pytest, GitHub Actions CI.
