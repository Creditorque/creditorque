# 0009 — Statistics that selective completion and family splitting cannot move

Status: proposed    Date: 20261120T0500 ET

## Context
Quant review 2 (20261120) found paths to a PASS that remain after the fixes from review 2.
These come from how the statistics are defined, not from missing checks:

1. **Completing only the good trials shrinks V.** N counts every registered trial, but the
   variance of Sharpe ratios V that sets the deflation benchmark comes from completed trials only.
   Example: 200 noise trials are registered; the best is completed with 4 near-copies and the rest
   are abandoned. V falls from 0.0042 to about 0.0001, and DSR rises from about 0.5 to 0.97–1.00
   (10 of 10 seeds). The capping fixes from review 2 block a PASS only because that probe's caller
   omitted inputs. A fully specified strategy would still pass.
2. **Splitting trials into families defeats N.** 200 noise trials in 200 one-trial families:
   the best PASSes 10 of 10 with family N = 1. The project-wide DSR (0.26–0.63) is only a note,
   and the `verdict` field that p5 and the site read still says PASS.
3. **Open families give plain verdicts.** A report on an open family says "provisional" in its
   reasons and in a `provisional` field, but its `verdict` can still be PASS.
4. **The smoothed-returns gap.** With Bartlett weights, returns smoothed at lag 3 (monthly) or
   lag 21 (daily) still pass 7.0–8.4 % of the time at true Sharpe 0, against a 7 % bound.

## First principles
DSR asks: "how good would the best of N noise trials look?" Both the N and the spread of those
trials must describe everything tried, not only the part the researcher chose to finish or to
group together. A researcher controls which trials complete and how trials are grouped, so
neither choice may make the benchmark easier.

## Proposed changes (each can be accepted separately)
1. **V floor.** V = max(V_family, 1/(T_eff − 1)): the spread of Sharpe ratios among noise trials
   is at least their sampling variance. Below that, completed trials are near-copies, and their
   spread says nothing about the trials that were not run.
2. **Project-wide DSR caps.** A PASS also needs project-wide DSR ≥ 0.95; otherwise
   INCONCLUSIVE with "passes at family level only". This makes the current note binding.
3. **Open family caps.** A verdict on an open family is at most INCONCLUSIVE until the family is
   closed. Closing is cheap, so this costs only discipline.
4. **Smoothing shortfall: accept, or fix with a pre-registered test.** Either accept 7–8.4 % on
   lag-concentrated smoothing as a documented limit of p2 v1, or replace the Bartlett taper with
   a flat window (uniform weights up to one year). The fix would be judged on a smoothing pattern
   not yet used (lag 6, θ = 0.6) and on the existing generators, with the same 7 % and 80 %
   bounds fixed before the run.

## Consequences
- Items 1–3 can only lower verdicts. Item 1 makes DSR stricter when a family's variants are
  similar, which is the normal case for a parameter sweep. Case 4 must be re-checked: its 8
  variants have median correlation 0.74–0.81, so V_family may fall below the floor.
- Item 2 means one project with many families gets harder to pass over time. That is the
  intended cost of running many experiments.
- How we will know it was wrong: case 6 power at true Sharpe 1.0 over 20 years falls below 80 %,
  or case 4 is REJECTed.
