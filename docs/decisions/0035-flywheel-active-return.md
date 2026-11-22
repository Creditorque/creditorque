# 0035 — The flywheel measures what its decisions earned: active return after costs

Status: accepted    Date: 20261122T1109

## Context
Invest trades on the scores and records a cost per trade, but nothing measures what the
trades earned. The run reports how well the scores forecast (realized Brier) and never whether
acting on them paid. The mock world already publishes each issuer's quarterly return: carry of
1.25%, minus 8% in the quarter of a downgrade.

What is fundamentally true: a forecast is worth what the decision it changes earns after the
cost of making the change. A book that sells a name must hold something else, so the result
depends on where the proceeds go.

## Options
1. **Proceeds held as cash.** An underweight then gives up carry for certain and pays only if
   the quarterly downgrade probability is above 1.25 / 8 = 15.6%. The rule trades at 10% over
   four quarters, so this loses by arithmetic and measures the funding choice, not the signal.
2. **Fully invested book.** Proceeds are spread over the other names. The active return is
   then the difference between what the underweighted names and the rest earned: the signal's
   ranking, which is what the stage is meant to use.
3. **Leave it unmeasured** until Invest is deepened further.

## Decision
Option 2.

- Learn settles the book held since the last turn on the returns of the quarter ending at t:
  weights are 1/N plus the active weights, rescaled to sum to 1; active return = the book's
  return minus the equal-weight return. Sums over turns are not compounded.
- A trade has two legs of equal size, the trade and its funding, and Invest charges 25 bp on
  both. The turnover rail still counts one leg.
- One acceptance condition is added to ADR-0034's four: the active return after costs is above
  zero in at least 13 of 20 seeds of the world. A seed where nothing passed has no trades and
  counts as not above zero. 13 is the same demonstration bar as the factor condition and a
  convention. The no-cause world gets no return condition: with no pass there is no trade.
- Fixed before any run. The condition is run once on seeds 0-19; a failure is recorded as a
  failure and the threshold, the cost and the rule are not tuned to it.

## Consequences
- A run has 12 turns and so 11 settled quarters of about 1 downgrade per 80 issuers each; one
  seed's active return is mostly luck, which is why the condition is a rate over seeds.
- A round trip costs 4 legs × 25 bp = 1% of the traded weight. The condition can fail on costs
  even when the ranking is right; that would be a result about the trading rule.
- Costs are charged on all 12 turns and only 11 quarters settle, so the last turn's trades are
  cost with no return yet. The measure errs against the book.

## Revisit if
Invest gains sizing or an optimizer, or the measured rate is unstable across fresh seeds.
