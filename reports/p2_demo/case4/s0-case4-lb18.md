# Validation report — s0-case4-lb18

**Verdict: PASS**

- DSR 1.00 >= 0.95
- PBO 0.22 < 0.5

Hypothesis: Quality, 18-month average  
Module: `p2_demo` · family `case4` · commit `91914b9`

## Bias checks

| Check | Status | Reason |
|---|---|---|
| return gaps | PASS | 240 consecutive periods, none missing |
| look-ahead (features) | PASS | all 96000 feature rows available at decision time |
| look-ahead (execution) | PASS | gross returns reproduce with a one-period execution lag |
| costs | PASS | net = gross − turnover × 30.0 bps one way |
| survivorship | PASS | 0.0% of eligible-then-exited entity-dates missing from the strategy universe |
| implausible skill | PASS | largest mean rank IC 0.00 |
| delay canary | PASS | one period of extra delay keeps 97% of the per-period Sharpe |

## Metrics

| Metric | Value |
|---|---|
| sharpe_per_period | 0.343 |
| sharpe_ann | 1.365 |
| sharpe_ann_sqrt_q | 1.190 |
| gross_sharpe_ann | 1.383 |
| T | 240 |
| T_nan_dropped | 0 |
| pbo_matrix_rows | 240 |
| pbo_matrix_rows_unaligned | 0 |
| T_eff | 240.000 |
| rho1 | -0.070 |
| skew | 0.382 |
| kurtosis | 2.786 |
| psr0 | 1.000 |
| sr0 | 0.094 |
| dsr | 1.000 |
| dsr_project | 1.000 |
| n_trials | 8 |
| family_closed | True |
| provisional | False |
| zero_cost | False |
| n_trials_project | 8 |
| var_sr | 0.004 |
| var_sr_source | null floor |
| pbo | 0.223 |
| pbo_status | assessed |
| pbo_S | 16 |
| pbo_dropped_rows | 0 |
| pbo_median_corr | 0.806 |
| degradation_slope | -0.941 |
| turnover_ann | 1.104 |

## Family

8 trials registered, 8 completed. All registered trials count toward N.
