# Validation report — p1_bonds_groups.value

**Verdict: REJECT**

- survivorship: 18.1% of eligible-then-exited entity-dates missing from the strategy universe

Hypothesis: Q5 − Q1 of the value group earns a positive net return on real bond excess returns (winsor 0.01, sector-neutral True, skip True)  
Module: `p1_systematic_credit` · family `p1_bonds_groups` · commit `214cc92`

## Bias checks

| Check | Status | Reason |
|---|---|---|
| return gaps | PASS | 175 consecutive periods, none missing |
| look-ahead (features) | PASS | all 35340 feature rows available at decision time |
| look-ahead (execution) | PASS | gross returns reproduce with a one-period execution lag |
| costs | PASS | net = gross − turnover × 30.0 bps one way |
| survivorship | FAIL | 18.1% of eligible-then-exited entity-dates missing from the strategy universe |
| implausible skill | PASS | largest mean rank IC 0.06 |
| delay canary | PASS | one period of extra delay keeps 99% of the per-period Sharpe |

## Metrics

| Metric | Value |
|---|---|
| sharpe_per_period | -0.057 |
| sharpe_ann | -0.162 |
| sharpe_ann_sqrt_q | -0.197 |
| gross_sharpe_ann | 0.228 |
| T | 175 |
| T_nan_dropped | 0 |
| pbo_matrix_rows | 175 |
| pbo_matrix_rows_unaligned | 0 |
| T_eff | 96.133 |
| rho1 | 0.291 |
| skew | -1.423 |
| kurtosis | 16.760 |
| psr0 | 0.282 |
| sr0 | 0.108 |
| dsr | 0.048 |
| dsr_project | 0.001 |
| n_trials | 4 |
| family_closed | True |
| provisional | False |
| zero_cost | False |
| n_trials_project | 61 |
| var_sr | 0.011 |
| var_sr_source | null |
| pbo | 0.532 |
| pbo_status | assessed |
| pbo_S | 16 |
| pbo_dropped_rows | 15 |
| pbo_median_corr | -0.428 |
| degradation_slope | -0.163 |
| turnover_ann | 3.554 |

## Family

4 trials registered, 4 completed. All registered trials count toward N.
