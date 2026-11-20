# Validation report — p1_bonds_composite.w0.025_sn1_sk1

**Verdict: REJECT**

- survivorship: 19.2% of eligible-then-exited entity-dates missing from the strategy universe

Hypothesis: Q5 − Q1 of the composite earns a positive net return on real bond excess returns (winsor 0.025, sector-neutral True, skip True)  
Module: `p1_systematic_credit` · family `p1_bonds_composite` · commit `214cc92`

## Bias checks

| Check | Status | Reason |
|---|---|---|
| return gaps | PASS | 175 consecutive periods, none missing |
| look-ahead (features) | PASS | all 35343 feature rows available at decision time |
| look-ahead (execution) | PASS | gross returns reproduce with a one-period execution lag |
| costs | PASS | net = gross − turnover × 30.0 bps one way |
| survivorship | FAIL | 19.2% of eligible-then-exited entity-dates missing from the strategy universe |
| implausible skill | PASS | largest mean rank IC -0.07 |
| delay canary | PASS | one period of extra delay keeps 187% of the per-period Sharpe |

## Metrics

| Metric | Value |
|---|---|
| sharpe_per_period | -0.344 |
| sharpe_ann | -0.917 |
| sharpe_ann_sqrt_q | -1.193 |
| gross_sharpe_ann | 0.195 |
| T | 175 |
| T_nan_dropped | 0 |
| pbo_matrix_rows | 175 |
| pbo_matrix_rows_unaligned | 0 |
| T_eff | 103.781 |
| rho1 | 0.042 |
| skew | -0.789 |
| kurtosis | 7.599 |
| psr0 | 0.000 |
| sr0 | 0.144 |
| dsr | 0.000 |
| dsr_project | 0.000 |
| n_trials | 8 |
| family_closed | True |
| provisional | False |
| zero_cost | False |
| n_trials_project | 26 |
| var_sr | 0.010 |
| var_sr_source | null floor |
| pbo | 0.131 |
| pbo_status | assessed |
| pbo_S | 16 |
| pbo_dropped_rows | 15 |
| pbo_median_corr | 0.669 |
| degradation_slope | -1.075 |
| turnover_ann | 6.564 |

## Family

8 trials registered, 8 completed. All registered trials count toward N.
