# p3 charts

Produced by `uv run python -m p3_predictive_signals.run --step figures`. The step reads only the
stored outputs: `data/p3/predictions.parquet` (out-of-fold, family `p3_events_v1`) and the
`model` and `importance` summaries. It fits nothing, so no trial is added. Rerunning it on the
same inputs writes identical files.

The reference ("naive history") is grey. The logit is blue and the GBM orange.

## Skill against both yardsticks

![Brier skill with bootstrap 95 % intervals](skill.svg)

Both trials beat the naive history. The logit only just does: the lower bound of its interval is
0.000 with p2's bootstrap seed, and slightly below 0 (−0.001) with seeds 1 to 4
(`bss_lower_by_seed_block2`). Its PASS was
fragile, and under the v1.1 signal test (ADR-0033) it is REJECT: p = 0.042 when rows are
clustered by issuer, 0.026 over 20 time blocks, against a limit of 0.025. The GBM's lower bound stays between 0.016 and 0.023 across
bootstrap blocks of 1 to 8 decisions (`../diagnostics/summary.json`). The skill against the past
base rate is larger mainly because the reference already beats the base rate (reference vs
overall rate: 0.072).

## Skill by test block

![Brier skill against the naive history per test block](skill_by_fold.svg)

The skill is not steady over time:
- **Blocks above 0:** 9 of 11 for the GBM, 8 of 11 for the logit.
- **2022 and 2023 blocks:** GBM 0.075 and 0.074, logit 0.081 and 0.058. Without them the logit's skill is 0.004 and the
  GBM's 0.020, so the logit leans on these two years and the GBM does not.
- **Last block:** one decision, 500 rows. It is below 0 for both models.

This chart describes when the skill appeared. It does not explain why. It is read together
with the regime split pre-registered as M5. Per-regime intervals (date-block bootstrap):

| Regime | Logit | GBM |
|---|---|---|
| 2016–2021 (24 decisions) | 0.006 [−0.009, 0.023] | 0.021 [0.006, 0.038] |
| 2022–2026 (17 decisions) | 0.030 [0.002, 0.064] | 0.043 [0.021, 0.070] |

## Level or ranking

A Brier gain can come from predicting a test block's overall event rate better, or from ordering
issuers better. To separate them, the reference is shifted by one constant in log-odds so its
mean in each block equals the model's (no labels used). What skill survives is ranking.

| | Logit | GBM |
|---|---|---|
| Skill against the reference | 0.0136 | 0.0284 |
| Skill against the mean-matched reference | 0.0032 | 0.0245 |
| Test blocks with AUC above the reference's | 10 of 11 | 10 of 11 |

- **GBM:** most of its gain is ranking. Its rate part is large in 2020 (0.049 falls to 0.007)
  and 2022 (0.075 to 0.035).
- **Logit:** most of its gain is the event rate, which rests on 11 test blocks, so it is weak
  evidence.
- **The reference's own noise:** its 20 cell rates are estimates, which hands any model about
  0.0014 of skill for free (`reference_noise_free_skill`; the null test in
  `tests/p3/test_models.py` shows the effect on synthetic data). The logit's ranking part
  (0.003) is about twice that.

Per-block numbers are in `../diagnostics/summary.json`.

## Calibration

![Observed event rate against mean prediction by score decile](calibration.svg)

The largest gap between the mean prediction and the observed rate in a decile:

| Score | Largest gap | Deciles whose mean prediction is outside the 95 % interval |
|---|---|---|
| GBM | 0.019 | 1 of 10 |
| logit | 0.033 | 1 of 10 |
| reference | 0.040 | 3 of 10 |

The intervals come from resampling blocks of 2 decision dates (1,000 draws), because rows at one
decision share a rate environment. An earlier version used a binomial interval, which treats
every row as independent; it was narrower and counted 5 and 4 deciles outside for the logit
and the reference.

The reference has about 20 distinct values per fold (226 pooled over the 11 folds), so tied rows
are split into deciles by row order (time order); its count partly reflects that split.

The logit underpredicts the 7th decile (0.118 predicted, 0.151 observed) and overpredicts the
top decile (0.403 predicted, 0.373 observed).

## Event rate by score decile

![Observed event rate per score decile](deciles.svg)

The reference has about 20 cells, so its deciles are coarse: its top three deciles all sit near
26 %. Both models spread the rate from 3 % in the bottom decile to 37 % in the top.

## Precision and recall

![Precision–recall curves](precision_recall.svg)

The target is binary, but the trials are judged on probabilities, so no cutoff is part of the
design. This chart shows the trade-off a cutoff would give. Precision at 50 % recall comes from
`--step diagnostics`. The dashed line is a random
ranking: precision equals the event rate, 13.2 %.

| Score | Average precision | Precision, top 5 % | Precision, top 10 % | Precision at 50 % recall |
|---|---|---|---|---|
| reference | 0.236 | 0.269 | 0.269 | 0.26 |
| logit | 0.307 | 0.433 | 0.373 | 0.28 |
| GBM | 0.310 | 0.414 | 0.374 | 0.31 |

Reading the table:
- **The models against the reference:** both rank the top of the list better. In the top 10 %,
  37 % of the flags are events, against 27 % for the reference and 13 % at random.
- **Tied reference scores:** the reference's top 5 % and top 10 % sit inside one tied cell, so
  both show that cell's rate, with ties split by row order.
- **Label noise:** the audit found 13 of 15 rule-labelled events correct (a small sample), so a
  few labels are likely wrong. This chart does not measure how much that lowers precision.

## Permutation importance

![Rise in Brier score when a feature group is shuffled](importance.svg)

Each bar is the rise in Brier score when the group is shuffled within each test block. Whiskers
show the 2.5–97.5 % range over the 20 repeats. The label gives the rise and the number of folds
in which it is above 0.

The rate group is equal for every issuer at a decision, so its importance is understated by
construction. The full table and reading notes are in [`../importance/report.md`](../importance/report.md).
