# p2_research_validation — Research validation engine

The statistical referee for every backtest in this repo.

- Experiment ledger (every trial recorded; prerequisite for DSR and PBO)
- Time splits: walk-forward, purged k-fold with embargo, CPCV
- Significance: Probabilistic / Deflated Sharpe Ratio, PBO via CSCV, Benjamini–Hochberg
- Bias checks: look-ahead (feature availability vs decision time), survivorship, label leakage
- LLM look-ahead test: original text vs entity- and date-masked text

**Demo:** three deliberately flawed strategies plus one clean strategy, judged one by one; and a
200-random-strategy simulation whose best in-sample Sharpe is deflated to insignificance.
