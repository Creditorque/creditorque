# Validation report — s0-case3

**Verdict: REJECT**

- label leakage (splits): 364800 training rows overlap the test labels and 0 sit in the embargo, in 5 of 5 folds

Hypothesis: Nearest neighbours predict default  
Module: `p2_demo` · family `case3` · commit `3be2b6e` (dirty)

## Bias checks

| Check | Status | Reason |
|---|---|---|
| look-ahead (features) | PASS | all 91200 feature rows available at decision time |
| label leakage (timing) | PASS | every label starts at or after its decision |
| label leakage (splits) | FAIL | 364800 training rows overlap the test labels and 0 sit in the embargo, in 5 of 5 folds |
| out-of-fold predictions | PASS | all 91200 predictions come from their fold's test set |

## Metrics

| Metric | Value |
|---|---|
| brier | 0.003 |
| brier_ref | 0.035 |
| bss | 0.928 |
| bss_vs_past_base_rate | 0.928 |
| p_value | 0.000 |
| p_time | 0.000 |
| p_issuer | 0.000 |
| p_time_vs_past_base_rate | 0.000 |
| p_issuer_vs_past_base_rate | 0.000 |
| n_blocks | 19 |
| n_issuers | 669 |
| bootstrap_block_periods | 12 |
| auc | 1.000 |
| event_rate | 0.036 |
| n | 91200 |
| reference_model | overall default frequency in the training fold |
| n_trials | 1 |
| p_value_bh | 0.000 |
| family_closed | True |
| provisional | False |

The verdict uses `p_value`: the largest of the time-block and issuer p-values against both references (ADR-0033). The bootstrap interval of the skill is a description and decides nothing.

## Family

1 trials registered, 1 completed. All registered trials count toward N.
