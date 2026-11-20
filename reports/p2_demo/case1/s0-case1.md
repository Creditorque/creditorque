# Validation report — s0-case1

**Verdict: REJECT**

- look-ahead (features): 96000 feature rows available after decision (median 31 days 00:00:00)

Hypothesis: Next month's fundamentals rank issuers  
Module: `p2_demo` · family `case1` · commit `91914b9`

## Bias checks

| Check | Status | Reason |
|---|---|---|
| return gaps | PASS | 240 consecutive periods, none missing |
| look-ahead (features) | FAIL | 96000 feature rows available after decision (median 31 days 00:00:00) |
| look-ahead (execution) | PASS | gross returns reproduce with a one-period execution lag |
| costs | PASS | net = gross − turnover × 30.0 bps one way |
| survivorship | PASS | 0.0% of eligible-then-exited entity-dates missing from the strategy universe |
| implausible skill | PASS | largest mean rank IC 0.16 |
| delay canary | WARN | one period of extra delay keeps 14% of the per-period Sharpe; edge sits in the first period, check for leaks |

## Metrics

| Metric | Value |
|---|---|
| sharpe_per_period | 2.592 |
| sharpe_ann | 8.327 |
| sharpe_ann_sqrt_q | 8.979 |
| gross_sharpe_ann | 9.606 |
| T | 240 |
| T_nan_dropped | 0 |
| pbo_matrix_rows | 240 |
| pbo_matrix_rows_unaligned | 0 |
| T_eff | 208.126 |
| rho1 | 0.049 |
| skew | 0.216 |
| kurtosis | 2.409 |
| psr0 | 1.000 |
| sr0 | 0.000 |
| dsr | 1.000 |
| dsr_project | 1.000 |
| n_trials | 1 |
| family_closed | True |
| provisional | False |
| zero_cost | False |
| n_trials_project | 1 |
| var_sr | 0.005 |
| var_sr_source | null |
| pbo | – |
| pbo_status | too few trials |
| pbo_S | 16 |
| pbo_dropped_rows | – |
| pbo_median_corr | – |
| degradation_slope | – |
| turnover_ann | 4.495 |

## Family

1 trials registered, 1 completed. All registered trials count toward N.
