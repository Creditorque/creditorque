# 0036 — The loop closes: Signal suspends a spec on its live record, in blocks of one horizon

Status: accepted    Date: 20261122T1229

## Context
Learn has written traces since step 2 and no stage has acted on them, so the five stages were
a line, not a loop. A first attempt (step 4b, F83) suspended a spec when the mean of at least
200 resolved scores was not above zero. It suspended the planted factor in 10 of 20 seeds:
200 scores of one decision date share one label window and are one block of evidence, and a
12-turn run never holds more than two.

What is fundamentally true: evidence about a slow cause is counted in blocks of one label
horizon (ADR-0034), live as in a backtest. A rule that stops a signal needs several of them,
and a test of such a rule needs a world in which stopping is the right answer.

## Options
1. **Leave the loop open** and state it.
2. **A longer run only.** The record then holds enough blocks, but in a world whose cause
   never stops the rule can only be shown not to fire.
3. **A longer run and a second world whose cause stops**, with a rule in block units and a
   bar on each kind of error.

## Decision
Option 3.

- Learn appends each resolved score's loss difference against the reference (the event rate
  of the fit's rows, a new `Score.ref`) to the PIT store, dated by the score's decision.
- Know gathers them per spec into complete blocks of 4 decision dates (`SpecRecord.blocks`).
- Signal suspends a spec whose record holds 3 consecutive blocks with a mean at or below zero.
  The record only grows and a suspended spec adds nothing, so a suspension never lifts.
- The run is 112 quarters (was 80) from quarter 68: 44 turns, 10 live blocks.
- A third world: the cause stops at quarter 68 (`Truth.stop_q`); the hazard is then 5% a year
  for every issuer. Financial values and earlier downgrade quarters are unchanged.
- Two acceptance conditions join ADR-0035's five: in the world, the factor is suspended at
  any turn in at most 2 of 20 seeds; in the world whose cause stops, in at least 13 of 20.
  A seed where the factor did not pass counts as not suspended.

The 3 was set on development seeds 100-119 with the rule switched off: a block was at or
below zero in 7% of 190 blocks of the world and in 87% of the other; two in a row occurred in
2 of 19 seeds of the world, three in none, and three in a row in all 19 where the cause
stopped. The bars and the 3 were in the code before seeds 0-19 were run, once.

## Consequences
- The earliest suspension is turn 15: three blocks are the scores of 12 decision dates and
  the last resolves 4 quarters later. Until then the book trades on a dead signal.
- The rule counts signs, not sizes: a spec that has become weak but still positive is kept.
- Blocks of neighbouring decision dates share part of their label windows; the rule treats
  them as separate, as the judge does.
- The acceptance run takes about 90 seconds on 8 cores (was 30): three worlds of 44 turns.
- Worlds of 112 quarters draw different random numbers from worlds of 80, so the seeds are
  new worlds; earlier per-seed numbers are not comparable one to one.

## Revisit if
The false-stop rate on fresh seeds is above the bar; a cause that weakens without stopping
matters; a suspended spec should be able to earn its way back.
