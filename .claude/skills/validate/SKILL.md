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

1. **Register every trial first**, before looking at results:
   `Ledger().register(family_id, module, hypothesis, params, seed=..., data_range=...)`. Use the
   default ledger (`data/ledger/`); a temporary ledger makes N = 1 and its verdicts don't count.
   Register failed and abandoned trials too (`ledger.fail` / `ledger.abandon`). When every
   variant of the family is registered, call `ledger.close_family(family_id)`: verdicts on an
   open family are capped at INCONCLUSIVE.
2. **Run and judge:** `evaluate_strategy(result, trial_id, ledger, reference_universe)` or
   `evaluate_signal(result, trial_id, ledger)`. It runs the bias checks, completes the trial,
   and computes DSR (family N and project-wide N), PBO and the verdict. Costs must be on; a
   zero-cost run is capped and labelled.
3. **Verdict rules** are in Design 02 §5.5 (with ADR-0007, 0008 and 0009); don't restate them.
   In short: any bias FAIL rejects; PASS needs DSR ≥ 0.95 at family and project level, PBO < 0.5
   (or the ADR-0007 exception), and no caps. Waivers only lift checks that lacked an input, and
   need a written reason.
4. **Write** the report with `report.write_report(evaluation, reports/validation/)`.
5. **Tell the user** the verdict first, then the three numbers that drove it, then caveats.

Signal verdicts are uncalibrated in p2 v1 (docs/backlog.md): treat a signal PASS as a lead to
re-test, not a result.

Never re-run with tweaked parameters to flip a verdict without registering each re-run as a new
trial.
