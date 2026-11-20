# 0018 — p4 thesis v3: only covenant amendments that show distress are falsifiers (pre-registered)

Status: accepted    Date: 20261120T1126

## Context
Thesis v2 (ADR-0017) fixed the dating of falsifier events and still failed E3: 21 of the 28
other issuers have a relevant alert. 53 of the peers' 55 falsifier alerts are covenant
amendments, at 20 issuers (`reports/p4/replay_v2/summary.md`). A covenant amendment has no
direction in the fact store: a waiver granted after a breach and a routine maturity extension are
the same event type. A bond holder's thesis breaks on the first, not the second.

**What is already known.** The idea of directing the amendment event comes from reading v2's
result, so v3 is not a blind design. What is not known when this is written: any direction
label. No label exists yet, and no one has counted which issuers' amendments would read as
distress. The labels, not the idea, are the new evidence.

## Options
1. Stop p4's thesis work at v2; record that undirected events give no separation. Honest, but
   leaves untested whether a direction would change it.
2. Rule-based direction from keywords in the quote ("waiver", "forbearance", "default").
   Cheap and deterministic, but a 25-word quote often names the amendment without its reason,
   and keyword lists are tuned by whoever reads the hits.
3. **One LLM call per amendment** on a masked excerpt of the filing around the quote, three
   labels. Reads the reason where the text gives it; the model may recognise the issuer.
4. Direct every event type at once (also refinancing, debt repurchase, rating action). More
   coverage, but more new design choices made after seeing v2.

## Decision
Option 3, for covenant amendments only.

- **Labels.** `distress`: the text shows the issuer needed relief from its lenders (a waiver of
  an actual or expected default or covenant breach; forbearance; a financial covenant test
  suspended, removed or made easier; or an amendment the text links to weak results, liquidity
  pressure or going-concern doubt). `routine`: an ordinary change with no sign of such relief
  (extension, size, pricing, parties, changes to allow a transaction, technical changes).
  `unclear`: the excerpt does not say enough. An amendment that both extends and eases a test is
  `distress`. Prompt: `p4_knowledge_layer/prompts/amendment_direction.py`, version 1.
- **Input.** 400 characters either side of the item's quote (as in the precision sheet,
  ADR-0014), with the issuer's names, tickers and defined terms replaced and years shifted
  (ADR-0016's masker). The label uses only the document the item came from, so it is known when
  the document is. The model is told to use only the excerpt.
- **Thesis** `standard_v3.toml`: v2 copied unchanged plus
  `require_direction = { covenant_amendment = ["distress"] }`. `unclear` does not count: the
  thesis breaks on evidence of distress. Defaults and bankruptcies count as in v2.
- **Scope and calls.** All 98 extracted covenant-amendment items (23 issuers), one call each,
  cached (`p4_amendment_direction`).
- **Pilot first.** 20 items drawn at random (seed 20261120) from the 28 issuers that are neither
  the event nor the control issuer; the labels and reasons are reviewed before the rest run. The
  prompt may change after the pilot only to fix labels the review finds wrong against the
  definitions above; a change bumps the prompt version, is logged in the journal, and every
  label is then made with the final prompt. The event and control issuers' items are never in
  the pilot, so no prompt change is tuned on them.
- **Inputs hash.** As in ADR-0017, now also over each amendment's label; completion refuses
  changed inputs.
- **Sensitivity (pre-registered, does not change the verdict).** E3's count with `unclear`
  also counted as distress, reported beside the result.

Trial `p4-replay-standard-v3-directed`, family `p4_replay` (its fourth trial), steps
`--step direction_pilot`, `--step direction`, `--step replay_v3`, report
`reports/p4/replay_v3/`.

**Expectations: ADR-0015's E1–E4, restated word for word** (reported whatever the outcome):
- E1: the event issuer has at least one relevant alert, the first at least 90 days before the
  event.
- E2: the control issuer has fewer relevant alerts than the event issuer.
- E3: fewer than half (at most 13) of the other 28 issuers have any relevant alert.
- E4: contradictions are common (at least one issuer in three has one), because extraction
  errors and different definitions (cash with or without restricted cash) both produce them.

**Pass is conditional.** If E1–E3 all hold, the result is reported as "separates, pending a
look-ahead check", not as evidence that the alerts carry information. ADR-0016 found that
masking did not stop the model naming the issuers, and here the model itself chooses the
label, so a model that remembers which issuer later failed could label that issuer's amendments
as distress. A stronger-masking trial (new ADR) must then show the event issuer's labels do not
depend on recognising it. If E1–E3 do not all hold, no masking trial is run for this thesis.

## Consequences
- The verdict tests one question: does the direction of an amendment, read from the filing,
  carry what the undirected event did not?
- Amendments whose excerpt gives no reason fall to `unclear` and are lost as signals; their
  count is reported, and the sensitivity shows what counting them would do.
- Label errors are not measured by an independent labeller in this trial; the pilot review is
  the only check. If the result turns on a few labels, those labels are the first thing to
  check.
- Wrong if: the pilot review finds the labels wrong often enough that the definitions, not the
  prompt, are at fault (then a new ADR with new definitions), or `unclear` is the majority
  label (then the excerpt is too short to carry direction and option 3 is not tested by this
  trial).
