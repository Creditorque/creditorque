# 0039 — Systematic Credit trades on a score's edge over its own reference; every position has an account

Status: accepted    Date: 20261122T1818

## Context
ADR-0038 left two limits open. (1) A review measured the Forge's leverage scores as "biased
upward": the mean fitted probability of an issuer outside every theme rose from about 0.047 to
about 0.064 once the event cause was added. (2) The active-return condition could be met by a
skill alone (seed 0 found no factor and earned 2.33%), and nothing split the return by source
until step 5 of ADR-0037. Step 3 of that plan builds spread and text recipes on the same
downgrade probability, so the owner decided to settle both first.

What is fundamentally true:
- A logistic fit with an intercept reproduces the event rate of its training rows: the mean of
  its fitted probabilities equals that rate. The world's rate rose from 5% to 6.9% a year when
  a second cause was added, and the Forge, which does not know the themes, gives the correct
  probability for an issuer of unknown theme. The scores are not wrong. They moved with the
  rate of the rows.
- An underweight is funded by the other names: the weight it frees is spread over them. It
  saves the loss on a downgrade times the name's probability in excess of theirs. The
  comparison that matters is therefore a difference, not a level.
- Systematic Credit compared each probability with constants: enter above 0.10, restore below
  0.05, both built on an assumed rate of 5%. When the world's rate moved, the scores moved and
  the constants did not.
- A fully invested book's active return is exactly the sum over names of active weight x
  (the name's return minus the book's return). This is an identity, so a split of the active
  weights among owners is a split of the return with nothing left over.

Measured on development seeds 100-105 (the planted recipe's scores at every turn):

| World | Mean score | Reference (training rate) | Scores above 0.10 | Scores with edge above 0.05 |
|---|---|---|---|---|
| No shocks | 0.042 | 0.042 | 6.0% | 7.6% |
| With shocks | 0.057 | 0.058 | 10.0% | 7.6% |

The constant threshold lets two thirds more scores through in the world with shocks; the edge
over the reference lets the same share through in both.

## Options
1. **Change the Forge**: leave out of a recipe's fit the rows an approved skill explains, or
   add theme state as a control. The Forge would then depend on the Studio's approvals, which
   ADR-0037 forbids, and a spec's judged history would differ from its live scores whenever an
   approval changes.
2. **Change the constant** in Systematic Credit to 6.9%. The next cause added to the world
   breaks it again.
3. **Trade on the edge**: each `Score` already carries `ref`, the rate of someone with no
   signal measured on the rows its fit used. Compare `p - ref` with the cost of a round trip.

For the split of the return:
1. **Rerun the book once per source** and subtract. The runs interact through the turnover
   cap, so the parts do not sum to the book.
2. **Own the position**: the sources whose edge opened an underweight own its active weight,
   and each quarter's identity above is split by ownership.

## Decision
Option 3 and option 2. This is half of step 5 of ADR-0037 brought forward; the build order is
now 5a (this record), 3, 4, 5b, and the system versions shift by one (below).

**The rule.** A score's edge is `p - ref`. Underweight when any approved source's edge is
above `4 x cost / loss` (0.05 at 10 bp and an 8% loss, derived as in step 4c, not searched);
restore when every edge is below zero or no source scores the name; no trade in between. For
a spec, `ref` is the downgrade rate of the rows its fit used. For a skill's insight it is the
rate of the same issuers when the skill did not fire (ADR-0038). The assumed 5% is gone.

**Accounts.** `Decision.sources` names the specs and skills whose edge was above the entry
when an underweight was made. They share the traded weight and its cost equally. A later
add-on belongs to the sources that made it. A restore shrinks every owner's share in
proportion and charges its cost in the same proportion. Each turn, Outcomes gives every
source its weight in each name times that name's return in excess of the book's. A source
that scores a name already held by another does not take over the position.

**Two conditions**, fixed before the run and added to the nine:
- 10: the factor's own account is above zero after costs in at least 13 of 20 seeds (the
  demonstration bar of ADR-0034; a seed that does not find the factor has no such account and
  counts as not above zero).
- 11: the sources' parts sum to the book's active return at every turn, and the accounts'
  returns and costs to the book's over the run, in every seed of the three worlds (within
  1e-9; the identity is exact and the room is for floating point).

| | Development seeds 100-119 | Acceptance seeds 0-19, both runs |
|---|---|---|
| Factor's own account above zero after costs | 20 | 18 (every seed that found the factor) |
| Largest gap between accounts and book | 1.7e-17 (first check) | 1.4e-17 (first check), 4.1e-16 (second) |
| The other nine conditions | hold | hold, with the counts of ADR-0038 |
| Active return after costs above zero | 20 | 19 |

Seeds 0-19 were run twice, and both runs are reported. A review of the first run found that
condition 11 compared each turn's parts with the book and never read the accounts themselves:
an account that overwrote its return would have passed. The check now also compares the
accounts' returns and costs with the book's over the run, treats a value that is not a number
as a failure, and `Learn` refuses an overweight and keeps the cost of a trade in a name nobody
owns in an account of its own. No trading rule changed between the runs: the verdict and
every per-seed summary of the three worlds are identical in the two, except the gap, which is
1.4e-17 under the first check and 4.1e-16 under the second (it now adds up a whole run).

Accounts over seeds 0-19, as a share of NAV summed over the 20 seeds:

| Source | Seeds with an account | Above zero after costs | Median after costs | Before costs | Costs |
|---|---|---|---|---|---|
| The leverage signal | 18 | 18 | 1.28% | 0.290 | 0.066 |
| The PM's true skill | 18 | 18 | 0.89% | 0.206 | 0.013 |
| The narrowed skill | 10 | 10 | 0.26% | 0.031 | 0.002 |

**What did not change.** ADR-0038 guessed that the higher scores explained the number of
trades. They do not: the median number of decisions per seed is 3,972 against 3,978, and total
costs are 0.0801 against 0.0803 of NAV. The turnover cap sets the trading: the book trades
4.6% of NAV a turn under a cap of 5%. Before costs the 20 seeds earn 0.527 against 0.518, and
the median after costs is 2.34% against 2.32%. Where the leverage cause stops, the median
number of decisions falls from 1,816 to 1,272.

Versions: Systematic Credit 0.6.0, Outcomes 0.7.0, system 1.7.0. Step 3 of ADR-0037 becomes
system v1.8.0, step 4 v1.9.0, and the rest of step 5 (the seven named parts and the theme
cap) v1.10.0; their conditions are numbered 12, 13 and 14.

Reproduce: `uv run python -m flywheel.run --seeds 20 --first-seed 100 --accept` (development)
and `uv run python -m flywheel.run --seeds 20 --accept` (about 3 minutes each on 8 cores).

## Consequences
- The entry and exit no longer depend on how many causes the world has. A recipe on spreads
  or text in step 3 is compared with its own reference in the same way.
- The positions the leverage signal opened pay for themselves in every seed that found it:
  condition 5 can no longer hide a signal whose positions lose behind a skill whose positions
  earn. This is not a run of the book on the signal alone: in every such seed the skill is in
  the same book, under the same turnover cap.
- The leverage signal pays 23% of what it earns in costs, the true skill 6%: a skill trades
  on a dated event and holds, the signal follows a quantity that moves every quarter.
- Limits. The split is by who opened the position, which is a convention: a source that would
  have opened a name another already holds earns nothing for it, and two sources that open
  together share equally whatever their edges. The accounts say what each source's positions
  earned, not what the book would lose without that source. Who keeps a position open is not
  who opened it: when a skill's window ends, a name is restored at once if no spec scores it
  and held while the leverage signal's edge is at or above zero, so a skill's account carries
  a holding period the signal chose (seed 0, where the skill trades alone, earned 2.33%
  against a median of 0.89% for the skill's account where the signal is present). The largest
  edge is taken across sources whose references are rates of different groups (all rows for a
  spec, the same issuers when not fired for a skill); the break-even is derived for the first.
  The split uses the book's return R; the equivalent form, weight x (name's return - the
  benchmark's) / (1 + total active weight), puts the rescaling in a common factor instead:
  the choice is a convention. Both transforms of the factor would count in its account; only
  the change passed. A score's probability is still
  for an issuer of unknown theme, so a name outside every theme is scored about 1.5 points
  high and its reference with it: the edge is unaffected on average, the Brier score is not.
  `ref` is a training-fold rate, so it lags a change in the world's rate by the label horizon.
  The turnover cap binds in 89% of turns, which this record observed and did not change.
- Revisit if a cause is added whose rate differs between groups the Forge can see: then the
  reference should be the rate of the name's own group, not of all rows.
