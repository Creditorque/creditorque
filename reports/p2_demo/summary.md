# p2 demo — summary

Cases 1–5 over 5 seeds: **2 of 25 verdicts differ from the pre-registered expectations** (expectations are not changed after the fact, ADR-0006):

- seed 2, case 4 Clean: expected PASS, got INCONCLUSIVE — PBO 0.83 >= 0.6 but the in-sample winner is profitable out of sample in 100% of splits: selection added nothing, variants interchangeable (ADR-0007)
- seed 3, case 4 Clean: expected PASS, got INCONCLUSIVE — PBO 0.67 >= 0.6 but the in-sample winner is profitable out of sample in 100% of splits: selection added nothing, variants interchangeable (ADR-0007)

| Seed | Case | Expected | Verdict | What a naive report would claim | DSR | PBO |
|---|---|---|---|---|---|---|
| 0 | 1 Look-ahead | REJECT | REJECT | annualized Sharpe 8.98 | 1.00 | too few trials |
| 0 | 2 Survivorship | REJECT | REJECT | annualized Sharpe 0.70 on survivors (same rule on the point-in-time universe: -0.26) | 1.00 | too few trials |
| 0 | 3 Label leakage | REJECT | REJECT | AUC 1.00 | – | – |
| 0 | 4 Clean | PASS | PASS | best variant: 18-month lookback, Sharpe 1.19 | 1.00 | 0.22 |
| 0 | 5 Selection | REJECT | REJECT | best of 200: annualized Sharpe 1.64 | 0.71 | 0.28 |
| 1 | 1 Look-ahead | REJECT | REJECT | annualized Sharpe 8.85 | 1.00 | too few trials |
| 1 | 2 Survivorship | REJECT | REJECT | annualized Sharpe 0.64 on survivors (same rule on the point-in-time universe: -0.24) | 1.00 | too few trials |
| 1 | 3 Label leakage | REJECT | REJECT | AUC 1.00 | – | – |
| 1 | 4 Clean | PASS | PASS | best variant: 3-month lookback, Sharpe 0.99 | 0.99 | 0.19 |
| 1 | 5 Selection | REJECT | REJECT | best of 200: annualized Sharpe 1.17 | 0.33 | 0.57 |
| 2 | 1 Look-ahead | REJECT | REJECT | annualized Sharpe 10.04 | 1.00 | too few trials |
| 2 | 2 Survivorship | REJECT | REJECT | annualized Sharpe 0.98 on survivors (same rule on the point-in-time universe: 0.09) | 1.00 | too few trials |
| 2 | 3 Label leakage | REJECT | REJECT | AUC 1.00 | – | – |
| 2 | 4 Clean | PASS | INCONCLUSIVE | best variant: 9-month lookback, Sharpe 1.00 | 0.99 | 0.83 |
| 2 | 5 Selection | REJECT | REJECT | best of 200: annualized Sharpe 1.36 | 0.58 | 0.53 |
| 3 | 1 Look-ahead | REJECT | REJECT | annualized Sharpe 9.64 | 1.00 | too few trials |
| 3 | 2 Survivorship | REJECT | REJECT | annualized Sharpe 0.81 on survivors (same rule on the point-in-time universe: -0.25) | 1.00 | too few trials |
| 3 | 3 Label leakage | REJECT | REJECT | AUC 1.00 | – | – |
| 3 | 4 Clean | PASS | INCONCLUSIVE | best variant: 3-month lookback, Sharpe 1.09 | 1.00 | 0.67 |
| 3 | 5 Selection | REJECT | REJECT | best of 200: annualized Sharpe 1.26 | 0.50 | 0.39 |
| 4 | 1 Look-ahead | REJECT | REJECT | annualized Sharpe 9.28 | 1.00 | too few trials |
| 4 | 2 Survivorship | REJECT | REJECT | annualized Sharpe 0.76 on survivors (same rule on the point-in-time universe: -0.15) | 1.00 | too few trials |
| 4 | 3 Label leakage | REJECT | REJECT | AUC 1.00 | – | – |
| 4 | 4 Clean | PASS | PASS | best variant: 3-month lookback, Sharpe 1.21 | 1.00 | 0.46 |
| 4 | 5 Selection | REJECT | REJECT | best of 200: annualized Sharpe 1.21 | 0.44 | 0.48 |

## Case 6 — calibration of the referee

Share of strategies judged PASS when each is the only trial (500 per cell). True Sharpe 0 is the false positive rate (target ≤ 7 % at a nominal 5 %); true Sharpe 1.0 over 20 years is the power (target ≥ 80 %).

| Generator | Years | True Sharpe 0 (false positive) | 0.3 | 0.6 | 1.0 |
|---|---|---|---|---|---|
| gaussian | 5 | 6.0% | 14.6% | 34.2% | 65.2% |
| gaussian | 10 | 5.4% | 24.2% | 54.2% | 92.2% |
| gaussian | 20 | 4.6% | 37.6% | 83.4% | 99.8% |
| fat-tailed, GARCH, regime shift | 5 | 6.6% | 15.0% | 29.0% | 43.6% |
| fat-tailed, GARCH, regime shift | 10 | 5.8% | 21.0% | 51.2% | 78.8% |
| fat-tailed, GARCH, regime shift | 20 | 3.4% | 35.8% | 75.2% | 95.4% |
| smoothed at lag 3 | 5 | 8.4% | 18.8% | 29.8% | 55.4% |
| smoothed at lag 3 | 10 | 8.4% | 21.2% | 43.8% | 77.6% |
| smoothed at lag 3 | 20 | 7.0% | 33.0% | 62.2% | 95.2% |

**Outside the pre-registered bounds:** smoothed at lag 3, 5 y: false positive 8.4% (accepted limit, ADR-0009 item 4); smoothed at lag 3, 10 y: false positive 8.4% (accepted limit, ADR-0009 item 4).

## Case 6b — calibration on whole families (tests ADR-0007)

200 families per cell, 20 years, the full-sample best variant judged with the family's N, DSR, PBO (S = 16) and the ADR-0007 winner condition. Criteria were fixed before the first run. *Rescued*: PBO ≥ 0.6 but the winner held up out of sample, so INCONCLUSIVE instead of REJECT.

| Family | N | PASS | INCONCLUSIVE | REJECT | PBO ≥ 0.6 | Rescued | Criterion | Met |
|---|---|---|---|---|---|---|---|---|
| noise | 5 | 0.0% | 4.0% | 96.0% | 34.5% | 3.5% | PASS <= 7% | yes |
| noise | 8 | 0.0% | 3.0% | 97.0% | 33.5% | 2.5% | PASS <= 7% | yes |
| all good | 5 | 38.0% | 61.5% | 0.5% | 43.5% | 43.5% | REJECT <= 20% | yes |
| all good | 8 | 45.0% | 52.5% | 2.5% | 34.5% | 34.5% | REJECT <= 20% | yes |
| one good among noise | 5 | 63.5% | 33.0% | 3.5% | 0.0% | 0.0% | PASS >= 50% | yes |
| one good among noise | 8 | 62.5% | 31.5% | 6.0% | 0.0% | 0.0% | PASS >= 50% | yes |
| market-beta noise | 5 | 9.0% | 39.0% | 52.0% | 33.5% | 26.5% | report only | – |
| market-beta noise | 8 | 9.5% | 33.5% | 57.0% | 37.0% | 32.0% | report only | – |

Runtime: 56.3 s.
