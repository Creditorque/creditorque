---
name: validate
description: Run a strategy or signal through the p2 research validation engine — log the trial to the experiment ledger, run bias checks, purged CV, Deflated Sharpe and PBO, and record the verdict. Use for every backtest or signal evaluation in p1, p3 or p5, and when the user asks "is this signal real", "validate", or "check for overfitting".
---

# Validate

Every backtest in this repo is judged here. The judge is deterministic statistics, not an LLM.

## Contract p2 must provide (build it if missing)

| Piece | Responsibility |
|---|---|
| `p2_research_validation.ledger` | Append-only experiment ledger (JSONL under `data/ledger/`): trial id, module, hypothesis, parameters, data window, code git SHA, returns path, timestamp |
| `p2_research_validation.splits` | walk-forward, purged k-fold with embargo, CPCV |
| `p2_research_validation.stats` | PSR, DSR (trial count + variance of trial Sharpes from the ledger), PBO via CSCV, Benjamini–Hochberg |
| `p2_research_validation.bias` | look-ahead (`available_at` vs decision time), survivorship (delisted / matured names present), label leakage (label window overlaps feature window) |
| `p2_research_validation.report` | Verdict object + markdown/JSON report |

## Steps

1. **Register the trial first**, before looking at results: `ledger.log_trial(...)`. Count it even if
   the run crashes or is abandoned — undercounting trials inflates DSR.
2. **Bias checks** on the feature matrix and universe. Any look-ahead or label-leak failure → verdict
   `REJECT (bias)`; stop, do not compute performance statistics.
3. **Out-of-sample returns** from time-ordered splits only (purge window = label horizon; embargo ≥ 1% of sample or one rebalancing period, whichever is larger). Costs on.
4. **Statistics:** annualized Sharpe, PSR, DSR using the number of trials *in this research run*
   (for p5: every hypothesis the agent proposed, implemented or not), PBO from CSCV with S=16 blocks
   (report sensitivity at S=8 and 24), BH-adjusted p-values when several signals are tested together.
5. **Verdict rules:** `PASS` if DSR ≥ 0.95 and PBO < 0.5 and no bias failure; `INCONCLUSIVE` if
   DSR in [0.80, 0.95) or PBO in [0.5, 0.6); otherwise `REJECT` with the failing criterion named.
6. **Write** the report to `reports/validation/<trial_id>.{md,json}` and the verdict back to the ledger.
7. **Tell the user** the verdict first, then the three numbers that drove it, then caveats.

Never re-run with tweaked parameters to flip a verdict without logging each re-run as a new trial.
