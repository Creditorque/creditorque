# p3_predictive_signals — Predictive signals

Will an issuer redeem, call or tender for its debt in the next six months? One row per issuer
and quarter; probabilities scored against a naive history model and checked for calibration.
Design: [04](../docs/design/04_p3_predictive_signals.md). Learning note: [L07](../docs/learn/L07_event_prediction_calibration.md).

## Status (20261120)

Event labels pre-registered ([ADR-0021](../docs/decisions/0021-p3-event-labels-and-text-source.md),
amended by [ADR-0022](../docs/decisions/0022-p3-one-notice-document-and-llm-prefilter.md)):
8-K redemption, call and tender notices found by EDGAR full-text search, rules first, one LLM
call for the rest, an agent audit before any model. Labels built (event rate 12.9 %) and audited
(gate 0.933, holds). Structured model (ADR-0024, amended by ADR-0025): GBM Brier skill 0.028
[0.016, 0.042] over the naive history, AUC 0.737, p2 PASS; logit 0.014, PASS by a hair (lower
bound below 0 with other bootstrap seeds). Re-judged once on the same predictions under the
v1.1 signal test (ADR-0033): GBM stays PASS (p = 0.0001, 20 time blocks, 870 issuers); the
logit is REJECT (p = 0.042, from the issuer-clustered test against the naive history). Most of the GBM's gain is ranking issuers (0.025 of
0.028 survives a reference matched to its mean); most of the logit's is the event rate per block.
The logit's skill sits mostly in 2022–2023. Quant review done (F50). Text features: not built.

Reproduce: `uv run python -m p3_predictive_signals.run --step candidates` (search, download the
matched documents, apply the rule; reports the LLM calls the next step needs, makes none).
`--step reference` labels 150 LLM-route filings by two agents (ADR-0023; 300 `claude -p`
calls). `--step compare` scores Jev, Haiku and Sonnet on that set and picks the classifier
(`reports/p3/compare/report.md`, with the quote-check analysis); `--step classify` runs Jev on
all LLM-route filings (`reports/p3/classify/summary.json`). `--step labels` merges rule and Jev
events and builds the issuer-quarter labels (L3); `--step audit` has two agents label 120
filings in five strata (about 240 `claude -p` calls) and reports the gate, L1, L4 and recall. `--step features` builds the point-in-time feature panel (`reports/p3/features/summary.json`);
`--step model` runs the registered walk-forward and p2 (`reports/p3/model/summary.json`,
`reports/p3/validation/`; it refuses to rerun a trial left incomplete). `--step importance` refits each fold's models
(checked against the registered predictions) and reports out-of-fold permutation importance
(`reports/p3/importance/report.md`). `--step figures` draws the charts of these results from the stored outputs
(`reports/p3/figures/`, no fit). `--step diagnostics` splits the skill into level and ranking,
gives date-block bootstrap calibration intervals and the skill interval across bootstrap block
lengths and regimes (`reports/p3/diagnostics/summary.json`, no fit). `--step docstats` reports the size of the downloaded documents (cache only); the counts and
sizes are in design 04 §3. Needs `SEC_USER_AGENT` in `.env`; downloads are cached under `data/raw/edgar/`.

| Module | What |
|---|---|
| `labels.py` | Full-text search, candidates, rule, LLM classification, issuer-quarter labels |
| `reference.py` | Two-agent reference labels and the classifier score (ADR-0023) |
| `prompts/redemption_event.py` | Versioned prompt and JSON Schema for one candidate 8-K |
| `features.py` | Point-in-time feature panel, one function per group |
| `models.py` | Naive history reference, logit, GBM, inner block, Platt |
| `evaluate.py` | Walk-forward loop and the p2 `SignalResult` |
| `importance.py` | Out-of-fold permutation importance, logit coefficient stability |
| `diagnostics.py` | Level vs ranking, bootstrap calibration, block-length and regime intervals |
| `figures.py` | Charts of the registered results (skill, per-block skill, calibration, deciles, importance) |
| `run.py` | Reproduce command |
