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
