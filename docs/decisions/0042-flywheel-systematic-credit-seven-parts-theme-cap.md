# 0042 — Systematic Credit in seven named parts; the risk model is a cap on a theme's active weight

Status: accepted    Date: 20261122T2130

## Context
Step 5b of ADR-0037, the last of its build steps (system v1.9.0 after ADR-0041). Systematic
Credit was one function: a threshold rule on a score's edge, a per-name limit and a turnover
limit. The design asks for the seven parts of a systematic process to be named in the code
(universe, alpha model, risk model, cost model, portfolio construction, execution,
attribution), for the one that was missing, a risk model, and for condition 14: the theme cap
is never breached. Attribution was built in ADR-0039.

What is fundamentally true:
- Positions that share a cause are one bet. The ten issuers linked to a theme are downgraded
  by the same shocks, so a call on the theme that proves wrong is wrong on all ten at once;
  two issuers linked to no theme share no cause the book knows of. A per-name limit does not
  see this: before this step a skill that fired on a whole theme took ten full underweights,
  5% of the book, on one event.
- A limit is worth having only if it can be breached and is checked where it could be. The
  book that matters is the one after execution: the turnover limit scales trades, so a target
  inside a limit does not by itself put the book inside it.
- In this mock world an underweight has almost no downside: every issuer earns the same
  carry, so a wrong underweight costs its trading (0.4% of its weight for the round trip) and
  nothing else. No loss figure from this world can size the cap. Saying so is better than
  deriving a number from a loss that does not exist here.
- The risk model may use only what is known at the turn: the links published by the world and
  those the PM provided. A theme nobody has linked cannot be capped.

## Options
For the risk model:
1. **An optimizer with a covariance matrix.** Rejected in ADR-0037: the mock world gives no
   ground for a covariance or a risk aversion.
2. **A cap on the number of names held in a theme.** Simple, but it must choose which names
   to drop, and that is a second alpha rule.
3. **A cap on the sum of a theme's active weights, met by scaling the theme's weights by one
   factor.** Chooses nothing among the names; a pure function of the target and the links.

For the size of the cap:
1. **A search** for the value that costs least return. A tuning, and against the rule that a
   limit is set before the run.
2. **From a loss when a theme call is wrong.** There is no such loss in this world (above).
3. **From the turnover limit**: half a turn's turnover, so a theme bet can be closed in one
   turn with half the turn's trading left for the rest of the book.

For the issuers linked to no theme:
1. **One more group with the same cap.** Would cap 170 issuers that share no cause at the
   weight allowed to 10 that share one.
2. **No group cap**; the per-name limit and the turnover limit still apply to them.

## Decision
Option 3, option 3 and option 2 (the last decided by the owner before the build).

**Seven parts** (`flywheel/invest.py`), applied in this order each turn:

| Part | Function | Does |
|---|---|---|
| 1 Universe | `universe` | The issuers known at the turn; the benchmark holds each at 1/N |
| 2 Alpha model | `alpha` | An issuer's edge: the largest `p - ref` over the approved scores on it |
| 5 Portfolio construction | `construct` | Enter at −1/N above the break-even edge, restore below zero, hold in between |
| 3 Risk model | `position_limit`, `theme_limit` | No weight beyond [−1/N, 0]; each theme's weights scaled by one factor so their sum is at most the cap in size |
| 6 Execution | `turnover_limit` | Every trade scaled by one factor so a turn trades at most 5% of the book |
| 4 Cost model | `cost` | 10 bp on each of a trade's two legs |
| 7 Attribution | `Decision.sources`, then `learn` | Unchanged from ADR-0039 |

**The cap.** `THEME_CAP = MAX_TURNOVER / 2`, 2.5% of the book: the weight of 5 of a theme's 10
full underweights at N = 200. The half is a convention. The themes are those of the knowledge
layer at the turn (`know.themes`): the published links and the PM's.

**Why the cap holds after execution.** The target is inside the cap. Execution moves the book
from the weights it holds toward the target by one factor of at most 1, so the book after the
turn is a mix of two books that are both inside the cap, and is inside it. This needs the
book before the turn to be inside it under this turn's themes: true here because every link
is available before the first turn. It is argued, and it is also tested on random books in
which the turnover limit scales most turns.

**Condition 14**, fixed before the run: in every seed and turn of the three worlds, no
theme's active weights sum to more than the cap in size, read from the book Outcomes builds
from the decisions' sizes, and the cap bound in at least one seed of the world. The check
catches a limit that is wrong or a book that execution leaves outside the cap; it uses the
sizes and the theme groups Systematic Credit reported and was given, so it would not catch
either of those being wrong. The second half is there because a cap that never binds would pass the first half
without showing anything.

**What is not changed**: the threshold rule, the costs, the turnover limit, the judge, the
world. The bars of conditions 1 to 13 are unchanged and all are run again.

## Results
Nothing was tuned: the cap was set before any run and one value was run.

Development seeds 100-119 (run `20261123T0215_v1100_dev100`), against the same seeds at
v1.9.0: all fourteen conditions hold. The largest theme weight is 2.5%; the limit scaled a
target in 85% of turns and in all 20 seeds, and the median over turns of the book's largest
theme weight is 2.41%: near the cap, and at it in 4% of turns, because the turnover limit
keeps the book from reaching a scaled target. Before costs the 20
seeds earn 0.404 of NAV against 0.723; median after costs 1.55% against 3.12%.

Seeds 0-19, run once (`20261123T0240_v1100`, about 7 minutes): all fourteen conditions hold.

| | v1.9.0 | v1.10.0 |
|---|---|---|
| Largest theme weight, any run and turn | 5.0% possible, not checked | 2.5% |
| Turns of the world in which the limit scaled a target | n/a | 89% (all 20 seeds; 76% where the leverage cause stops) |
| Book before costs, 20 seeds | 0.780 | 0.403 |
| Costs | 0.088 | 0.088 |
| Median active return after costs | 3.43% | 1.67% |
| Lowest seed after costs | 2.38% | 0.91% |
| Median where the leverage cause stops | 1.82% | 0.60% |
| Seeds above zero after costs | 20 | 20 |

The world and the seeds are the same, so this comparison holds. The other counts of the
verdict are as at v1.9.0 (factor 20, true skill 20, `event-energy` 16, decoys 0, no-cause
world 0, factor withdrawn although its cause holds in 2, which is the bar).

By source, before costs over the 20 seeds, v1.9.0 then v1.10.0: PM's skill 0.254, 0.097;
spread change 0.157, 0.101; tone 0.146, 0.089; leverage change 0.100, 0.068; `event-energy`
0.055, 0.020; the narrowed skill 0.048, 0.018; spread momentum 0.019, 0.011. The sources that
fire on themes lost about 60%, more than the half the cap takes from a theme that fires
whole; the leverage sources lost 32% to 43%. Why they lost that much was not measured:
the issuers they flag inside a theme are scaled with it, and a position there can be shared
with a skill. Three
accounts that were above zero in every seed that had them no longer are: spread change 18 of
19, tone 18 of 20, spread momentum 17 of 19.

The trading did not fall: costs are the same and decisions rose from 74,380 to 76,880. The
turnover limit binds as before. That the trading the cap frees went to positions that earned
less is inferred from these totals, not measured. In the world with no cause nothing is approved, so nothing is held and the cap is
never tested there.

## Consequences
- The book can no longer put more than 2.5% on one event. A rule that fires on a whole theme
  holds half of what it held; over the run the sources that fire on themes earned about 38%
of what they earned before.
- The limit is checked on the book Outcomes keeps, at every turn of every run.
- Limits. The cap is a convention tied to the turnover limit, not a measured risk: this world
  has no loss from a wrong underweight to measure. It caps weight, not risk: all issuers have
  the same loss on downgrade, so weight and risk are the same thing here and would not be
  with bonds of different duration or spread. Scaling a theme by one factor does not prefer
  the names with the larger edge, and it overrides the hold band: a weight held between exit
  and entry is trimmed with its theme each turn the theme is scaled, as a restore that names
  no reasons (16 of 3,347 decisions in seed 0). The guarantee after execution relies on links that do not
  change after the first turn; a link learned later could leave the book above the cap for
  the turns it takes to trade down, and nothing here handles that. Issuers linked to no theme
  have no group cap. There is no cap on the book's total active weight beyond what the
  turnover limit allows it to build.
- Revisit if links arrive during the run (trades that reduce a breach must then come before
  the turnover limit); if issuers differ in loss on downgrade (cap risk, not weight); if the
  world gains a factor structure with a known covariance (ADR-0037's condition for an
  optimizer).
