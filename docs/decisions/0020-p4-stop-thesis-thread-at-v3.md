# 0020 — p4: stop the single-event thesis thread at v3

Status: accepted    Date: 20261120T1226

## Context
ADR-0019's probe ran (26 calls). At level 1 it named the event issuer in 0 of 13 strongly masked
excerpts, so S1 holds as written. The positive control, the same probe on the 13 ADR-0018
excerpts, also named it in 0 of 13. At about 800 to 1,000 characters an excerpt is too short for
the probe to name the issuer; ADR-0016's probe named it from whole sections. So "named none" at
level 1 cannot show that the stronger masking removed recognition: the test has no power.
ADR-0019 had foreseen this and said only that S1 would then be weak evidence.

Since ADR-0015, four replay trials have run on one event at one issuer; this is the fifth.

## Options
1. Continue as pre-registered: relabel all 98 amendments (98 calls) and replay v3. This answers a
   narrower question, whether the event issuer's label depends on the rare names level 1 removes,
   but not the look-ahead question the trial was registered for.
2. **Stop the thread before any relabelling.** Record the trial as abandoned with its reason.
3. Build a stronger probe (longer excerpts, sector and era guesses). The probe would then be
   designed after seeing it fail, on the same single event.

## Decision
Option 2. Trial `p4-replay-standard-v3-strongmask` is registered and abandoned in the ledger,
reason: no power, because the positive control named none. No label was made on a strongly
masked excerpt.

- First-principles basis: whether a model's label comes from memory cannot be settled on one event
  and one amendment, whatever the masking; only more events can separate a signal from recall.
  Spending more calls on this event buys no evidence of a general signal.
- v3's standing is final for now: it separates this one event, look-ahead not ruled out. It is not
  claimed further.

## Consequences
- p4's thesis and replay code, the five trials and their reports stay as they are; ADR-0019's
  steps stay runnable.
- Further thesis work in p4 needs more replay events, chosen by a rule written before any
  replay, not more analysis of this one.
- Wrong if: a later replay on several events shows the v3 rule separates events after masking;
  then this event's result is worth revisiting with a probe that has power.
