---
name: llm-extract
description: Batch LLM extraction or generation with `claude -p` — schema-validated JSON output, content-hash disk cache, mandatory source spans, small pilot before scale-up. Use for p4 knowledge extraction, p3 text features, p5 hypothesis generation, or whenever code needs to call an LLM.
---

# LLM extraction via `claude -p`

## Design

- **One wrapper**, `common/llm.py`, used by every module. No direct subprocess calls elsewhere.
- Call: `claude -p --output-format json` with the prompt on stdin; parse the `result` field; then
  parse that as JSON and validate it against a schema (pydantic model or `jsonschema`).
- **Cache key** = sha256 of (prompt template name + template version + rendered input + schema
  JSON). Store one line per call in `data/llm_cache/<task>.jsonl`:
  `{key, task, template_version, input_ref, output, created_at, ok}`. Cache hit → no call.
- **Source spans required:** every extracted item has `source = {doc_id, quote}` where `quote` is
  ≤ 25 words copied verbatim. After parsing, verify `quote` occurs in the document text; drop and
  count items whose quote is not found (this is the hallucination rate — report it).
- Invalid JSON / schema failure → retry once with the validation error appended; then record
  `ok=false` and move on. Never silently fill defaults.
- Point in time: the extracted fact inherits `available_at` from its source document.

## Procedure

1. Write the schema and prompt template under `pX_.../prompts/` with a version string.
2. **Pilot:** run on 5 documents; print outputs; hand-check every item against the source.
3. Fix the prompt, bump the template version (invalidates cache for that task only).
4. **Scale** in batches (default 10 docs per batch, sequential) to respect usage limits; the cache
   makes the run resumable after interruption.
5. **Evaluate:** hand-label a sample (≥ 30 items or 10%, whichever is larger) and report
   precision, quote-verification failure rate and schema-failure rate in the module report.

## LLM look-ahead control

When text features feed a backtest, also produce a masked variant (company names → `[COMPANY]`,
dates → `[DATE]`, tickers removed) and run both through `validate`. A large gap between them
suggests the model is using memorized outcomes.
