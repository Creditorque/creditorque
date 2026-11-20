# Validation report — p1_planc_composite.w0.025_sn0_sk0

**Verdict: REJECT**

- survivorship: 74.1% of eligible-then-exited entity-dates missing from the strategy universe

Hypothesis: Q5 − Q1 of the composite earns a positive net return on plan C modelled returns (winsor 0.025, sector-neutral False, skip False)  
Module: `p1_systematic_credit` · family `p1_planc_composite` · commit `214cc92`

## Bias checks

| Check | Status | Reason |
|---|---|---|
| return gaps | PASS | 194 consecutive periods, none missing |
| look-ahead (features) | PASS | all 47063 feature rows available at decision time |
| look-ahead (execution) | PASS | gross returns reproduce with a one-period execution lag |
| costs | PASS | net = gross − turnover × 30.0 bps one way |
| survivorship | FAIL | 74.1% of eligible-then-exited entity-dates missing from the strategy universe |
| implausible skill | PASS | largest mean rank IC 0.04 |
| delay canary | PASS | no positive edge to test (Sharpe -0.07) |

## Metrics

| Metric | Value |
|---|---|
| sharpe_per_period | -0.828 |
| sharpe_ann | -2.541 |
| sharpe_ann_sqrt_q | -2.868 |
| gross_sharpe_ann | -0.257 |
| T | 194 |
| T_nan_dropped | 0 |
| pbo_matrix_rows | 194 |
| pbo_matrix_rows_unaligned | 0 |
| T_eff | 134.669 |
| rho1 | 0.181 |
| skew | -3.617 |
| kurtosis | 24.539 |
| psr0 | 0.000 |
| sr0 | 0.126 |
| dsr | 0.000 |
| dsr_project | 0.000 |
| n_trials | 8 |
| family_closed | True |
| provisional | False |
| zero_cost | False |
| n_trials_project | 26 |
| var_sr | 0.007 |
| var_sr_source | null floor |
| pbo | – |
| pbo_status | low variety |
| pbo_S | 16 |
| pbo_dropped_rows | 0 |
| pbo_median_corr | 0.980 |
| degradation_slope | – |
| turnover_ann | 3.076 |

## Family

8 trials registered, 8 completed. All registered trials count toward N.
