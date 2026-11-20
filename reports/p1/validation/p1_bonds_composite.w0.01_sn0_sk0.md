# Validation report — p1_bonds_composite.w0.01_sn0_sk0

**Verdict: REJECT**

- survivorship: 19.0% of eligible-then-exited entity-dates missing from the strategy universe

Hypothesis: Q5 − Q1 of the composite earns a positive net return on real bond excess returns (winsor 0.01, sector-neutral False, skip False)  
Module: `p1_systematic_credit` · family `p1_bonds_composite` · commit `214cc92`

## Bias checks

| Check | Status | Reason |
|---|---|---|
| return gaps | PASS | 175 consecutive periods, none missing |
| look-ahead (features) | PASS | all 35178 feature rows available at decision time |
| look-ahead (execution) | PASS | gross returns reproduce with a one-period execution lag |
| costs | PASS | net = gross − turnover × 30.0 bps one way |
| survivorship | FAIL | 19.0% of eligible-then-exited entity-dates missing from the strategy universe |
| implausible skill | PASS | largest mean rank IC 0.08 |
| delay canary | WARN | one period of extra delay keeps 21% of the per-period Sharpe; edge sits in the first period, check for leaks |

## Metrics

| Metric | Value |
|---|---|
| sharpe_per_period | -0.127 |
| sharpe_ann | -0.479 |
| sharpe_ann_sqrt_q | -0.441 |
| gross_sharpe_ann | 0.269 |
| T | 175 |
| T_nan_dropped | 0 |
| pbo_matrix_rows | 175 |
| pbo_matrix_rows_unaligned | 0 |
| T_eff | 175.000 |
| rho1 | -0.082 |
| skew | -1.877 |
| kurtosis | 19.374 |
| psr0 | 0.033 |
| sr0 | 0.132 |
| dsr | 0.000 |
| dsr_project | 0.000 |
| n_trials | 8 |
| family_closed | True |
| provisional | False |
| zero_cost | False |
| n_trials_project | 26 |
| var_sr | 0.008 |
| var_sr_source | family |
| pbo | 0.131 |
| pbo_status | assessed |
| pbo_S | 16 |
| pbo_dropped_rows | 15 |
| pbo_median_corr | 0.669 |
| degradation_slope | -1.075 |
| turnover_ann | 5.183 |

## Family

8 trials registered, 8 completed. All registered trials count toward N.
