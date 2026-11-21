# p3 permutation importance (out of fold)

20 permutations per fold and unit, 11 folds; rise in Brier when the unit is shuffled within a test block. Share = the share of the model's Brier gain over the naive history that the shuffle erases.

Reading it: (1) a share above 1 means the shuffle leaves the model worse than the naive history; the reference uses past events too, so this cannot say how much of the gain is history beyond the reference (that needs a retrain without it, a new trial). (2) Rate features are equal for every issuer at a decision, so a shuffle within a 4-decision block mixes only 4 values: their importance is understated by construction. (3) A range crossing 0, or fewer than about 8 of 11 folds above 0, is not distinguishable from no reliance.

## gbm

| Unit | Kind | Brier rise | Range (repeats) | Share of gain | AUC change | Folds > 0 |
|---|---|---|---|---|---|---|
| events_24m | feature | 0.01636 | 0.01570 to 0.01698 | 5.418 | -0.1713 | 11/11 |
| history | group | 0.01630 | 0.01554 to 0.01700 | 5.396 | -0.1707 | 11/11 |
| balance_sheet | group | 0.00108 | 0.00082 to 0.00133 | 0.358 | -0.0183 | 11/11 |
| size | group | 0.00076 | 0.00051 to 0.00093 | 0.252 | -0.0029 | 10/11 |
| log_debt | feature | 0.00074 | 0.00056 to 0.00101 | 0.244 | -0.0029 | 10/11 |
| maturity | group | 0.00037 | 0.00023 to 0.00053 | 0.122 | -0.0018 | 9/11 |
| refinancing | group | 0.00035 | 0.00018 to 0.00052 | 0.115 | -0.0122 | 8/11 |
| coverage | feature | 0.00022 | 0.00006 to 0.00038 | 0.074 | -0.0048 | 9/11 |
| leverage | feature | 0.00021 | 0.00008 to 0.00034 | 0.069 | -0.0049 | 6/11 |
| mat_24m | feature | 0.00018 | 0.00006 to 0.00035 | 0.06 | -0.0006 | 7/11 |
| issued_12m | feature | 0.00015 | 0.00009 to 0.00021 | 0.05 | -0.0027 | 10/11 |
| market_access | group | 0.00014 | 0.00006 to 0.00022 | 0.045 | -0.0026 | 9/11 |
| mat_12m | feature | 0.00011 | 0.00003 to 0.00018 | 0.036 | -0.0009 | 7/11 |
| cash_debt | feature | 0.00010 | -0.00003 to 0.00024 | 0.032 | -0.0008 | 7/11 |
| implied_cost | feature | 0.00004 | -0.00017 to 0.00019 | 0.014 | -0.0040 | 5/11 |
| baa_spread_chg3m | feature | 0.00003 | -0.00010 to 0.00016 | 0.01 | -0.0008 | 5/11 |
| rates | group | 0.00003 | -0.00015 to 0.00018 | 0.009 | -0.0003 | 3/11 |
| financial | feature | -0.00000 | -0.00001 to 0.00001 | -0.001 | -0.0003 | 4/11 |
| sector | group | -0.00000 | -0.00001 to 0.00001 | -0.001 | -0.0002 | 4/11 |
| ust10_chg3m | feature | -0.00000 | -0.00001 to -0.00000 | -0.001 | +0.0000 | 1/11 |
| baa_spread | feature | -0.00001 | -0.00002 to 0.00002 | -0.002 | -0.0000 | 1/11 |
| coupon_gap | feature | -0.00001 | -0.00012 to 0.00010 | -0.004 | -0.0040 | 6/11 |
| ust10 | feature | -0.00001 | -0.00005 to 0.00002 | -0.004 | -0.0001 | 0/11 |

## logit

| Unit | Kind | Brier rise | Range (repeats) | Share of gain | AUC change | Folds > 0 |
|---|---|---|---|---|---|---|
| events_24m | feature | 0.01428 | 0.01370 to 0.01494 | 9.848 | -0.1401 | 11/11 |
| history | group | 0.01407 | 0.01336 to 0.01484 | 9.706 | -0.1402 | 11/11 |
| balance_sheet | group | 0.00094 | 0.00069 to 0.00119 | 0.651 | -0.0281 | 11/11 |
| coverage | feature | 0.00060 | 0.00041 to 0.00083 | 0.417 | -0.0225 | 11/11 |
| mat_12m | feature | 0.00031 | 0.00017 to 0.00048 | 0.215 | -0.0046 | 7/11 |
| log_debt | feature | 0.00031 | 0.00024 to 0.00037 | 0.211 | -0.0020 | 11/11 |
| size | group | 0.00029 | 0.00019 to 0.00039 | 0.202 | -0.0019 | 11/11 |
| cash_debt | feature | 0.00014 | 0.00009 to 0.00022 | 0.096 | -0.0038 | 8/11 |
| issued_12m | feature | 0.00011 | 0.00002 to 0.00021 | 0.079 | -0.0048 | 8/11 |
| market_access | group | 0.00011 | 0.00004 to 0.00020 | 0.073 | -0.0047 | 8/11 |
| refinancing | group | 0.00004 | -0.00020 to 0.00026 | 0.03 | -0.0063 | 5/11 |
| ust10 | feature | 0.00003 | -0.00002 to 0.00007 | 0.021 | -0.0008 | 4/11 |
| mat_24m | feature | 0.00002 | -0.00013 to 0.00015 | 0.012 | -0.0012 | 6/11 |
| leverage | feature | 0.00000 | -0.00005 to 0.00005 | 0.002 | +0.0006 | 6/11 |
| sector | group | -0.00003 | -0.00012 to 0.00007 | -0.017 | -0.0020 | 7/11 |
| financial | feature | -0.00003 | -0.00007 to 0.00002 | -0.019 | -0.0018 | 8/11 |
| rates | group | -0.00005 | -0.00017 to 0.00011 | -0.034 | +0.0005 | 5/11 |
| ust10_chg3m | feature | -0.00006 | -0.00010 to -0.00001 | -0.04 | +0.0006 | 4/11 |
| baa_spread | feature | -0.00006 | -0.00009 to -0.00003 | -0.043 | +0.0005 | 5/11 |
| baa_spread_chg3m | feature | -0.00006 | -0.00017 to 0.00003 | -0.045 | +0.0009 | 3/11 |
| maturity | group | -0.00007 | -0.00016 to 0.00001 | -0.047 | -0.0021 | 6/11 |
| implied_cost | feature | -0.00008 | -0.00023 to 0.00004 | -0.056 | +0.0007 | 2/11 |
| coupon_gap | feature | -0.00009 | -0.00019 to 0.00004 | -0.063 | -0.0015 | 3/11 |
