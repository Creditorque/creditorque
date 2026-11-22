# 0034 — The flywheel stands alone: its own judge, an 80-quarter world, a bar counted per family

Status: accepted    Date: 20261122T1035

## Context
The flywheel prototype (ADR-0028) borrowed the platform's referee, ledger, splitter and
point-in-time helper. Two things followed. First, a defect in the referee had to be fixed
through the flywheel, with sweeps of 304 worlds and the whole repository's checks on every
change, which is the opposite of a light prototype. Second, the referee's corrected signal test
(ADR-0033) cannot pass anything with fewer than 6 time blocks, and a 40-quarter world gives the
first judgement 3 or 4, so the loop found nothing (F79) and the acceptance bar of ADR-0029 no
longer held. The owner's direction: build only the flywheel, without what came before it.

What is fundamentally true: the evidence about a slow cause is counted in independent time
blocks, one per label horizon. A world must be long enough for the claim it is asked to make.
A prototype is worth its speed of change, so it should carry only what it uses.

## Options
1. **Keep the imports, lengthen the world.** Smallest change; every flywheel change still drags
   the platform's 1,900 lines of referee and its checks.
2. **Own judge inside the package, same repository.** About 200 lines: ledger, walk-forward
   split, the sign-flip and issuer tests, Benjamini-Hochberg. The flywheel imports nothing
   else here; the older modules stay as they are at v1.1.0.
3. **A new repository.** The cleanest break; loses the shared history and needs new tooling.

For the world: (a) 80 quarters with the first turn at quarter 68; (b) keep 40 quarters and cut
the idea family so fewer blocks suffice; (c) a stronger cause. (b) and (c) cannot help: below
6 blocks no p-value reaches 0.025 whatever the family or the effect.

## Decision
Option 2 with (a).

- `flywheel/judge.py` is the only judge of the flywheel. A spec passes when the larger of two
  one-sided p-values is at most 0.025 and Benjamini-Hochberg at q = 0.10 across the closed
  family rejects it: a sign-flip test over blocks of one label horizon, and a t-test clustered
  by issuer, both on the loss difference against the training-fold downgrade rate. This is
  ADR-0033's test with one reference: the judge and the reference now live in the same
  package, so a second reference guarding against the caller's choice has nothing to guard.
- `flywheel/pit.py` and `flywheel/llm.py` are small copies of the helpers it used.
- The run's world is 80 quarters and the first turn is quarter 68, so 12 turns as before and
  13 or 14 time blocks at the first judgement. The world generator's default stays 40 quarters
  for unit tests.
- Acceptance, on seeds 0-19, replacing ADR-0029's bar. Fixed here before the run:
  1. the planted factor passes in at least 13 of 20 seeds (unchanged);
  2. decoys are at most 10% of all passes in the b = 6 world (the rate the family test
     controls, not a share of spec trials: F77);
  3. at most 2 of 20 seeds pass any spec in the b = 0 world;
  4. traces reach Know at t + 4 and never at t + 3 (unchanged).
- Seen before fixing this, and so not acceptance evidence: on development seeds 200-219 the
  factor passes in 19 of 20, no decoy passes, and no b = 0 seed passes a spec.
- If the acceptance run fails, the result is recorded as failed and the next step is one world
  change in a new record, not a change to the judge.

## Consequences
- Easier: a flywheel change touches one package and `make flywheel-test`; the judge can be read
  in one sitting. Harder: two implementations of the same tests exist; a fix to one does not
  reach the other. The platform's rule "one referee" keeps holding for p1 to p5; the flywheel
  is the stated exception.
- ADR-0029's bar is superseded. ADR-0028's scope stands except "uses the platform's referee".
  The scripts under `scripts/flywheel_*.py` measured the platform referee and reproduce only at
  tag v1.1.0.
- Not measured: neighbouring time blocks share labels that overlap their boundary, while the
  sign-flip test assumes independent blocks.
- We will know this was wrong if the two implementations drift in what they pass, or if 80
  quarters turns out to hide a defect that a shorter world showed.
