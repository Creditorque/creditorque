# p1_systematic_credit — Systematic credit

Multi-factor scoring of credit issuers (value, quality, momentum, low risk), quintile long–short
backtest with transaction costs. Every trial is judged by `p2_research_validation`. Design:
[`docs/design/03_p1_systematic_credit.md`](../docs/design/03_p1_systematic_credit.md) (v0 as built
and its pre-registered expectations: §12).

**Reproduce:** `uv run python -m p1_systematic_credit.run` (about 1 minute; `--refresh` rebuilds
the panels from the `common` tables). Writes `reports/p1/summary.md` and one p2 report per trial in
`reports/p1/validation/`.

| File | Role |
|---|---|
| `data.py` | Decision grid, SIC sectors (financials excluded), TTM fundamentals, survivorship reference |
| `factors.py` | Quality ratios; equity momentum, volatility, Merton hedge ratio; bond spread, spread change, duration, issuer bond returns |
| `panel.py` | Factor panels and forward returns for the two plans, cached in `data/p1/` |
| `scoring.py` | Winsorize, sector z-score, group scores, composite, quintiles |
| `backtest.py` | Q5 − Q1 weights, costs, p2 `StrategyResult`, quintile returns |
| `run.py` | Registers and closes the four trial families, judges every trial, writes reports |

Two return plans: **bonds** (real bond excess returns, 2010-08 to 2025-03, ADR-0011) and **planc**
(modelled returns, ADR-0010; a pipeline demonstration).

**v0 result:** all 24 trials REJECT. Gross Sharpe of the bond composite is positive (0.14–0.48,
not significant) and turnover of 5–6.6× a year makes it negative after 30 bps costs; plan C does
not track bond returns and has a real survivorship bias (current tickers only). See `reports/p1/summary.md` and `docs/journal.md`.
