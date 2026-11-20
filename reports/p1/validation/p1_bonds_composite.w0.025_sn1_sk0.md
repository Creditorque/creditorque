# Validation report — p1_bonds_composite.w0.025_sn1_sk0

**Verdict: REJECT**

- survivorship: 19.0% of eligible-then-exited entity-dates missing from the strategy universe

Hypothesis: Q5 − Q1 of the composite earns a positive net return on real bond excess returns (winsor 0.025, sector-neutral True, skip False)  
Module: `p1_systematic_credit` · family `p1_bonds_composite` · commit `214cc92`

## Bias checks

| Check | Status | Reason |
|---|---|---|
| return gaps | PASS | 175 consecutive periods, none missing |
| look-ahead (features) | PASS | all 35172 feature rows available at decision time |
| look-ahead (execution) | PASS | gross returns reproduce with a one-period execution lag |
| costs | PASS | net = gross − turnover × 30.0 bps one way |
| survivorship | FAIL | 19.0% of eligible-then-exited entity-dates missing from the strategy universe |
| implausible skill | PASS | largest mean rank IC -0.07 |
| delay canary | PASS | one period of extra delay keeps 116% of the per-period Sharpe |

## Metrics

| Metric | Value |
|---|---|
| sharpe_per_period | -0.283 |
| sharpe_ann | -0.759 |
| sharpe_ann_sqrt_q | -0.981 |
| gross_sharpe_ann | 0.197 |
| T | 175 |
| T_nan_dropped | 0 |
| pbo_matrix_rows | 175 |
| pbo_matrix_rows_unaligned | 0 |
| T_eff | 107.989 |
| rho1 | 0.024 |
| skew | -0.405 |
| kurtosis | 5.691 |
| psr0 | 0.002 |
| sr0 | 0.141 |
| dsr | 0.000 |
| dsr_project | 0.000 |
| n_trials | 8 |
| family_closed | True |
| provisional | False |
| zero_cost | False |
| n_trials_project | 24 |
| var_sr | 0.009 |
| var_sr_source | null floor |
| pbo | 0.131 |
| pbo_status | assessed |
| pbo_S | 16 |
| pbo_dropped_rows | 15 |
| pbo_median_corr | 0.669 |
| degradation_slope | -1.075 |
| turnover_ann | 5.944 |

## Family

8 trials registered, 8 completed. All registered trials count toward N.
