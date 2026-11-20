# Design reviews

Each round re-reads the whole design with one lens, records findings with severity, and links
the change made. Findings that were considered and deliberately not acted on are listed too.

| Round | Lens | Findings | Changes |
|---|---|---|---|
| 0 | Pre-commit review: correctness, clarity, repository rules | 5 contradictions + clarity fixes | see journal, entry "Pre-commit review of the design" |
| [1](round_1_statistical_validity.md) | Statistical validity: could a valid-looking result be wrong? | 6 | trial counts at two levels, referee calibration, autocorrelation, exit returns, Q4, stronger baseline |
| [2](round_2_feasibility.md) | Feasibility: 18 hours, free data, CLI-limited LLM | 6 | bulk SEC archives, delisted price coverage, rules-before-LLM labels, call budgets |
| [3](round_3_steering_risk.md) | Steering risk: could results have been steered? | 5 | pre-registration, non-Gaussian calibration, recall audit, rule-chosen replay with control, success criteria |
