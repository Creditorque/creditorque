# 0009 — Statistics that selective completion and family splitting cannot move

Status: accepted 20261120 (items 1–3 applied; item 4 decided by the pre-registered test below)    Date: 20261120T0500 ET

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

## Pre-registered test for item 4 (fixed 20261120 before any run)
- **Change under test.** Flat weights w_k = 1 for k = 1..L in the long-run variance factor,
  L = min(periods per year, T // 4), replacing the Bartlett taper. The AR(1) factor and the
  floor of 1 stay.
- **Held-out pattern.** r_t = e_t + 0.6 e_(t−6), monthly, not used in any earlier run.
- **Cells.** Case 6 as it stands (500 series per cell, seed 0, 5 / 10 / 20 years, true Sharpe
  0 / 0.3 / 0.6 / 1.0) for the three existing generators plus the held-out pattern, and daily
  returns smoothed at lag 21 (r_t = e_t + 0.8 e_(t−21), 5 years, 500 series, true Sharpe 0).
- **Adopt the flat window only if all hold:** false positive ≤ 7 % in every true-Sharpe-0 cell
  (all five generators); power ≥ 80 % at true Sharpe 1.0 over 20 years for every monthly
  generator.
- **Otherwise** keep Bartlett and record the shortfall as an accepted limit of p2 v1. No other
  window is tried against these generators.

## Outcome (20261120, applied in Design 02 v0.8)
- Items 1–3 implemented. Case 4's DSR stays at 0.99 to 1.00 under the V floor on all 5 seeds;
  cases 1–5 verdicts unchanged. Case 6b criteria still met; market-beta noise PASS fell from
  13–15 % to 9–9.5 %.
- Item 4: the flat window failed the false positive criterion of its pre-registered test (held-out
  lag 6: 8.0 / 6.8 / 7.6 %; lag 3 at 5 and 10 y: 8.8 %; daily lag 21: 8.8 %). Its power criterion
  was met, at a cost (fat-tailed 20 y: 89.8 % against Bartlett's 95.4 %). Bartlett is kept; the shortfall is an accepted limit of p2 v1 (Design 02 §8, §10).
- Not covered by this record: for signals, BH still runs within the family only.

