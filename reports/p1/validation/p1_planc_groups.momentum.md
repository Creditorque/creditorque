# Validation report — p1_planc_groups.momentum

**Verdict: REJECT**

- survivorship: 74.1% of eligible-then-exited entity-dates missing from the strategy universe

Hypothesis: Q5 − Q1 of the momentum group earns a positive net return on plan C modelled returns (winsor 0.01, sector-neutral True, skip True)  
Module: `p1_systematic_credit` · family `p1_planc_groups` · commit `214cc92`

## Bias checks

| Check | Status | Reason |
|---|---|---|
| return gaps | PASS | 194 consecutive periods, none missing |
| look-ahead (features) | PASS | all 47013 feature rows available at decision time |
| look-ahead (execution) | PASS | gross returns reproduce with a one-period execution lag |
| costs | PASS | net = gross − turnover × 30.0 bps one way |
| survivorship | FAIL | 74.1% of eligible-then-exited entity-dates missing from the strategy universe |
| implausible skill | PASS | largest mean rank IC 0.01 |
| delay canary | PASS | no positive edge to test (Sharpe -0.10) |

## Metrics

| Metric | Value |
|---|---|
| sharpe_per_period | -1.959 |
| sharpe_ann | -6.436 |
| sharpe_ann_sqrt_q | -6.788 |
| gross_sharpe_ann | -0.337 |
| T | 194 |
| T_nan_dropped | 0 |
| pbo_matrix_rows | 194 |
| pbo_matrix_rows_unaligned | 0 |
| T_eff | 136.341 |
| rho1 | 0.175 |
| skew | -1.840 |
| kurtosis | 16.197 |
| psr0 | 0.000 |
| sr0 | 0.090 |
| dsr | 0.000 |
| dsr_project | 0.000 |
| n_trials | 4 |
| family_closed | True |
| provisional | False |
| zero_cost | False |
| n_trials_project | 26 |
| var_sr | 0.007 |
| var_sr_source | null |
| pbo | 0.026 |
| pbo_status | assessed |
| pbo_S | 16 |
| pbo_dropped_rows | 2 |
| pbo_median_corr | 0.759 |
| degradation_slope | -0.628 |
| turnover_ann | 5.874 |

## Family

4 trials registered, 4 completed. All registered trials count toward N.
