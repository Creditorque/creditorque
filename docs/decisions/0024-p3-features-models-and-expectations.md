# 0024 — p3: structured features, two models and the walk-forward, fixed before any fit (pre-registered)

Status: accepted    Date: 20261120T2157    Amends: design 04 §4–§6

## Context
The labels are built and audited (ADR-0021, `reports/p3/labels/summary.json`,
`reports/p3/audit/summary.json`): 30,500 issuer-quarters over 61 decisions (2011-05-15 to
2026-05-15), 12.9 % labelled 1. The audit gate held (0.933); rule precision was 13/15, so roughly
one positive in fifteen may be a false event. That noise caps how good any Brier score can be and
applies to every model alike.

Design 04 §4 lists the feature groups. Three of its inputs are not in the data layer as written:
a rating bucket (no public point-in-time ratings are stored), the XBRL debt maturity schedule and
cash (not among the stored concepts). No model has been fit and no feature has been compared with
a label.

## Options
1. Wait for ratings and a bond-level coupon table before modelling. Neither is in public data
   at the needed coverage.
2. Fit many configurations and report the best. The trial count would be unknown and the
   result uninterpretable (CLAUDE.md rule 4).
3. **Fix the features, two models, their hyperparameter search and the splits now; register two
   trials in one closed family; report both whatever they show.**

## Decision
Option 3.

**Features** (per issuer-quarter, as of `decision_at`, each from rows with `available_at` at or
before it; `feature_available_at` is the latest such time):

| Group | Feature | Definition |
|---|---|---|
| Size | `log_debt` | log of total debt (the universe's definition) |
| Refinancing incentive | `implied_cost` | TTM interest expense / total debt, clipped to [0, 0.25] |
| | `coupon_gap` | `implied_cost` − Moody's Baa yield (DBAA). One bucket for every issuer: no ratings are stored |
| Maturity wall | `mat_12m`, `mat_24m` | principal due in the next 12 and 24 months / total debt, from the latest 10-K maturity schedule tags (`LongTermDebtMaturitiesRepaymentsOfPrincipalInNextTwelveMonths`, `…InYearTwo`); missing stays missing |
| Balance sheet | `leverage`, `coverage`, `cash_debt` | debt / EBITDA and EBIT / interest as in design 03 §5; cash and equivalents / total debt |
| Rate environment | `ust10`, `ust10_chg3m`, `baa_spread`, `baa_spread_chg3m` | 10-year Treasury (DGS10); Baa − 10-year; each level and its change over 91 days |
| Market access | `eq_ret_3m` | 3-month equity total return to the last close known at the decision (issuers with a ticker) |
| | `issued_12m` | 1 if the issuer filed a 424B2 or 424B5 in the previous 365 days |
| History | `events_24m` | events (the label's event table) with `available_at` in the previous 730 days |
| Sector | `financial` | 1 if SIC 6000–6799. Kept in the sample; for banks `issued_12m` mostly reflects structured notes |

Fundamentals use first-reported TTM values and balance sheets no older than 15 months, the same
rules as p1. The TTM code moves from p1 to `common` so both modules use one implementation.

**Splits.** p2 `WalkForward`, expanding window, the first 20 decisions (2011-05 to 2016-02) for
training only, 4-quarter test blocks, purge by each row's label interval (182 days). Tests cover
41 decisions, 2016-05-15 to 2026-05-15, in 11 folds.

**Inside each fold** (training rows only): the last 4 decisions form an inner validation block;
inner training rows are those whose label ends before that block starts.

| Trial | Model | Search on the inner block | Calibration |
|---|---|---|---|
| `p3_events_v1.logit` | Logistic regression, L2, on standardized features (winsorized at the inner-training 1st and 99th percentiles, median-imputed, plus a missing flag per feature) | C in {0.01, 0.1, 1, 10} by log loss | Platt on the inner block |
| `p3_events_v1.gbm` | `HistGradientBoostingClassifier`, max depth 3, learning rate 0.05, min 100 rows per leaf, native missing values | number of trees 1–400 by log loss | Platt on the inner block |

The model fit on the inner training rows with the chosen setting predicts the test block; it is
not refit on the inner block, which keeps the calibration data out of the fit. Choosing the
setting and calibrating on the same block makes the calibration slightly optimistic; the test
block is untouched by both.

**Reference ("no skill").** Naive history: the training-fold event frequency in each cell of
debt-size decile (cross-sectional, per decision) × "had an event in the past 24 months"; a cell
with fewer than 30 training rows takes the overall training frequency. p2 also scores against its
own past base rate, and a trial passes only if both bootstrap lower bounds are above 0.

**Ledger.** Family `p3_events_v1`, two trials, registered and the family closed before the first
fit. Any rerun with a changed feature, model or split is a new trial in a new family.

**Expectations (written before any model is fit):**
- M1: the naive history reference beats the overall training frequency (Brier skill above 0 on
  the test rows). Wrong if not: the reference is no stronger than the base rate, and beating it
  says little.
- M2: the GBM trial passes p2, both lower bounds above 0. Expected point Brier skill against the
  naive history: 0.02 to 0.10.
- M3: GBM AUC between 0.70 and 0.85. Above 0.90 is treated as a leak and investigated before
  anything is reported.
- M4: GBM Brier skill is at least the logit's.
- M5: GBM Brier skill against the naive history has the same sign in the 2016–2021 test blocks
  and the 2022–2026 blocks.

## Consequences
- Design 04 §4–§6 is updated in the same commit: the single Baa bucket, the inner-block search,
  the reference's fallback, and the test span (2016 on, not 2012).
- `common/xbrl.py` adds cash and the two maturity-schedule concepts; `xbrl_facts` is rebuilt
  from the stored company-facts archive (no new download). Concepts already stored are
  unchanged, so p1 and the universe are unaffected.
- If M2 fails, p3's structured signal is reported as failed with the reason, and the text
  features of ADR-0021 (D4) are judged against this same reference.
- The coupon gap without ratings mixes credit quality into the refinancing incentive: a
  high-yield issuer shows a large gap that is mostly spread. Leverage and coverage carry part of
  that; the limitation is stated in the report.
