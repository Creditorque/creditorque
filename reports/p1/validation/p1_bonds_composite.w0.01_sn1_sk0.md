# Validation report — p1_bonds_composite.w0.01_sn1_sk0

**Verdict: REJECT**

- survivorship: 19.0% of eligible-then-exited entity-dates missing from the strategy universe

Hypothesis: Q5 − Q1 of the composite earns a positive net return on real bond excess returns (winsor 0.01, sector-neutral True, skip False)  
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
| delay canary | PASS | one period of extra delay keeps 112% of the per-period Sharpe |

## Metrics

| Metric | Value |
|---|---|
| sharpe_per_period | -0.266 |
| sharpe_ann | -0.703 |
| sharpe_ann_sqrt_q | -0.920 |
| gross_sharpe_ann | 0.253 |
| T | 175 |
| T_nan_dropped | 0 |
| pbo_matrix_rows | 175 |
| pbo_matrix_rows_unaligned | 0 |
| T_eff | 104.236 |
| rho1 | -0.012 |
| skew | -0.421 |
| kurtosis | 5.240 |
| psr0 | 0.003 |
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
| turnover_ann | 5.806 |

## Family

8 trials registered, 8 completed. All registered trials count toward N.
