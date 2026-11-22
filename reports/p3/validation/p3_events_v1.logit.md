# Validation report — p3_events_v1.logit

**Verdict: REJECT**

- Brier skill p-value 0.0416 > 0.025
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
| p_value | 0.042 |
| p_time | 0.026 |
| p_issuer | 0.042 |
| p_time_vs_past_base_rate | 0.000 |
| p_issuer_vs_past_base_rate | 0.000 |
| n_blocks | 20 |
| n_issuers | 870 |
| bootstrap_block_periods | 2 |
| auc | 0.729 |
| event_rate | 0.132 |
| n | 20500 |
| reference_model | naive history: training-fold event rate by debt-size decile x event in the past 24 months |
| p_value_before_rejudge | 0.025 |
| n_trials | 2 |
| p_value_bh | 0.042 |
| family_closed | True |
| provisional | False |

The verdict uses `p_value`: the largest of the time-block and issuer p-values against both references (ADR-0033). The bootstrap interval of the skill is a description and decides nothing.

## Family

2 trials registered, 2 completed. All registered trials count toward N.
