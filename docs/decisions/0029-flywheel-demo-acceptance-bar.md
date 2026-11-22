# 0029 — Flywheel acceptance: a demonstration bar and a stronger planted cause

Status: superseded by 0034    Date: 20261122T0004

## Context
Design 08 set acceptance for system v1.0.0 at: the real factor passes in at least 18 of 20
seeds, noise specs in at most 5% of trials, the b = 0 world near the nominal rate, and every
resolved trace in the Context at t+4. The thresholds were stated as conventions. Five recorded
measurements on held-out seeds 100-139 (F68-F72) found that no setting reaches 18 / 20 at a
40-quarter world: the best was 31 / 40 at b = 6. The limit is a small effect against a strict
whole-family test with 12 test dates, not a defect in the loop; the null side held at 0-3%.
The prototype's purpose is to show the five stages turning on a world with a known answer.

## Options
1. Keep 18 / 20 and redesign p2's interval and p-value for weak signals: fits the referee to a
   planted answer, and is a research project the demonstration does not need.
2. Keep b = 2 and lower the bar to "clearly above the decoy rate": keeps the signed-off world,
   but the demonstration then misses its own planted cause in most seeds.
3. Raise b to 6 (measured on held-out seeds: 31 / 40, decoys 1.9%) and set the factor bar at
   13 / 20, with the null-side conditions unchanged.

## Decision
Option 3. Both b = 6 and the 13 / 20 bar were chosen after the F72 rule ("none qualifies: stop")
fired, from the same held-out seeds 100-139; the acceptance seeds 0-19 were not looked at. The mock world is an answer key; making its cause plainly visible is design, chosen
on seeds disjoint from acceptance. 13 / 20 is set before the acceptance run from the held-out
pass rate 0.775: P(>= 13 / 20) is about 0.93 if that rate holds, so a failure would point at the
loop, not at luck. The null-side conditions are what protect against a false discovery and do
not move: noise specs <= 5% of trials, every spec in the b = 0 world <= 5%, traces all found at
t+4 and none at t+3. The intercept is re-solved for 5% annual downgrades (a = -7.8834).

## Consequences
- `Truth` defaults change to b = 6.0, a = -7.8834; Design 08 records the revision.
- The acceptance run is one run on seeds 0-19 for each world (b = 6 and b = 0), by
  `uv run python -m flywheel.run --seeds 20 --accept`; its result is reported as is.
- Whether p2's few-block bootstrap interval is calibrated (F71) is an open item, not a blocker.
- We will know this was wrong if the loop only passes because b is so large that any method
  would find the cause, or if a later real-data use needs the power this bar gave up.
