# p3 charts

Produced by `uv run python -m p3_predictive_signals.run --step figures`. The step reads only the
stored outputs: `data/p3/predictions.parquet` (out-of-fold, family `p3_events_v1`) and the
`model` and `importance` summaries. It fits nothing, so no trial is added. Rerunning it on the
same inputs writes identical files.

The reference ("naive history") is grey. The logit is blue and the GBM orange.

## Skill against both yardsticks

![Brier skill with bootstrap 95 % intervals](skill.svg)

Both trials beat the naive history. The logit only just does: the lower bound of its interval is
0.000. The skill against the past base rate is larger mainly because the reference already
beats the base rate (reference vs overall rate: 0.072).

## Skill by test block

![Brier skill against the naive history per test block](skill_by_fold.svg)

The skill is not steady over time:
- **Blocks above 0:** 9 of 11 for the GBM, 8 of 11 for the logit.
- **2022 and 2023 blocks:** about 0.075 each, much of the total.
- **Last block:** one decision, 500 rows. It is below 0 for both models.

This chart describes when the skill appeared. It does not explain why. It is read together
with the regime split pre-registered as M5.

## Calibration

![Observed event rate against mean prediction by score decile](calibration.svg)

The largest gap between the mean prediction and the observed rate in a decile:

| Score | Largest gap | Deciles outside the 95 % binomial interval |
|---|---|---|
| GBM | 0.019 | 1 of 10 |
| logit | 0.033 | 5 of 10 |
| reference | 0.040 | 4 of 10 |

The reference has about 20 distinct values, so tied rows are split into deciles by row order
(time order); its count partly reflects that split.

The logit underpredicts the 7th decile (0.118 predicted, 0.151 observed) and overpredicts the
top decile (0.403 predicted, 0.373 observed).

## Event rate by score decile

![Observed event rate per score decile](deciles.svg)

The reference has about 20 cells, so its deciles are coarse: its top three deciles all sit near
26 %. Both models spread the rate from 3 % in the bottom decile to 37 % in the top.

## Permutation importance

![Rise in Brier score when a feature group is shuffled](importance.svg)

Each bar is the rise in Brier score when the group is shuffled within each test block. Whiskers
show the 2.5–97.5 % range over the 20 repeats. The label gives the rise and the number of folds
in which it is above 0.

The rate group is equal for every issuer at a decision, so its importance is understated by
construction. The full table and reading notes are in [`../importance/report.md`](../importance/report.md).
