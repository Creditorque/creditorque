# Validation report — p1_bonds_groups.momentum

**Verdict: REJECT**

- survivorship: 23.0% of eligible-then-exited entity-dates missing from the strategy universe

Hypothesis: Q5 − Q1 of the momentum group earns a positive net return on real bond excess returns (winsor 0.01, sector-neutral True, skip True)  
Module: `p1_systematic_credit` · family `p1_bonds_groups` · commit `214cc92`

## Bias checks

| Check | Status | Reason |
|---|---|---|
| return gaps | PASS | 175 consecutive periods, none missing |
| look-ahead (features) | PASS | all 34237 feature rows available at decision time |
| look-ahead (execution) | PASS | gross returns reproduce with a one-period execution lag |
| costs | PASS | net = gross − turnover × 30.0 bps one way |
| survivorship | FAIL | 23.0% of eligible-then-exited entity-dates missing from the strategy universe |
| implausible skill | PASS | largest mean rank IC -0.00 |
| delay canary | PASS | one period of extra delay keeps 130% of the per-period Sharpe |

## Metrics

| Metric | Value |
|---|---|
| sharpe_per_period | -0.302 |
| sharpe_ann | -1.166 |
| sharpe_ann_sqrt_q | -1.045 |
| gross_sharpe_ann | 0.224 |
| T | 175 |
| T_nan_dropped | 0 |
| pbo_matrix_rows | 175 |
| pbo_matrix_rows_unaligned | 0 |
| T_eff | 91.960 |
| rho1 | 0.311 |
| skew | 0.740 |
| kurtosis | 10.133 |
| psr0 | 0.008 |
| sr0 | 0.110 |
| dsr | 0.001 |
| dsr_project | 0.000 |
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
| turnover_ann | 9.652 |

## Family

4 trials registered, 4 completed. All registered trials count toward N.
