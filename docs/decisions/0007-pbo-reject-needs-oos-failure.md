# 0007 — PBO rejects only when the selected strategy fails out of sample

Status: accepted 20261120 (proposed 20261119T2319 ET) · Supersedes the PBO line of ADR-0006's verdict rule

## Context
ADR-0006 pre-registered the verdict rule "REJECT if PBO ≥ 0.6". The first full p2 demo run
(5 seeds) REJECTED the clean case (demo case 4) on 2 of 5 seeds, with PBO 0.83 and 0.67.

In both seeds the variant chosen in-sample was profitable out of sample in **100 %** of the
12,870 CSCV splits (median out-of-sample annualized Sharpe 0.80 and 0.96). Every variant in the
family carries the true signal, so which one wins in-sample is close to arbitrary, and the
in-sample winner lands below the out-of-sample *median variant* about half the time. PBO then
says, correctly, that selection added nothing; the rule read that as "overfit" and rejected a
real effect.

First principles: PBO answers "does picking the in-sample best help out of sample?" It does not
answer "does the picked strategy work?" Those differ exactly when the family is all good (PBO
near 0.5, strategy fine) or all noise (PBO near 0.5, strategy worthless). Measured on pure noise,
PBO for a single family has mean 0.5 and standard deviation 0.13 to 0.20, so it cannot separate
the two cases by itself. What separates them is the selected strategy's out-of-sample result:
on the noise family (case 5) the winner is profitable in about 50 % of splits; on the clean family,
in 100 %.

## Options
1. **Keep the rule.** Honest to the pre-registration, but it rejects real effects whose variants
   are interchangeable, which is the normal situation for a well-specified parameter sweep.
2. **Drop PBO from the verdict, report it only.** Simple; loses the one check that catches a
   selection process that actively picks losers (PBO high and the winner fails out of sample).
3. **REJECT on PBO only when the selected strategy also fails out of sample:** PBO ≥ 0.6 *and* the
   in-sample winner's out-of-sample Sharpe is ≤ 0 in at least half the splits. PBO ≥ 0.6 with a
   winner that holds up becomes INCONCLUSIVE with the reason "selection added nothing; variants
   interchangeable". PASS still needs PBO < 0.5 or "not assessed".

## Decision
Option 3, accepted by the project owner on 20261120. Implemented in `p2_research_validation/verdict.py`
(`WINNER_OOS_FAIL_SHARE = 0.5`); when the winner's out-of-sample share is unknown, a high PBO still
rejects. Case 4's pre-registered expectation (PASS) is **not** changed: on the two seeds where PBO
is high it now gets INCONCLUSIVE, and `reports/p2_demo/summary.md` lists both as mismatches.

## Consequences
- Option 3 cannot turn a REJECT into a PASS through PBO: its best outcome is INCONCLUSIVE. A family
  of interchangeable good variants therefore needs a separate argument (or a family where selection
  matters) to reach PASS.
- This changes a pre-registered rule after seeing results, which ADR-0006 exists to prevent. What
  makes it defensible: the results are synthetic demo results whose purpose is to test the
  referee; no real strategy has been judged yet; and the reason is a property of PBO derived
  above, not a wish for case 4 to pass. Each of these must stay true: the rule is not changed
  again on the basis of real results.
- Option 3 makes the verdict harder to game in one direction (a sweep of good variants is not
  punished for being good) and no easier in the other (noise is still rejected by DSR, and a
  selection that picks losers is still rejected).
- How we will know it was wrong: case 6 extended to families (noise families and all-good
  families) shows a false PASS rate above the nominal level, or a real-data family whose winner
  holds up out of sample later fails on fresh data.
