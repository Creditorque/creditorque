# L03 — Time-series cross-validation: purging and embargo

Version 0.2 · Used by: p2, p3 · Design: [02 §5.2](../design/02_p2_validation_engine.md)

## 1. The question

When a model is tested on data it was not trained on, how can the test still be contaminated?

## 2. Intuition first

A teacher writes an exam, then hands out practice sheets. If some practice questions are the exam
questions in disguise, high exam scores prove nothing. Ordinary cross-validation shuffles rows into
"practice" and "exam" at random. With financial data that is exactly the disguised-question problem:

- **Labels look forward.** A label like "did the issuer refinance within 6 months?" computed on
  2016-10-31 is about events up to 2017-04-30. If the test period starts 2017-01-01, that training
  row already contains part of the test period's answer.
- **Neighbours resemble each other.** Leverage in March looks like leverage in February. A training
  row just after the test period is nearly a copy of the last test rows.

Purging removes the first kind of contamination; embargo removes the second.

## 3. Precise version

Each row `i` has a decision time `t_i` and a label interval `[label_start_i, label_end_i]`,
with `label_start_i ≥ t_i`. For a test block spanning `[t_a, t_b]`:

- **Purge:** drop training rows whose label interval intersects `[t_a, t_b]`.
- **Embargo:** drop training rows with `label_start` in `(t_b, t_b + h]`, where `h` is the embargo length.
- **Walk-forward:** train only on rows before the test block (after purging), test, move forward.
  It never trains on the future, at the cost of fewer training rows early on.
- **Purged k-fold:** contiguous folds in time order; each fold is the test block once, training on
  the rest after purge and embargo. It uses more data, and some training data comes after the test period.

```mermaid
gantt
    title One test fold, 6-month labels, 6-month embargo
    dateFormat YYYY-MM
    axisFormat %Y
    section Training
    Kept                                 :done,   a, 2012-01, 2016-07
    Purged (labels reach into the test)  :crit,   b, 2016-07, 2017-01
    Embargoed (too similar to the test)  :crit,   c, 2019-01, 2019-07
    Kept                                 :done,   d, 2019-07, 2024-12
    section Test
    Test block                           :active, e, 2017-01, 2019-01
```

## 4. Worked example

Monthly decisions, 6-month event labels, test block January 2017 to December 2018.

| Training row decision | Label window | Overlaps test? | Action |
|---|---|---|---|
| 2016-06-30 | 2016-07 to 2016-12 | no | keep |
| 2016-08-31 | 2016-09 to 2017-02 | yes, Jan–Feb 2017 | purge |
| 2016-12-30 | 2017-01 to 2017-06 | yes | purge |
| 2019-02-28 | 2019-03 to 2019-08 | no, but within 6 months after the test | embargo |
| 2019-08-30 | 2019-09 to 2020-02 | no | keep |

With shuffled 5-fold CV, about 80 % of the rows next to each test row sit in training. With
6-month overlapping labels, a large share of training rows carry part of the test answers. The
measured accuracy can look excellent and mean nothing. That is demo case 3 in Design 02 §8.

## 5. In this repository

- `p2_research_validation/splits.py`: `WalkForward`, `PurgedKFold`; the label horizon is a constructor
  argument, so the purge length is visible in code, not only in prose.
- `check_splits`: p2 re-derives from each prediction's fold and the label panel whether any training
  row leaked, instead of trusting the caller's split.
- p3 uses purged walk-forward with a 6-month purge; walk-forward needs no embargo (question 2 below).

## 6. Common mistakes

- `train_test_split(shuffle=True)` or `KFold(shuffle=True)` on time-indexed data.
- Purging by decision time instead of by label interval.
- Fitting a scaler, encoder or imputer on all rows before splitting.
- Tuning hyperparameters on the test block, which then is no longer a test.
- Forgetting that the horizon defines the purge: change the label horizon, change the purge.

## 7. Check yourself

<details><summary>1. Your label is the next 1-month return and you rebalance monthly. Do you need purging?</summary>

Barely: each label ends before the next decision, so label intervals of adjacent rows do not
overlap. A small embargo still helps if features are persistent. With a 12-month return label at
monthly frequency you would need to purge 11 months.
</details>

<details><summary>2. Why does walk-forward not need an embargo after the test block?</summary>

It never trains on data after the test block, so there is nothing after it to embargo.
</details>

## 8. What building it taught me

**1. The test block is longer than its decision dates.** I drew the test block from its first to
its last decision date. But the last test rows' labels run one horizon further, so a training row
just after the block can share label months with the test answers. The implementation defines the
test span from the earliest `label_start` to the latest `label_end` of the test rows; purging
against that span is what makes the check exact.

**2. "Which rows trained this fold?" cannot be recovered from the predictions.** The design passed
only a fold number per prediction. Checking for leakage needs the training indices that were
actually used, so the contract now carries them (`SignalResult.splits`).

**3. Shuffled CV on overlapping labels is not a little optimistic; it is absurd.** Demo case 3 asks
a nearest-neighbour model on (issuer, date) to predict default within 12 months. With shuffled
5-fold CV its AUC is 1.00: neighbouring months of the same issuer, in training, already contain
the answer. The split check finds about 365,000 overlapping training rows across the 5 folds.

## 9. Revision log

| Version | Date | Change |
|---|---|---|
| 0.1 | 20261119 | First version, written before building p2 |
| 0.2 | 20261120 | Section 8 written from the first p2 build and demo run |

## References

- López de Prado, M. (2018). *Advances in Financial Machine Learning*, chapter 7. Wiley.
