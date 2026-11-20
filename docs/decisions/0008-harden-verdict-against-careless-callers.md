# 0008 — Harden the verdict against careless callers

Status: accepted 20261120 (all nine items; item 2 as Benjamini–Hochberg)    Date: 20261120T0215 ET

## Context
Quant review 1 of p2 (20261120) found that a PASS currently rests on what the caller supplies:
timestamps, universe, splits, reference model and costs. The demo never showed this, because the
demo always supplies honest metadata. The review's ledger and check bugs are fixed without a
decision record, because they enforce rules already in Design 02. The items below change verdict
rules or methods, so ADR-0006 requires a record.

## First principles
A referee is worth only as much as the cheapest way to get a PASS out of it. Anything p2 cannot
verify must lower the verdict, not leave it unchanged. Each item below can only move a verdict
toward INCONCLUSIVE or REJECT; none can create a PASS.

## Proposed changes (each can be accepted separately)
1. **"Not checked" caps the verdict.** If the features, execution or survivorship check is WARN
   "not checked", the verdict is at most INCONCLUSIVE, unless the report carries an explicit waiver
   with its reason. A backtest with an empty cost model is capped the same way and labelled
   "zero-cost" (CLAUDE.md rule 5). Case 5 is unaffected (already REJECT).
2. **Signals pay for the number of trials.** The Brier skill interval is widened to level
   1 − α/N for the family N (Bonferroni; simple and conservative). Alternative: bootstrap p-values
   with Benjamini–Hochberg across the family, as Design 02 §5.5 already says, which has more power
   but needs the whole family before any verdict.
3. **p2 computes its own reference.** Brier skill must be above 0 against both the caller's
   reference and a p2 reference built only from past event rates. Today a zero-skill score
   against a 0.5 reference shows skill 0.86.
4. **PBO counts a tie at the median as half.** With an odd N the in-sample winner can land exactly
   on the out-of-sample median (logit 0), which the paper counts as overfit. On pure noise this
   gives mean PBO 0.60 at N = 5 and REJECT 54 % of the time (review, 200 seeds). Counting a tie as
   half restores mean 0.5. This departs from the paper's definition and says so in the report.
5. **Effective sample size uses all lags up to one year.** T_eff = T / (1 + 2 Σ w_k ρ_k) with
   Bartlett weights, k ≤ q. The lag-1 version gives an 11.6 % false PASS rate on returns smoothed
   at lag 3. Add a smoothed-returns generator to case 6.
6. **Trials abandoned before PBO count against it.** If PBO is not assessed because failed or
   abandoned trials left fewer than 4 completed out of 4 or more registered, the verdict is at most
   INCONCLUSIVE.
7. **Reports go stale.** Every report records the family N it used. When the family's N grows,
   the report is marked stale and re-evaluated with the final N when the family is closed.
8. **A look-ahead check that does not use timestamps.** Promote the delay canary from stretch:
   re-run with features lagged one more period. If Sharpe falls by more than 60 %, the verdict is
   at most INCONCLUSIVE.
9. **Test ADR-0007 before relying on it.** Run case 6 on whole families (noise, all-good, mixed;
   odd and even N) and report the false PASS and false INCONCLUSIVE rates. The review notes that
   in CSCV the winner is profitable out of sample in nearly all splits whenever the family's
   full-sample Sharpe is clearly positive, so ADR-0007's REJECT branch may almost never fire. The
   review also notes that 0 is the wrong benchmark for long-biased strategies. If this study shows
   a false PASS rate above nominal, ADR-0007 is superseded.

## Consequences
- More verdicts become INCONCLUSIVE; none become PASS. Demo cases 1, 2, 3, 5 stay REJECT.
- Case 4 must be re-checked under 4 (N = 8 is even, so no change expected) and 8.
- How we will know it was wrong: case 6 power at true Sharpe 1.0 over 20 years drops below 80 %.

## Outcome (20261120, applied in Design 02 v0.6)
- Items 1–8 implemented. Item 2 uses BH (q = 0.10, p = 1 for unfinished trials). Item 8 is
  computed by p2 from the weights (one extra period of fill delay), not by re-running the caller.
- Item 5 fell short on its own test: the lag-3 smoothed generator still shows 7.0 % to 8.4 %
  false positives (bound 7 %). Bartlett weights under-estimate that variance factor (1.75 vs
  1.98). Left open rather than tuned against the same generator.
- Item 9 ran: all three pre-registered family criteria met, so ADR-0007 stands (Design 02 §8).
- Power check: Sharpe 1.0 over 20 years still passes 95.4 % to 99.8 % (bound 80 %).
