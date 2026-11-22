# Validation report — p1_bonds_groups.low_risk

**Verdict: REJECT**

- survivorship: 18.1% of eligible-then-exited entity-dates missing from the strategy universe

Hypothesis: Q5 − Q1 of the low_risk group earns a positive net return on real bond excess returns (winsor 0.01, sector-neutral True, skip True)  
Module: `p1_systematic_credit` · family `p1_bonds_groups` · commit `214cc92`

## Bias checks

| Check | Status | Reason |
|---|---|---|
| return gaps | PASS | 175 consecutive periods, none missing |
| look-ahead (features) | PASS | all 35771 feature rows available at decision time |
| look-ahead (execution) | PASS | gross returns reproduce with a one-period execution lag |
| costs | PASS | net = gross − turnover × 30.0 bps one way |
| survivorship | FAIL | 18.1% of eligible-then-exited entity-dates missing from the strategy universe |
| implausible skill | PASS | largest mean rank IC 0.04 |
| delay canary | PASS | one period of extra delay keeps 106% of the per-period Sharpe |

## Metrics

| Metric | Value |
|---|---|
| sharpe_per_period | -0.084 |
| sharpe_ann | -0.218 |
| sharpe_ann_sqrt_q | -0.291 |
| gross_sharpe_ann | 0.158 |
| T | 175 |
| T_nan_dropped | 0 |
| pbo_matrix_rows | 175 |
| pbo_matrix_rows_unaligned | 0 |
| T_eff | 99.600 |
| rho1 | 0.106 |
| skew | -0.736 |
| kurtosis | 7.246 |
| psr0 | 0.196 |
| sr0 | 0.106 |
| dsr | 0.026 |
| dsr_project | 0.001 |
| n_trials | 4 |
| family_closed | True |
| provisional | False |
| zero_cost | False |
| n_trials_project | 61 |
| var_sr | 0.010 |
| var_sr_source | null |
| pbo | 0.532 |
| pbo_status | assessed |
| pbo_S | 16 |
| pbo_dropped_rows | 15 |
| pbo_median_corr | -0.428 |
| degradation_slope | -0.163 |
| turnover_ann | 2.929 |

## Family

4 trials registered, 4 completed. All registered trials count toward N.
