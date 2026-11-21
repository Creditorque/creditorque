# Validation report — p3_events_v1.logit

**Verdict: PASS**

- Brier skill interval excludes zero (lower end 0.000)
- PBO not assessed

Hypothesis: logit on structured features predicts a redemption, call or tender announced by 8-K within 182 days better than the naive history reference (ADR-0024)  
Module: `p3_predictive_signals` · family `p3_events_v1` · commit `20f5a5f`

## Bias checks

| Check | Status | Reason |
|---|---|---|
| look-ahead (features) | PASS | all 30500 feature rows available at decision time |
| label leakage (timing) | PASS | every label starts at or after its decision |
| label leakage (splits) | PASS | no overlap in 11 folds |
| out-of-fold predictions | PASS | all 20500 predictions come from their fold's test set |

## Metrics

| Metric | Value |
|---|---|
| brier | 0.105 |
| brier_ref | 0.106 |
| bss | 0.014 |
| bss_vs_past_base_rate | 0.084 |
| p_value | 0.025 |
| bootstrap_block_periods | 2 |
| auc | 0.729 |
| event_rate | 0.132 |
| n | 20500 |
| reference_model | naive history: training-fold event rate by debt-size decile x event in the past 24 months |
| n_trials | 2 |
| p_value_bh | 0.025 |
| family_closed | True |
| provisional | False |

## Family

2 trials registered, 2 completed. All registered trials count toward N.
