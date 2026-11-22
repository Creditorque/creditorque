# 0033 — p2 signal test: a p-value that is valid with few time blocks, and across issuers

Status: accepted    Date: 20261122T0908

## Context
p2 judges a binary signal by its Brier skill. A PASS needs the lower bound of a moving-block
bootstrap interval above 0 and a Benjamini-Hochberg rejection at q = 0.10 across the family;
the p-value is the share of bootstrap draws at or below 0 (`stats.bootstrap_pvalue`).

Two measured defects:

1. **Few time blocks (F77).** In the flywheel the test has 12 or 16 test dates, so the bootstrap
   resamples 3 or 4 blocks. In a world with no cause, 34% of families pass at least one spec
   (304 seeds, 95% interval 28 to 39%) against at most 10%. The raw p-values are right at 0.05
   (3.96%) and wrong in the tail: 1.8% at or below 0.0045 against 0.45%. A bootstrap over 3
   blocks has very few distinct resamples, so its tail is not a probability. F70 fits this:
   with five times the test dates the null pass rate fell to 0.
2. **Issuers (post-release review of p3, not yet a finding).** The bootstrap resamples dates
   only. In p3 the top 10% of issuers hold 48% of the events, so rows of one issuer are not
   independent evidence. Resampling issuers instead, the logistic model's 95% interval for
   skill includes 0 (-0.001 to 0.028) and the gradient-boosting model's does not (0.018 to
   0.038). These numbers come from an uncommitted check and are the expectation in the
   Consequences, not evidence for the decision.

What is fundamentally true: with B independent blocks, the evidence has about B - 1 degrees of
freedom, and no resampling scheme can create more. A valid test must get wider as B falls. A
referee must also not be fitted to a planted answer (ADR-0029, option 1), so its acceptance
condition is its error rate under a null, never whether it finds a cause.

## Options
1. **Keep the bootstrap, refuse to judge below a minimum number of blocks.** Simple and honest.
   The minimum is a convention, and above it the tail is still unmeasured.
2. **Sign-flip test on per-block skill.** Exact under symmetry with no distribution assumed.
   Its smallest p-value is 1 / 2^B, so a family of 22 at q = 0.10 needs B >= 8 before any
   member can pass: in effect option 1 with a derived minimum, and no power below it.
3. **t-test on per-block mean loss differences, B - 1 degrees of freedom.** For independent,
   roughly normal block means it stays valid at levels at or below 0.083 even when the blocks
   have unequal variances (the few-cluster result this approach rests on). It can reject with
   few blocks when the effect is large and steady. Block means of rare events are only
   roughly normal, and adjacent blocks share some overlapping labels, so validity has to be
   measured, not assumed.
4. **A re-centred or studentized block bootstrap.** Better with many blocks; with 3 or 4 it
   has the same handful of resamples as today. Rejected without a run.

For issuers: (a) leave date-only resampling and describe the limit; (b) a two-way bootstrap;
(c) a second, issuer-clustered test, with the signal judged on the larger p-value. (c) uses
the same statistic as option 3 and needs no tuning of a two-way block size.

## Decision
Option 3 for time, with option 2 as the single fallback, and (c) for issuers. Everything below
is fixed before any run.

**Statistic.** For each prediction row, d = (reference - label)^2 - (score - label)^2; skill is
positive exactly when the mean of d is positive.

**Time test.** Cut the test dates, in order, into consecutive blocks of h dates, where h is the
label horizon in periods (as now). A last block shorter than h joins the block before it. With
B blocks and block means d_1..d_B (rows weighted equally inside a block, blocks weighted
equally), t = mean / (sd / sqrt(B)) and p_time is the upper tail of Student's t with B - 1
degrees of freedom. B < 2, or sd = 0, gives p_time = 1.

**Issuer test.** With G issuers and the cluster-robust variance of the row mean of d clustered
by issuer (finite-cluster factor G / (G - 1)), p_issuer is the upper tail of Student's t with
G - 1 degrees of freedom. An issuer is the `entity_id` of the prediction rows. G < 2, or a
zero variance, gives p_issuer = 1.

**Verdict.** Both tests run against the caller's reference and against p2's past base rate.
The trial's p-value is the largest of the four. PASS needs that p-value at or below 0.025
(this replaces "lower bound above 0" and is the same condition for a two-sided 95% t-interval)
and a Benjamini-Hochberg rejection at q = 0.10 across the family. The mapping to verdicts is
unchanged (ADR-0008): a p-value above 0.025 is REJECT, where "the interval includes zero" was
REJECT before, and a missing Benjamini-Hochberg rejection caps the verdict at INCONCLUSIVE.
The bootstrap interval for skill stays in the report as a description and no longer decides
anything; the report says so.

**Calibration protocol** (flywheel as the bench; p2 code and the bench script are committed
before the confirmation run).
- Development seeds: 200-503, already seen by F77. Confirmation seeds: 1000-1303, never used.
  Seeds 0-19 and 100-139 are not used.
- Stage 1, time test alone. Passes if, in the b = 0 world, the share of seeds with at least
  one PASS is at most 10%, and in the b = 6 world decoys are at most 10% of all passes pooled
  over seeds (met trivially when nothing passes). Both are point estimates over 304 seeds, the
  same definitions as F77. Checked on the development seeds; if it passes there, run once on the
  confirmation seeds, and that run is the result.
- If option 3 fails stage 1 on the development seeds, option 2 replaces it and is confirmed the
  same way. If the confirmation run fails, that is recorded as a failure and nothing else is
  tried without a new record.
- Stage 2, time and issuer tests together, on a null the present world does not have: b = 0
  plus a persistent issuer effect on the downgrade hazard (normal on the log-odds, sd 1.0, a
  convention; the intercept re-solved for 5% a year). A persistent decoy can then match
  persistent issuers by chance. Same 10% condition, same seeds, and the stage 1 conditions
  must still hold.
- Power is reported, not required: the share of b = 6 seeds where the factor's change spec
  passes, next to today's 68% on the development seeds, which the miscalibration inflates.

## Consequences
- p2's signal verdicts change; the strategy path (Deflated Sharpe, PBO, bias checks) does not.
  The survivorship threshold and the Deflated Sharpe variance get their own record.
- p3's two signal trials are re-judged once, after stage 2 is confirmed, as a recorded re-run
  of stored predictions: no refit, no new trial, old verdicts kept beside the new ones.
  Expected before the run: gradient boosting stays PASS and logistic regression no longer
  passes. Either outcome is reported as it falls.
- The flywheel may find its planted cause less often, or never at 12 test dates. That would
  mean 40 quarters is too little evidence for a family of 22, and its acceptance bar
  (ADR-0029) needs a new record that counts false passes per family. The flywheel gains one
  world parameter (the issuer effect, default off).
- Easier: a test with a property that can be checked on a known null; the calibration script
  becomes a committed test of the referee. Harder: signals with few test dates will mostly not
  pass, and a signal carried by a few issuers will not pass.
- We will know this was wrong if the confirmation run fails; if block means are too far from
  normal for the t reference at real event rates; or if a real signal with many blocks, which
  the bootstrap judged well, is now rejected only because of the equal weighting of blocks.
