# p5_autonomous_research — Autonomous research loop

An LLM proposes credit-factor hypotheses; deterministic code and the p2 referee judge them. The
proposer never judges, every hypothesis counts as a trial, and the holdout is used once. Design:
[`docs/design/06_p5_autonomous_research.md`](../docs/design/06_p5_autonomous_research.md); minimum
run as built: [ADR-0031](../docs/decisions/0031-p5-minimum-run.md).

**Reproduce:** `uv run python -m p5_autonomous_research.run --n 30`. Generator and critic calls are
cached in `data/llm_cache/`, so a rerun is the same run on the same trial ids. Writes
`reports/p5/<run_id>/`: `hypotheses.jsonl`, `funnel.json`, `writeback.jsonl`, and p2 reports.

| File | Role |
|---|---|
| `catalog.py` | The point-in-time fields an expression may use (p1's bond-plan panel) |
| `language.py` | The expression language: `ast` allowlist parser and evaluator, no negative lag, no returns |
| `gate.py` | Discovery / holdout periods, p1 Q5 − Q1 backtest of an expression, Sharpe interval |
| `run.py` | Generator call, registration of the whole family, judging, holdout, critic, funnel and run log |
| `prompts/` | Versioned generator and critic templates |
