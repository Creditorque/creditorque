# Validation report — p1_bonds_groups.quality

**Verdict: REJECT**

- survivorship: 25.4% of eligible-then-exited entity-dates missing from the strategy universe

Hypothesis: Q5 − Q1 of the quality group earns a positive net return on real bond excess returns (winsor 0.01, sector-neutral True, skip True)  
Module: `p1_systematic_credit` · family `p1_bonds_groups` · commit `214cc92`

## Bias checks

| Check | Status | Reason |
|---|---|---|
| return gaps | PASS | 175 consecutive periods, none missing |
| look-ahead (features) | PASS | all 34382 feature rows available at decision time |
| look-ahead (execution) | PASS | gross returns reproduce with a one-period execution lag |
| costs | PASS | net = gross − turnover × 30.0 bps one way |
| survivorship | FAIL | 25.4% of eligible-then-exited entity-dates missing from the strategy universe |
| implausible skill | PASS | largest mean rank IC -0.07 |
| delay canary | PASS | no positive edge to test (Sharpe -0.12) |

## Metrics

| Metric | Value |
|---|---|
| sharpe_per_period | -0.236 |
| sharpe_ann | -0.715 |
| sharpe_ann_sqrt_q | -0.818 |
| gross_sharpe_ann | -0.398 |
| T | 175 |
| T_nan_dropped | 0 |
| pbo_matrix_rows | 175 |
| pbo_matrix_rows_unaligned | 0 |
| T_eff | 135.448 |
| rho1 | 0.021 |
| skew | 0.235 |
| kurtosis | 5.198 |
| psr0 | 0.005 |
| sr0 | 0.091 |
| dsr | 0.000 |
| dsr_project | 0.000 |
| n_trials | 4 |
| family_closed | True |
| provisional | False |
| zero_cost | False |
| n_trials_project | 24 |
| var_sr | 0.007 |
| var_sr_source | null |
| pbo | 0.532 |
| pbo_status | assessed |
| pbo_S | 16 |
| pbo_dropped_rows | 15 |
| pbo_median_corr | -0.428 |
| degradation_slope | -0.163 |
| turnover_ann | 2.394 |

## Family

4 trials registered, 4 completed. All registered trials count toward N.
