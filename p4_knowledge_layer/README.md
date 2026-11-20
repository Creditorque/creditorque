# p4_knowledge_layer — Knowledge layer

Issuers, bonds, covenants, ratings, macro themes, market events and investment theses, extracted from public filings with source spans.

- Bitemporal facts: when a fact was true, and when it became known
- Thesis objects: claim, premises, evidence, falsification conditions
- Proactive alerts: when a new filing arrives, check for broken premises, contradictions and peer contagion
- Historical replay: show when the system would have raised an alert for a past event

## Status (20261120)

Issuer, pilot and replay rules: [ADR-0013](../docs/decisions/0013-p4-issuers-and-replay-rule.md).
Extraction pilot on five issuers, template `section_facts` v3: [report](../reports/p4/pilot/summary.md).
Extraction at scale, 30 issuers, 24 months before the replay event: [report](../reports/p4/full/summary.md).
Precision on 120 sampled items, labelled by two LLM agents (ADR-0014): [report](../reports/p4/precision/summary.md).
`--step sample` writes the labelling sheet to `data/p4/labels/`; `--step precision` scores
`labels_a.csv` and `labels_b.csv` there.
Replay of the standard thesis and alert rules (ADR-0015): [report](../reports/p4/replay/summary.md);
`--step replay` recomputes it from the stored facts with no LLM call. `--step confound` checks
that the control's silence is not an extraction miss ([report](../reports/p4/confound/summary.md)).
`--step masked` re-extracts the event and control issuers with masked inputs and replays them
(ADR-0016, [report](../reports/p4/replay_masked/summary.md)); `--dry-run` lists calls only.
`--step replay_v2` reruns the replay with thesis v2, where an undated event in a 10-Q or 10-K is
not a falsifier (ADR-0017, [report](../reports/p4/replay_v2/summary.md)); no LLM call.
`--step direction_pilot` labels 20 covenant amendments of the 28 other issuers by direction
(one LLM call each on a masked excerpt, ADR-0018); `--step direction` labels all 98;
`--step replay_v3` reruns the replay with thesis v3, where only a `distress` amendment is a
falsifier; no LLM call.
`--step strongmask_probe` asks the identification probe to name the event issuer from its
excerpts masked more strongly, on a fixed ladder of levels (ADR-0019, 13 to 52 calls);
`--step strong_direction` relabels all 98 amendments at the chosen level (98 calls);
`--step replay_v3_strong` reruns v3 on those labels; no LLM call. The probe had no power (its
positive control named no issuer), so the check stopped after the probe (ADR-0020).

Reproduce: `uv run python -m p4_knowledge_layer.run --step full` (`--dry-run` lists documents and
calls without any LLM call; `--step pilot` reruns the pilot) (needs `SEC_USER_AGENT` in
`.env` and the `claude` CLI; LLM calls are cached in `data/llm_cache/`, so a rerun is free).

| Module | What |
|---|---|
| `issuers.py` | 30 issuers, pilot five, replay event and control (rules of ADR-0013) |
| `sections.py` | Filing HTML to text; liquidity and debt-note sections by heading rules |
| `prompts/section_facts.py` | Versioned prompt and JSON Schema for one section |
| `extract.py` | LLM calls through `common.llm`, quote verification, items to facts |
| `store.py` | Bitemporal fact store: `append_facts`, `facts_known_at`, `facts_true_at` |
| `precision.py` | Labelling sample, Wilson interval, agreed-label precision (ADR-0014) |
| `resolve.py` | Entity resolution as a view over the facts |
| `theses/`, `theses.py` | Thesis files (TOML) and premise evaluation at a checkpoint |
| `alerts.py` | Alert rules per issuer and checkpoint |
| `replay.py` | Event, control and base-rate replay (ADR-0015) |
| `mask.py` | Masked inputs: issuer names, tickers, abbreviations; year shift and shift back |
| `direction.py` | Direction labels of covenant amendments on masked excerpts (ADR-0018) |
| `strongmask.py` | Stronger masking of direction excerpts: rare capitalised words, contacts, then amounts and dates (ADR-0019) |
| `confound.py` | Pilot-issuer confound check: yield and covenant-amendment recall proxy |
| `run.py` | Reproduce command |
