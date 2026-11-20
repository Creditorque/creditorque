# 0023 — p3: an agent-labelled reference set picks the classifier for the 7,100 filings (pre-registered)

Status: accepted    Date: 20261120T1440    Amends: [0021](0021-p3-event-labels-and-text-source.md)

## Context
After ADR-0022, 7,100 candidate filings need a classifier (`reports/p3/candidates/summary.json`).
ADR-0021 assumed one `claude -p` call each: about 7 hours of subscription quota. Two cheaper
routes exist: the Anthropic Message Batches API (half price, results within a day, most within an
hour) with a small model, and a decision endpoint on OpenRouter (Jev) that returns a class and
no text, priced per input token only. Their accuracy on this task is unknown, and no labelled
filing exists to measure it.

**What is already known.** Counts and document sizes only (design 04 §3). No candidate text has
been read by a person, a rule beyond ADR-0021's, or a model.

## Options
1. Keep ADR-0021: `claude -p` (Sonnet) on all 7,100. No measurement of its error before use.
2. Pick the cheapest route on vendor accuracy claims. Those claims are for other tasks.
3. **Label a random sample by two independent agents, run every candidate classifier on the
   same sample, and take the cheapest one that clears fixed bars.**

## Decision
Option 3.

- **Sample.** 150 filings from the 7,100 LLM-route filings, stratified in proportion to the
  routes of design 04 §3 (new issue 62, "tender offer" only 57, other 31), seed 20261120.
- **Input.** Every labeller and classifier sees the same text: `labels.llm_text` of the chosen
  notice document (windows of 1,000 characters around each phrase match, at most 6,000
  characters). The full run uses the same input.
- **Reference labels.** Two agents label each filing from a written guide (ADR-0021's event
  definition): Opus 5.5 and Fable 5.2 through `claude -p`, one call each (300 calls, approved
  20261120). Each answers `event`, `not_event` or `unclear` with a quote. The reference label is
  kept where both agree on `event` or `not_event`; anything else is unclear, counted, not scored.
  Two different models, neither of them a candidate, share fewer blind spots than one model
  twice (ADR-0014 used one).
- **Candidates.** Sonnet 5.5 and Haiku 5.5 through the Batches API with the ADR-0021 prompt and
  schema; Jev through OpenRouter's decision endpoint with the same definition. Each is one pass
  over the 150 (450 calls, about a dollar). The keys come from `.env`; the responses are cached
  on disk like every other LLM call.
- **Score.** On agreed rows: precision and recall of `event`, each with a Wilson 95 % interval.
- **Choice.** The cheapest candidate (Jev, then Haiku, then Sonnet) whose precision is at least
  0.9 and recall at least 0.85 (point estimates) labels the 7,100. If none clears both, Sonnet
  through `claude -p` as in ADR-0021. The choice is reported before the full run.
- **Source span.** Claude candidates keep ADR-0021's quote check. Jev returns no quote; its
  source span is the document id with the character offsets of the excerpt, which CLAUDE.md
  allows ("document id + character offsets or short quote").

**Expectations (written before any label exists):**
- L5: the two labellers agree on at least 85 % of the 150. Wrong if lower: the guide is
  ambiguous; it is revised in a new record before any candidate is scored.
- L6: Sonnet 5.5 clears both bars.
- L7: Jev does not clear the precision bar (its reported accuracy on other tasks is 85–88 %).

## Consequences
- `CLAUDE.md` (LLM usage) allows the Batches API and the decision endpoint for classification,
  under the same cache and source-span rules.
- The reference set measures agreement with two agents, not truth (ADR-0014's caveat). The
  ADR-0021 audit still runs on the final labels.
- Events outside the 6,000-character excerpt are invisible to every method alike; the audit's
  recall stratum measures part of that.
- With an event share near 30 %, about 45 agreed events bound recall to roughly ±0.1; a share
  far lower widens the interval, which the report states.
