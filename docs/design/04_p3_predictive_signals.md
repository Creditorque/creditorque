# Design 04 — `p3_predictive_signals`: call and refinancing event prediction

Status: draft v0.2 (20261119T2122), revised after self-critique rounds 1–3 ([reviews](reviews/README.md)) · Depends on: `common`, `p2`; reads p4 outputs as files

## In plain words

**What it does:** asks one question per company each quarter: *will it redeem or refinance its debt
in the next six months?* The historical answers come from SEC filings in which companies announce
redemptions or new debt raised to repay old debt; simple rules label the clear cases and an LLM
reads only the ambiguous ones. A simple model and a stronger model are trained and scored against a
naive guess (company size and past habits). The module also checks that a "30 % chance" happens
about 30 % of the time, and that skill holds when rates are low and when they are high.

**Why:** when a company pays a bond back early, the bondholder's return changes, so the prediction is
useful. It runs on free public data alone, and it covers the prediction side of quantitative work,
next to p1's ranking. Beating a naive baseline, not zero, is what keeps the result honest.

## 1. Purpose

Predict whether an issuer will redeem or refinance outstanding debt in the next six months,
from structured fundamentals, the rate environment and (stretch) management's own words. The
labels come from public SEC filings, so this module works under every data plan (D1).

The questions the module answers, each with a stated test:

1. Is there predictive skill beyond a naive history model (issuer size and past events)? (Brier skill score with block-bootstrap interval)
2. Are the probabilities calibrated? (calibration curve, event rate by decile)
3. Does skill hold in both low-rate and high-rate regimes? (split evaluation)
4. Does text add information beyond structured features? (nested model comparison, stretch)

## 2. Scope

| Minimum | Stretch |
|---|---|
| Event labels from 8-K and 424B filings, with a precision audit | Bond-level labels with call schedules |
| Structured and rate features | Text features from MD&A liquidity sections (decision D4) |
| Logistic baseline and gradient-boosted trees | Regime-split evaluation as a separate trial family |
| Purged walk-forward, calibration, decile event rates | LLM look-ahead control on text features |
| p2 signal report | M&A event model |

**Non-goals:** deep learning (the sample is a few thousand issuer-quarters; trees and a linear
baseline are the right size), price-based trading of the signal.

## 3. Unit of observation and label

- **Unit:** issuer-quarter. `decision_at` = 45 days after each calendar quarter end, 21:00 UTC,
  so the quarter's 10-Q is usually available (features still check `available_at`). Fiscal Q4 is
  the exception: the 10-K is due 60–90 days after year end, so at 45 days Q4 rows use the TTM
  through Q3.
- **Event:** within `(decision_at, decision_at + 182 days]`, at least one of:
  1. An 8-K whose text announces a redemption, tender offer or call of notes
     (Item 8.01 or 7.01 with a redemption notice, or an exhibit press release saying so).
  2. A 424B2 / 424B5 debt prospectus whose use of proceeds states repayment, redemption or
     refinancing of existing debt.
- `label_start = decision_at`, `label_end = decision_at + 182 days`. The 6-month horizon is the
  purge length and the default embargo.

```mermaid
gantt
    title One issuer-quarter observation
    dateFormat YYYY-MM-DD
    axisFormat %b %Y
    section Quarter
    Calendar quarter              :done,   q, 2023-01-01, 2023-03-31
    10-Q filing window (45 days)  :        f, 2023-03-31, 2023-05-15
    section Decision
    decision_at                   :milestone, d, 2023-05-15, 0d
    section Label
    Event window (182 days)       :active, l, 2023-05-15, 2023-11-13
```

Features may use only filings accepted before `decision_at`; the label is 1 if a redemption or
refinancing filing is accepted inside the event window.

**Label construction.**
1. Candidate filings: form type filter, then a keyword screen (`redeem`, `redemption`, `tender
   offer`, `notes due`, `refinanc`, `repay`) on the relevant section.
2. **Rules first, LLM for the ambiguous rest.** 8-K exhibits that contain a standard
   "notice of redemption" or "conditional notice of full redemption" phrase are labelled by rule.
   Volume check: 500 issuers × 12 years produce tens of thousands of 8-Ks; after the form and
   keyword filters a few thousand candidates remain, and the rule handles most of them. Only the
   remainder (expected: a few hundred) goes to the LLM. Each LLM-classified candidate is labelled by
   `common.llm.call` with schema
   `{is_event: bool, event_type: enum, instrument: str, quote: str}`. The quote is verified
   against the document; unverified items are dropped.
3. **Audit:** a random sample of 60 classified candidates (30 positive, 30 negative), labeled
   by hand, gives precision. Recall cannot be measured from candidates alone, because events the
   keyword filter missed never become candidates. So the audit adds 30 non-candidate 8-Ks from
   issuers that filed a debt prospectus within the following 3 months (where a missed redemption
   notice is most likely), read by hand. The miss rate in that stratum, with its 95 % upper bound
   (0 misses in 30 still allows up to about 10 %), times the stratum's size estimates the missed
   events; recall = TP / (TP + missed) is reported as an interval, not a point. The interval may be
   wide; it is reported as is, and the sample grows to 60 if time allows.
   Labels are not used for modelling until the audit shows precision ≥ 0.9.

## 4. Features

All computed as of `decision_at` through `common.pit`; each row carries `feature_available_at`.

| Group | Feature | Definition |
|---|---|---|
| Refinancing incentive | Coupon gap | Implied average cost of debt (TTM interest expense / average total debt) minus current rate for the issuer's rating bucket (Treasury yield at matching tenor + bucket spread) |
| Maturity wall | Near maturities | Debt maturing in the next 12 and 24 months / total debt (XBRL maturity schedule) |
| Balance sheet | Leverage, cash / debt, interest coverage | As in Design 03 §5 |
| Rate environment | 10-year yield level and 3-month change; bucket spread level and 3-month change | FRED |
| Market access | Equity 3-month return; any debt issuance in the last 12 months | prices, filings |
| History | Count of events in the past 24 months | labels, lagged |
| Text (stretch) | Stated intent to refinance, liquidity confidence, explicit maturity plans | LLM extraction from the latest 10-Q / 10-K MD&A liquidity section (or p4 facts), each with a quote |

```mermaid
flowchart TD
    subgraph Labels
        C["8-K / 424B candidates"] --> K["Keyword screen"] --> J["LLM classify<br/>+ verified quote"] --> A["Hand audit<br/>(60 items)"]
    end
    subgraph Features
        X["XBRL<br/>fundamentals"] --> FP["Feature panel<br/>feature_<br/>available_at"]
        R["FRED rates,<br/>spreads"] --> FP
        T["MD&A text<br/>(stretch)"] --> FP
    end
    A --> M["Purged walk-forward<br/>logit + GBM + calibration"]
    FP --> M
    M --> S["SignalResult"] --> P2["p2 verdict"]
```

## 5. Models

- **Baseline:** logistic regression on standardized structured features (L2, C chosen inside
  each training fold by inner time-ordered split).
- **Main:** `sklearn.ensemble.HistGradientBoostingClassifier`, shallow trees (max depth 3),
  early stopping on an inner validation block at the end of the training window.
- **Calibration:** Platt scaling (a fitted sigmoid) on the inner validation block, applied to the test
  block; isotonic regression only when that block holds at least 1,000 rows (it needs that many
  points to beat a two-parameter fit; see "Why these choices").
- **Reference models.** Two "no skill" references, both fit on the training fold:
  (1) the overall event frequency, and (2) a **naive history model**: event frequency by debt-size
  decile and by "had an event in the past 24 months". Large issuers refinance often, so beating the
  overall frequency is easy and uninformative; skill is claimed only against the naive history
  model. BSS in the verdict uses reference (2).

All hyperparameter choices are listed in the config and registered in the ledger; each
configuration actually run is a trial.

## 6. Validation (through p2 `evaluate_signal`)

- Splits: purged walk-forward, expanding window, 4-quarter test blocks, 6-month purge (walk-forward trains only on the past, so no embargo applies).
- Metrics: Brier score and Brier skill vs the naive history model (95 % moving-block bootstrap), log loss, AUC,
  calibration curve (10 bins), event rate by predicted-probability decile.
- Regime split: report the same metrics for test blocks in 2012–2021 (low rates) and 2022 onward
  (high rates).
- Incremental value of text (stretch): structured-only vs structured + text, same folds;
  difference in Brier with paired block bootstrap; reported whatever the sign.
- LLM look-ahead control (stretch): rerun text extraction with issuer names, tickers and dates
  masked; if the masked text features lose most of their incremental value, the gain is
  attributed to model memory, not text content.

## 7. Components and API

```
p3_predictive_signals/
  labels.py      candidate_filings, classify_candidates, build_labels, audit_sample
  features.py    one function per feature group -> panel with feature_available_at
  text.py        MD&A section extraction and LLM text features (stretch)
  models.py      fit_predict(train, test, config) for baseline and GBM, with calibration
  evaluate.py    walk-forward loop -> p2 SignalResult
  run.py         `uv run python -m p3_predictive_signals.run`
```

## 8. Tests

- `build_labels`: fixture filings with known dates produce the expected label windows;
  an event on the day of `decision_at` is not counted (strictly after).
- Features: coupon gap on a hand-computed fixture; maturity wall with missing schedule tags.
- `evaluate`: predictions exist only for test rows; every test row's training data respects purge
  (re-checked by p2's split check).
- Calibration: calibrated output is monotone in the raw score.

## 9. Limitations

- Issuer-level labels mix many bonds; a single small redemption counts the same as a large refinancing.
- 8-K coverage of redemptions is incomplete: some issuers announce calls only through the
  trustee or a press release not filed with the SEC; recall in the audit quantifies this.
- The coupon gap uses an implied average cost of debt, not bond-level coupons and call prices.
- Text features from LLMs can reflect the model's memory of later events; the masked control
  measures this but cannot remove it entirely.

## 10. Open decisions

- D4: text source (proposal: MD&A liquidity sections, which are complete and free).
- Horizon: 6 months (proposal) vs 12 months; changes purge and embargo accordingly.

## Why these choices

Each choice below is argued from what is fundamentally true about the problem, not from habit.
Where a number is a convention, the row says so and says what it trades off. "Revisit if" names
the evidence that would change the choice; a change goes in the journal and, for real
alternatives, a decision record.

| Choice | Reasoning from first principles | Revisit if |
|---|---|---|
| Issuer-quarter unit, decision 45 days after quarter end | 10-Qs are due 40 days after quarter end for larger filers and 45 for the rest, so at 45 days most quarters' fundamentals are public. Deciding earlier would use stale data; later would waste lead time. | Many issuers' 10-Qs arrive after day 45 (check in the data). |
| 6-month event horizon | Longer horizons give more positive labels (more power) but staler features and a longer purge; shorter horizons give too few events per quarter. Six months is about two reporting cycles, which is how far quarterly fundamentals plausibly see. | The event rate at 6 months is too low to train on (then 12 months, registered as a new family). |
| Rules first, LLM only for the ambiguous rest | Standard redemption notices use fixed wording, so a rule labels them exactly and for free. An LLM is needed only where wording varies; sending everything to it would multiply cost and add errors without adding accuracy. | Rule precision in the audit falls below 0.95. |
| Precision ≥ 0.9 before modelling | Label noise caps measurable skill and distorts calibration: with 10 % false positives, a perfect model still looks imperfect. Above about 90 % the distortion is small next to sampling error. | The model's skill is close enough to zero that label noise could explain it. |
| Audit 30 positives, 30 negatives, 30 non-candidates | With 0 errors in 30 items, the 95 % upper bound on the error rate is about 10 % (rule of three, 3/30). That is the precision the decision needs; recall needs the non-candidate stratum because missed events never become candidates. | The interval is too wide to decide (grow the sample to 60). |
| Reference model = naive history, not overall frequency | Large issuers refinance often. A model that only learns "large issuers refinance" beats the overall frequency easily; skill means beating what size and past behaviour already say. | Never; it is the definition of skill here. |
| Logistic baseline plus shallow trees (depth 3) | A few thousand issuer-quarters with a few hundred events: enough for two-way interactions (falling rates × high coupon) but not for deep trees, which would memorize issuers. The linear baseline shows whether interactions add anything at all. | The trees beat the baseline by nothing (keep the baseline). |
| Platt (sigmoid) calibration by default; isotonic with ≥ 1,000 validation rows | Isotonic regression fits a free-form step function and needs about a thousand points to beat a two-parameter sigmoid; the inner validation block holds a few hundred rows. Changed in this pass (§5): the first version used isotonic everywhere. | The validation block grows past 1,000 rows. |
| Bootstrap blocks = label horizon | Overlapping 6-month labels make neighbouring rows dependent over about one horizon; resampling single rows would understate the interval. | Never; it follows from the label definition. |
| Regime split at 2022 | Policy rates rose from near zero in 2022, which changes the incentive to refinance at its root (new debt became more expensive than old). A model that works only in one regime should be reported as such. | Never; it is a fixed historical break, set before results. |

## 11. Glossary

| Term | Definition | Plain language |
|---|---|---|
| Call / redemption | Issuer repays a bond before maturity, as allowed by its terms | The company pays the loan back early |
| Refinancing | Replacing existing debt with new debt, usually at different terms | Taking a new loan to pay off the old one |
| Call schedule / call price | Dates and prices at which a bond can be redeemed early | When and at what price early repayment is allowed |
| Tender offer | Offer to buy back bonds from holders | The company offers to buy its bonds back |
| Use of proceeds | Prospectus section saying what the new money is for | "We will use this money to …" |
| Maturity wall | Amount of debt coming due in a near window | A lump of debt due soon |
| Coupon gap | Current cost of the issuer's debt minus the rate it could borrow at today | How much it would save by refinancing |
| Rate regime | Period defined by the level of interest rates (e.g. near-zero vs higher) | Low-rate era vs high-rate era |
| Base rate | Overall frequency of the event | How often it happens on average |
| Logistic regression | Linear model of the log-odds of a binary outcome | Simple yes/no probability model |
| Gradient-boosted trees (GBM) | Ensemble of shallow decision trees fit sequentially to residual errors | Many small if-then rules added together |
| Early stopping | Stop adding trees when validation error stops improving | Stop training before it memorizes |
| Platt scaling | Calibration by fitting a sigmoid (two parameters) from raw scores to probabilities | Bends scores into honest probabilities with little data |
| Isotonic regression | Monotone, non-parametric mapping from scores to probabilities | Reshapes scores into honest probabilities |
| Calibration curve | Predicted probability vs observed frequency by bin | Do our 30 % predictions happen 30 % of the time? |
| Event rate by decile | Observed event rate in each tenth of predicted probability | Top 10 % most likely: how many actually did it? |
| Log loss | Average negative log-likelihood of the observed outcomes | Penalty that punishes confident wrong answers |
| Precision / recall | Share of flagged items that are correct / share of true items that were flagged | How clean / how complete our labels are |
| Nested model comparison | Comparing a model with and without a feature group on the same folds | Does adding text actually help? |
| Paired bootstrap | Resampling the same rows for two models to compare them | Error bars on the difference between two models |
| MD&A | Management's Discussion and Analysis section of 10-K / 10-Q | Management explains the numbers in words |
| Masked-entity control | Re-running with names and dates hidden to test whether an LLM relies on memorized outcomes | Hide the names so the model cannot cheat from memory |
| 424B2 / 424B5 | Final prospectus for a debt or securities offering | The document filed when a company sells new bonds |
| TTM | Trailing twelve months | The last year's total |
| Rule of three | With 0 events in n trials, the 95 % upper bound on the event rate is about 3/n | Seeing no errors in 30 checks still allows up to ~10 % |

Brier skill score, AUC, purge, embargo, walk-forward, label horizon and block bootstrap are
defined in the [Design 02 glossary](02_p2_validation_engine.md#12-glossary).
