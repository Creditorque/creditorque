# Changelog

Version format: `<compact timestamp>_v<semver>` (US Eastern).

## Unreleased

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
  the control's zero alerts is a true negative, not an extraction miss; E2 stands as read.
- **p4** masked replay (ADR-0016, `--step masked`, `reports/p4/replay_masked/`): event and
  control re-extracted with names, tickers and abbreviations masked and years shifted; alerts
  unchanged (M1–M3 yes), but an identification probe still named both issuers (M4 failed).
- **site** p4 page (`#p4`): extraction, precision, replay expectations with falsifier alerts per
  issuer, confound check, masked replay and probe; read from the p4 step summaries.
- **p4** quant review: no blocking finding. Replay ledger completion keys on the trial's status;
  the confound and masked-replay claims weakened (F35 now mixed, F37). Known limitation: undated
  events in 10-Q/10-K filings take the period end as their date and can refire each quarter;
  fix belongs to the v2 thesis (backlog).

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
