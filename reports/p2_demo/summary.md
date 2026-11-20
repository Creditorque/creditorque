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
| 1 | 4 Clean | PASS | PASS | best variant: 3-month lookback, Sharpe 0.99 | 1.00 | 0.19 |
| 1 | 5 Selection | REJECT | REJECT | best of 200: annualized Sharpe 1.17 | 0.44 | 0.57 |
| 2 | 1 Look-ahead | REJECT | REJECT | annualized Sharpe 10.04 | 1.00 | too few trials |
| 2 | 2 Survivorship | REJECT | REJECT | annualized Sharpe 0.98 on survivors (same rule on the point-in-time universe: 0.09) | 1.00 | too few trials |
| 2 | 3 Label leakage | REJECT | REJECT | AUC 1.00 | – | – |
| 2 | 4 Clean | PASS | INCONCLUSIVE | best variant: 9-month lookback, Sharpe 1.00 | 1.00 | 0.83 |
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
| gaussian | 5 | 6.2% | 15.6% | 35.2% | 68.2% |
| gaussian | 10 | 5.6% | 26.6% | 55.8% | 92.6% |
| gaussian | 20 | 5.6% | 39.6% | 86.0% | 100.0% |
| fat-tailed, GARCH, regime shift | 5 | 7.2% | 17.2% | 33.0% | 57.6% |
| fat-tailed, GARCH, regime shift | 10 | 6.0% | 22.6% | 56.0% | 89.4% |
| fat-tailed, GARCH, regime shift | 20 | 4.6% | 37.8% | 81.6% | 98.8% |

Runtime: 42.5 s.
