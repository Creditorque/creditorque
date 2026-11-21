# Backlog

Known gaps that do not block the current prototype. Each item names where it came from and what
would make it urgent. Pick one up by moving it into a design-doc change (and an ADR if it changes
a verdict rule).

## p2 validation engine (prototype done 20261120)

v1 status: **strategies validated; signal verdicts uncalibrated** (quant review 3). Treat a signal
PASS as a lead to re-test until the first two signal rows below are done.

| Item | Source | Urgent when |
|---|---|---|
| Signals: no project-wide count, so one-trial families give m = 1 in Benjamini–Hochberg | Quant review 3 (B2) | Before p3 relies on a signal verdict |
| Signals: the bootstrap resamples dates only; with persistent scores and issuer default rates, zero-skill signals clear the interval 5–6.5 % (nominal 2.5 %). Resample entities too, add a signal cell to case 6, and lift the 1/1001 p-value floor (BH can't reject at m > 100) | Quant review 3 (B2) | Same |
| Reports don't record which ledger they used or the project N; `is_stale` compares family N only, and family N can't grow after closing. Record the ledger root and project N, compare project N, and accept only default-ledger reports on the site and in p5 | Quant review 3 | Before the site or p5 consume reports |
| Survivorship reference comes from the caller; a reference with no exits passes. Apply the "nobody leaves" rule to it, or take it from `common` | Quant review 3 | When `common` provides the universe (build it then) |
| Delay canary only sees leaks in the first period; a leak of the next 12 months stamped at decision time passes | Quant review 3 | p3 text features, where leaks spread over months |
| `register(data_range=...)` is never checked against the return span | Quant review 3 | p5 automated runs |
| Ledger re-reads the whole file on every append (quadratic in trials) | Quant review 2 | Before p5, which registers hundreds of trials per run |
| Smoothed returns at lags > 1 pass about 8–9 % at true Sharpe 0 (bound 7 %); flat window failed its pre-registered test | ADR-0009 item 4 | Real bond returns show autocorrelation beyond lag 1 |
| Sharpe is tested against zero, so market beta counts as skill (market-beta noise passes 9–9.5 %) | Case 6b | p1 strategies have material market exposure: test against a benchmark or on alpha |
| Effective N across correlated families (instead of the raw project-wide count) | Design 02 §10 | Project-wide DSR blocks results that are clearly independent of earlier families |
| Case 4 INCONCLUSIVE on 2 of 5 seeds via the ADR-0007 branch (variants interchangeable) | Demo | Never on its own; it is the intended reading |

## common data layer (prototype v0.3, 20261120)

| Item | Source | Urgent when |
|---|---|---|
| Exit reasons (Form 15, 8-K Item 1.03 / 2.01) not parsed; exits are inferred only from 15 months without a periodic filing | Design 01 §13 | p1 needs the 40 % recovery rule for defaults |
| XBRL `available_at` is end of filing date, not acceptance time (late by up to a day) | Design 01 §13 | Daily or event-driven signals |
| Tickers are current, not point in time; exited issuers often have no ticker and no prices | Design 01 §13 | Price coverage of exited issuers is much lower than of listed ones |
| ALFRED vintages for revised macro series | Design 01 §13 | A module uses revised macro data (GDP, payrolls) |
| Row-count change above 20 % only warns | Design 01 §9 | Automated runs (p5) |
| LLM wrapper `common/llm.py` | Design 01 §7 | p3 text features or p4 |
| Bond issuers without stock (utility operating companies, finance subsidiaries) have no ticker: 68 of 500 current members, 571 of 946 exited. Map each to its listed parent, or score them on fundamentals only | First data run | p1 coverage: issuers without equity get no momentum, risk or market-leverage scores |
| Unmatched bond issuers (46 % of universe-months): stockless subsidiaries mostly; try parent links or prospectus CUSIPs | ADR-0011 | Coverage limits p1 breadth |
| Bond panel ends 2025-03; refresh when the authors publish a new vintage | ADR-0011 | Comparison with plan C after 2025 |
| TTM needs the prior-year YTD fact in exactly the same month; 52/53-week fiscal calendars that cross a month boundary lose TTM values | p1 code review | Quality coverage matters (report coverage per field) |

## p1 systematic credit (prototype v0, 20261120)

| Item | Source | Urgent when |
|---|---|---|
| p2 survivorship check compares exited-missing share with an absolute 1 %; with survivors also 11.5 % unscored it measures coverage. Compare exited vs survivor coverage, or restrict the reference to entity-dates with data. Needs an ADR. Decided 20261120: not changed right after the p1 results it judged; write the ADR and its test before p3's first run, then re-judge p1 as a recorded re-run | p1 v0 quant review | Before p3's first run, or before any bond-plan PASS could count |
| Point-in-time tickers (plan C drops 65 % of exited issuers vs 14 % of survivors) and point-in-time SIC | p1 v0 quant review | Before any plan C rerun |
| Exit rule (Design 03 §6.6): last price or 40 % recovery for positions with no next return, plus its unit test | ADR-0012 | Before a strategy with Q1 shorts is judged again |
| Duration terciles and per-rating costs (needs per-name costs in p2's cost check) | ADR-0012 | Next p1 family |
| Turnover: Q5 churns 25 % a month; a rank buffer or quarterly rebalance as a new pre-registered family. Gross t ≈ 1.8 at best, so "no gross edge" may be the finding. Decided 20261120: not now; p1 v0's conclusion stands and the build moves to M5 | p1 v0 quant review | If the gross edge is worth pursuing |
| No borrow cost on the short bond leg | p1 v0 quant review | Any long–short result near PASS |
| Learning note for factor investing in credit (written before building, per CLAUDE.md; missed) | p1 v0 | Before p1 v1 |

## site (v0, 20261120)

| Item | Source | Urgent when |
|---|---|---|
| Hosting and deploy on push (static host, `noindex`, link-only) | Design 07 §5 | M8 |
| p1 writes `summary.json` (the site parses `summary.md` for quintiles and the proxy check) | Design 07 §7 | Next p1 run |
| Module pages for p3 and p5 from their report JSON (p4 done 20261120T1045) | Design 07 §3 | When each module has a report |
| Report provenance on the site: accept only default-ledger reports, show project N (see p2 rows) | Quant review 3 | Before the site is shared |

## p3 predictive signals (prototype v0, 20261120)

| Item | Source | Urgent when |
|---|---|---|
| Text features (MD&A refinancing language) with the masked-entity variant; over 200 LLM calls, needs approval | Design 04 §4 | p3 v1, or if structured skill is judged too small to use |
| Reference that tracks the recent event rate (the logit's skill is mostly the per-block rate): a new pre-registered family | p3 quant review (F50) | Before reading the logit's PASS as a signal |
| Labels counted per transaction, not per filing (several notices per deal) | p3 quant review | Before any per-deal hit rate is reported |
| `feature_available_at` does not cover the count features; balance sheets can be stale or mixed across filings | p3 quant review | Daily or event-driven decisions |
| p2's date bootstrap does not wrap around the ends (changing it re-judges every verdict; a p2 decision) | p3 quant review | Next p2 revision |
| Site module page for p3 from `reports/p3/` | Design 07 §3 | M8 |

## p4 knowledge layer (pilot, 20261120)

| Item | Source | Urgent when |
|---|---|---|
| A person labels a subset of the agent-labelled sample (ADR-0014 "wrong if": > 10 % disagreement) | ADR-0014 | Before quoting precision as an audit outside this repo |
| Extraction errors seen in the precision sample: lender-side facilities as own debt, net debt to capitalisation as net leverage, unsupported `secured`, computed sums | Precision report | If a replay alert rests on one of these fields |
| Two issuers' 10-Qs still have no liquidity section found (12 of 171 10-Qs); 8 of 112 10-K sections missed | Full run, design 05 §5.2 | If either issuer becomes the replay event or control |
| 28 sections cut at 60,000 characters (21 are 8-Ks with long press releases) | Full run | If a replay alert depends on text past the cut |
| 8-Ks with items 2.02 / 7.01 only, and amended 10-K/A, 10-Q/A, are not extracted | Design 05 §5 | If replay misses a fact first stated there |
| Tables sometimes become one cell per line (nested `div` layouts); the model coped in the pilot | Pilot | If table-sourced values fail the labelled check |
| Event type confusions (share buyback typed as debt repurchase) | Pilot v3 | If the replay alerts depend on event types |
| Same event extracted from several sections of one filing; merge in entity resolution | Pilot | Before alerts count events |
| Risk factors not extracted in v0 | Design 05 §5.1 | If commitments or covenants are missed in MD&A |
| Premise coverage: liquidity metrics rarely extracted for one common period; net leverage at 6 issuers (replay §7.1) | Replay | Before a v2 thesis (new ADR, new trial) |
| v2 thesis (new ADR, new trial): directed falsifiers (covenant relief or waiver vs amend-and-extend: ADR-0018; delisting notice, missed coupon), events resolved by month, staleness limit on commitments; covenant amendments fire at 20 of 28 peers (v1 21; ADR-0017 removed the undated ones) | Replay, quant review | Before a v2 thesis |
| Event dates come from the LLM and are not checked against the quote; 20 of 1,291 are after their own `recorded_at` (month-end dating) | Quant review | Before event dates feed timing measures |
| Covenant-amendment recall: one non-pilot peer has 15 dated in-window amendment sentences and 1 fact (`reports/p4/confound/`) | Confound check | Before a v2 thesis relies on amendments |
| Stronger masking (people, address, products, counterparties), probe run first and masking widened until the probe fails; a new trial | Masked replay (M4 failed) | Before claiming alerts are free of model memory |
| A staleness limit on commitments, and directed falsifiers beyond covenant amendments (delisting notice, missed coupon); covenant-amendment direction is ADR-0018 (v3 separates the one event, look-ahead not ruled out; masking check had no power, ADR-0020); more replay events, chosen by a rule written first | Replay v2 20261120T1135 | Before any claim that p4 alerts carry information |
| The v1 and masked replay trials store no inputs hash (v2 does, ADR-0017); a general inputs check in the p2 ledger would cover every trial | Quant review | When the ledger gets its next change |
| Masked facts keep masked quotes and offsets into the masked text; flag them `masked` or remap spans | Quant review | Before masked facts are shown as evidence |
| Masking residual check ignores real years (two-digit, before 1950, spelled out) and CamelCase name words; the probe matches names by substring (ADR-0019's capitalised-word rule covers CamelCase words in excerpts; years and substring matching stay) | Quant review | Before any further masked replay |
| Tests still missing: `until` boundary, masked prompt dates, premise false → unknown → false (200-day filter, undated fallback and the prefix property added with ADR-0017) | Quant review | Before the next change to `alerts.py` |
| Design 05 §7.1 counts (distinct amendments, events by type) are not in any committed output; add a by-type breakdown to `replay.summarise`. The replay report says one checkpoint per document but checkpoints come from documents with at least one fact. The 28 peers include an issuer bankrupt before the window | Quant review | Next replay run |
| Tracked replay report has no quotes (they can name organisations); evidence quotes stay in `data/p4/replay/` | Replay | When the p4 site page shows evidence |

