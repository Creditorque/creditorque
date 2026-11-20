# 0014 — p4 precision sample labelled by two independent LLM agents

Status: accepted    Date: 20261120T0940

## Context
Design 05 §8 and L09 ask for hand labels on at least 30 extracted items per type, labelled by
someone who did not tune the extraction template. No person will label in this prototype. The
tuner (the assistant that wrote and revised the template) must not label either: it saw the
pilot items and would grade its own work.

## Options
1. Skip the precision measurement; report only the quote failure rate. That rate says nothing
   about whether values, units and periods are right (L09 §7 q1).
2. One LLM agent labels. Cheap, but its error rate is unknown and its errors may correlate with
   the extractor's.
3. Two LLM agents label independently from a written guide and only the sample sheet; a row is
   scored only where they agree, a disagreement counts as unclear, and the agreement rate is
   reported.

## Decision
Option 3.

- **Sample:** 30 kept items per kind (metrics, debt instruments, commitments, events), uniform
  random with seed 20261120, from the 25 issuers not in the pilot (`precision.draw`). The
  design's "or 10 %, whichever is larger" is dropped: the interval width depends on the number
  labelled, not on the share of the population, and 30 per kind already bounds a precision near
  0.9 to about ±0.1.
- **Labellers:** two agents on a different model from the extractor (Opus labels, Sonnet
  extracted), each reading only `GUIDE.txt` and the sheet (quote with 400 characters of context
  each side), told not to use knowledge of the company or of later events.
- **Score:** per kind, correct / (correct + wrong) on agreed rows, with a Wilson 95 % interval;
  unclear and disagreements are counted, not scored.

## Consequences
- The report says "agent-labelled", never "hand-labelled". It is evidence about precision, not
  a human audit.
- Two agents from one model family can share blind spots (agreement is not accuracy). The
  agreement rate bounds label noise between them, not their joint error.
- 400 characters of context can hide a table's column headers; such rows should come back
  unclear, which lowers the count scored rather than the precision.
- Wrong if: a person later labels a subset and disagrees with the agreed agent label on more
  than 10 % of rows; then agent precision is not reported without that correction.
