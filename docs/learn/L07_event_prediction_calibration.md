# L07 — Event prediction and calibration

Version 0.1 · Used by: p3 · Design: [04](../design/04_p3_predictive_signals.md) · Builds on: [L01](L01_point_in_time.md), [L03](L03_purged_cv.md)

## 1. The question

A model says an issuer has a 30 % chance of redeeming or refinancing debt in the next six
months. What would make that number right, how do you score it against what happened, and what
is it compared with before anyone calls it skill?

## 2. Intuition first

A forecast of a yes/no event is a probability, not a verdict. It is judged by two things that
can be checked separately:

- **Calibration:** of all the times the model said 30 %, did the event happen about 30 % of the
  time? A weather forecaster who says "30 % rain" on 100 days should see rain on about 30.
- **Discrimination:** does the model give higher numbers to the cases where the event happens?
  A forecaster who says 30 % every day is calibrated if it rains on 30 % of days, but tells you
  nothing about which days.

A model needs both. A single score, the Brier score, mixes them: the mean squared gap between
the probability and the outcome (1 or 0). Lower is better, and it rewards honest numbers: you
cannot improve your expected Brier score by saying 50 % when you believe 30 %.

The score alone means little, because some events are easy to forecast from things everyone
already knows. Large issuers with many bonds refinance often, so "big issuer, refinanced before"
already predicts a lot. Skill is how much a model beats a **reference** forecast that uses only
that obvious information. The reference is part of the claim.

```mermaid
flowchart BT
    O["Outcomes (1 / 0)<br/>labelled strictly after the decision time"]
    P["Model probabilities<br/>from data available at the decision time"]
    R["Reference probabilities<br/>size decile x past event, fit on training rows"]
    B["Brier score of each"]
    S["Brier skill score<br/>1 - model / reference"]
    C["Calibration curve<br/>and event rate by decile"]
    O --> B
    P --> B
    R --> B
    B --> S
    P --> C
    O --> C
```

## 3. Precise version

For `n` forecasts `p_i` in [0, 1] and outcomes `y_i` in {0, 1}:

| Quantity | Definition | Range, best |
|---|---|---|
| Base rate | `ȳ = (1/n) Σ y_i` | — |
| Brier score | `BS = (1/n) Σ (p_i − y_i)²` | [0, 1], 0 |
| Brier skill score | `BSS = 1 − BS_model / BS_reference` | (−∞, 1], 1; 0 = no better than the reference |
| Log loss | `−(1/n) Σ [y_i ln p_i + (1 − y_i) ln(1 − p_i)]` | [0, ∞), 0 |
| AUC | Probability that a random event case gets a higher `p` than a random non-event case (ties count ½) | [0, 1], 1; 0.5 = random |
| Calibration curve | Bin forecasts (10 bins); plot mean `p` against the observed rate in each bin | On the diagonal |

- **Proper scoring rule.** The Brier score and the log loss are minimised in expectation only by
  forecasting the true probability. So a model tuned on them is pushed towards honest numbers.
  AUC is not proper: it depends only on the order of the forecasts, so any increasing transform
  of `p` keeps the same AUC.
- **Brier of the base rate.** Forecasting `ȳ` for everyone gives `BS = ȳ (1 − ȳ)`. A rare event
  (`ȳ` = 5 %) gives `BS = 0.0475` with no skill at all, so a small Brier score is not by itself
  good; only the skill score against a stated reference is.
- **Recalibration.** A model's raw scores can rank well and still be miscalibrated (boosted trees
  often push probabilities towards 0 and 1). A recalibration map fitted on held-out rows fixes
  that without changing the order:
  - *Platt scaling* fits `p = 1 / (1 + exp(a·s + b))` to the raw score `s` (two parameters);
  - *isotonic regression* fits any non-decreasing step function, which needs far more rows
    (design 04 uses it only with at least 1,000 validation rows).
- **Overlapping labels.** With a 6-month horizon and quarterly decisions, the label windows of an
  issuer's neighbouring quarters overlap: one refinancing can make two or three rows positive.
  The rows are not independent, so:
  - training rows whose label window overlaps the test period are purged (L03);
  - error bars come from a *block* bootstrap with blocks at least one horizon long, not from
    resampling single rows, which would make the interval too narrow.

## 4. Worked example

Ten issuer-quarters, three events. A model, and a naive reference that knows only "large issuer"
(training-fold event rate 0.5) or "small issuer" (0.2):

| Row | Large? | Event `y` | Model `p` | `(p − y)²` | Reference `r` | `(r − y)²` |
|---|---|---|---|---|---|---|
| 1 | yes | 1 | 0.6 | 0.16 | 0.5 | 0.25 |
| 2 | no | 0 | 0.2 | 0.04 | 0.2 | 0.04 |
| 3 | no | 0 | 0.1 | 0.01 | 0.2 | 0.04 |
| 4 | yes | 1 | 0.5 | 0.25 | 0.5 | 0.25 |
| 5 | no | 0 | 0.3 | 0.09 | 0.2 | 0.04 |
| 6 | no | 0 | 0.1 | 0.01 | 0.2 | 0.04 |
| 7 | no | 0 | 0.2 | 0.04 | 0.2 | 0.04 |
| 8 | yes | 1 | 0.7 | 0.09 | 0.5 | 0.25 |
| 9 | yes | 0 | 0.4 | 0.16 | 0.5 | 0.25 |
| 10 | no | 0 | 0.1 | 0.01 | 0.2 | 0.04 |

- Model: `BS = 0.86 / 10 = 0.086`.
- Base rate 0.3: `BS = 0.3 × 0.7 = 0.21`, so against the base rate `BSS = 1 − 0.086 / 0.21 = 0.59`.
- Naive reference: `BS = 1.24 / 10 = 0.124`, so `BSS = 1 − 0.086 / 0.124 = 0.31`.
- AUC = 1.0: every event row (0.6, 0.5, 0.7) scores above every non-event row (at most 0.4).

The same model has skill 0.59 or 0.31 depending on the reference. Half of its apparent skill over
the base rate is knowing which issuers are large, which the naive reference already knows. Design
04 claims skill only against the naive reference. With ten rows none of this is significant; the
example shows the arithmetic, not evidence.

## 5. In this repository

- p3 (design 04): issuer-quarter rows, `decision_at` 45 days after quarter end, label = a
  redemption or refinancing filing accepted in `(decision_at, decision_at + 182 days]`.
- Reference = naive history model (debt-size decile × event in the past 24 months), fit on each
  training fold only.
- Validation goes through p2: purged walk-forward, Brier skill with a moving-block bootstrap,
  calibration curve (10 bins), event rate by predicted decile, low-rate and high-rate test
  blocks reported apart.

## 6. Common mistakes

- **Comparing with the base rate only.** Skill against the overall frequency is easy when the
  event depends on size. State the reference and why.
- **Judging a probability model by accuracy at 0.5.** With a 20 % event rate, "never" is 80 %
  accurate. Accuracy throws away the probability.
- **Calibrating on the test rows.** The recalibration map is a fitted model; fit it on a
  validation block inside the training window.
- **Reading AUC as calibration.** AUC is unchanged if every probability is halved; the Brier
  score is not.
- **Ignoring overlap.** Overlapping label windows make neighbouring rows near-copies; random
  K-fold or row bootstrap leaks and overstates certainty.
- **Labels from the future.** The label filing must be accepted strictly after `decision_at`, and
  features strictly before, by acceptance time, not period end (L01).

## 7. Check yourself

1. Why can a forecaster not lower the expected Brier score by reporting 50 % when they believe
   30 %? *(Expected score at report `q` with true `p` is `p(1−q)² + (1−p)q²`, minimised at `q = p`.)*
2. An event has a 5 % base rate. A model has `BS = 0.045`. Is that good? *(Base-rate forecasting
   gives 0.0475; BSS ≈ 0.05 against the base rate, before any stronger reference.)*
3. Halve every forecast in the worked example. Which of BS, log loss and AUC change? *(BS and log
   loss change; AUC stays 1.0.)*
4. Why must bootstrap blocks be at least one label horizon long? *(Rows within a horizon share
   outcomes; shorter blocks treat dependent rows as independent and narrow the interval.)*
5. Why fit Platt scaling rather than isotonic regression on a 300-row validation block? *(Two
   parameters can be estimated from a few hundred rows; a free step function overfits them.)*

## 8. What building it taught me

- **A missing value can leak.** The look-ahead check compares timestamps, and a missing feature
  has none. Equity returns were missing exactly for issuers whose ticker no longer exists, and
  these are often issuers that were acquired, an event that triggers a tender. The question to
  ask of every feature is "why is this missing?", not only "when was it known?" (ADR-0025).
- **The reference does most of the work.** Size and "had an event in the past 24 months" already
  improve the Brier score by 7 % over the overall rate. The model adds 2.8 % on top, mostly from
  the same history as a count rather than yes/no. Skill against the overall rate (9.8 %) would
  have looked three times larger and meant much less.
- **A coefficient is not an importance.** The logit's 10-year yield coefficient kept its sign in
  all 11 folds, yet shuffling the rate features changed nothing measurable. Permutation
  importance asks what the fitted model loses on unseen rows when a feature's link to the label
  is broken; shuffle correlated features together, and remember that a feature constant across
  issuers at each date can only be shuffled across dates.
- **Ranking and calibration are separate.** Platt scaling cannot change AUC (0.737); it only
  moves the probabilities so the top decile's predicted rate matches its 37 % observed rate.

## 9. Revision log

- 0.1 (20261120): first version, written before p3 is built.
- 0.2 (20261120): section 8 from the structured model run (ADR-0024, ADR-0025).
- 0.3 (20261121): coefficient vs permutation importance (F49).

## References

- Brier, G. W. (1950). Verification of forecasts expressed in terms of probability. *Monthly
  Weather Review* 78(1).
- Gneiting, T. and Raftery, A. E. (2007). Strictly proper scoring rules, prediction, and
  estimation. *JASA* 102(477).
- Niculescu-Mizil, A. and Caruana, R. (2005). Predicting good probabilities with supervised
  learning. *ICML*.
- Platt, J. (1999). Probabilistic outputs for support vector machines. *Advances in Large Margin
  Classifiers*.
