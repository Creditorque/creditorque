# p2_research_validation — Research validation engine

The statistical referee for every backtest and signal in this repository. Design:
[`docs/design/02_p2_validation_engine.md`](../docs/design/02_p2_validation_engine.md).

**Reproduce:** `uv run python -m p2_research_validation.run` (about 40 s). Writes
`reports/p2_demo/summary.md` and one validation report per demo case.

| File | Role |
|---|---|
| `ledger.py` | Append-only experiment ledger; trials registered before they run |
| `splits.py` | Walk-forward, purged k-fold with embargo, `check_splits` |
| `stats.py` | Sharpe, PSR, DSR, PBO (CSCV), Benjamini–Hochberg, Brier skill, AUC |
| `bias.py` | Look-ahead (features and execution), survivorship, label leakage, implausible IC |
| `verdict.py` | Pre-registered verdict rules (ADR-0006) |
| `evaluate.py` | `evaluate_strategy`, `evaluate_signal` |
| `report.py` | JSON and Markdown reports |
| `synthetic.py`, `demo.py`, `run.py` | Synthetic credit panel, demo cases 1–6, runner |

Usage from another module:

```python
from p2_research_validation.ledger import Ledger
from p2_research_validation.evaluate import evaluate_strategy
from p2_research_validation.report import write_report

ledger = Ledger()                                   # data/ledger/
tid = ledger.register("p1_composite", "p1", "Composite quintile spread is positive", params)
result = ...                                        # build a StrategyResult
write_report(evaluate_strategy(result, tid, ledger, reference_universe))
```
