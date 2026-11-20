# Validation report — s0-case2

**Verdict: REJECT**

- survivorship: 100.0% of eligible-then-exited entity-dates missing from the strategy universe

Hypothesis: High-yield quintile earns its carry  
Module: `p2_demo` · family `case2` · commit `b2f3c34`

## Bias checks

| Check | Status | Reason |
|---|---|---|
| return gaps | PASS | 240 consecutive periods, none missing |
| look-ahead (features) | PASS | all 67096 feature rows available at decision time |
| look-ahead (execution) | PASS | gross returns reproduce with a one-period execution lag |
| costs | PASS | net = gross − turnover × 30.0 bps one way |
| survivorship | FAIL | 100.0% of eligible-then-exited entity-dates missing from the strategy universe |
| implausible skill | PASS | largest mean rank IC -0.00 |
| delay canary | PASS | one period of extra delay keeps 85% of the per-period Sharpe |

## Metrics

| Metric | Value |
|---|---|
| sharpe_per_period | 0.203 |
| sharpe_ann | 0.720 |
| sharpe_ann_sqrt_q | 0.703 |
| gross_sharpe_ann | 0.898 |
| T | 240 |
| T_nan_dropped | 0 |
| pbo_matrix_rows | 240 |
| pbo_matrix_rows_unaligned | 0 |
| T_eff | 240.000 |
| rho1 | 0.024 |
| skew | 0.216 |
| kurtosis | 3.095 |
| psr0 | 0.999 |
| sr0 | 0.000 |
| dsr | 0.999 |
| dsr_project | 0.999 |
| n_trials | 1 |
| family_closed | True |
| provisional | False |
| zero_cost | False |
| n_trials_project | 1 |
| var_sr | 0.004 |
| var_sr_source | null |
| pbo | – |
| pbo_status | too few trials |
| pbo_S | 16 |
| pbo_dropped_rows | – |
| pbo_median_corr | – |
| degradation_slope | – |
| turnover_ann | 2.351 |

## Family

1 trials registered, 1 completed. All registered trials count toward N.
