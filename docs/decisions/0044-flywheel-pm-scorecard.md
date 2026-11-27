# 0044 — The core's book is reported in a PM's units; the next steps are set by a PM's questions

Status: accepted    Date: 20261127T1301

## Context
ADR-0043 left a core that passes nine conditions. The conditions say whether the process can
be trusted: nothing reads ahead, luck is counted, the accounts add up. They do not say
whether the book is worth running. The owner asked for the view of the person who would run
it: what a PM of a systematic credit book cares about, and whether the system answers it.

What is fundamentally true:
- A PM who is measured against a benchmark is judged on a few numbers, all of them about the
  *active* return (book minus benchmark): how much of it there is after costs, how much it
  varies, the worst fall along the way, how much trading it took, and how much of the gain
  the trading ate. A result not stated in these units cannot be compared with any other book
  or with a mandate.
- Five questions follow from the job, and each is a test of the system: (1) what to trade,
  in what size, why, at what cost; (2) where the risk is, and how much of the return is the
  market's rather than the selection's; (3) which signals earn and which have stopped;
  (4) whether the backtest can be believed; (5) how the PM's own judgement gets in. This
  list is a synthesis from the domain, not from asking PMs; it is the weakest input here.
- Against them the core is uneven. It answers (4) well, and (3) in mechanism. It answers
  (1) and (2) poorly: the cost is flat, a position is all or nothing, and the world pays
  every issuer the same carry, so an underweight gives up nothing (the weakness stated in
  ADR-0042 and ADR-0043). The weak economics and the PM's unanswered questions are one gap.
- A change can be judged only against a baseline in the same units. The world is about to
  change; the units have to exist first.

## Options
1. **Change the world first** (carry that differs with the spread), as ADR-0043's last line
   said, and report it in the existing numbers. There would be no baseline in a PM's units to
   compare the new world with.
2. **A scorecard first**, computed from the turn log the core already writes, with nothing
   else changed. One small step, and the baseline.
3. **Scorecard measures as acceptance conditions** with bars (say, an information ratio
   above some value). The numbers are not yet known, and a bar chosen after seeing them is
   tuning. The mock world also gives no first principle for such a bar.

## Decision
Option 2. `learn.scorecard` turns a run's turn log into six numbers, `run.scoreboard` puts
the seeds side by side, and an acceptance run writes `scorecard.json` next to its verdict.
The scorecard is **measured, not judged**: no condition is added and no bar is set.

| Measure | Definition | Why this one |
|---|---|---|
| Active return | Mean quarterly active return after costs, times 4 | What the PM is paid for |
| Tracking error | Sample standard deviation of the same, times sqrt(4) | The risk taken against the benchmark; a mandate's budget is stated in it |
| Information ratio | The first over the second; undefined for a book that never moved | Return per unit of that risk: comparable across books of any size |
| Maximum drawdown | Largest fall of the cumulative active return from its highest value so far, the path starting at zero | What the PM has to explain while it lasts; it depends on the order of the quarters, which the first three ignore |
| Turnover | Traded weight per year, one way | Trading is what costs, and what limits how much money the book can run |
| Cost share | Costs over the active return before costs; undefined unless that is positive | How much of the gain the trading ate |

Conventions, stated as such: a quarter's net return is the return of the book held over the
quarter that ended minus the cost of the trades made at its end, so that the quarters sum to
the book's reported total; returns are summed, not compounded, as everywhere in the flywheel
(ADR-0035), so a year is 4 quarters and its deviation sqrt(4) times a quarter's; turnover is
now logged each turn as the sum of the sizes of the trades (`Invest.traded`), not derived
from the cost, so that it stays right when costs come to differ by name, with whether the
turnover limit scaled the trades (`turnover_scaled`). The turns before the first position
(none in these runs) and the first turn, which pays to trade and has earned nothing yet, are
part of the series.

**The order of what follows**, each step its own minor version, record and report, on the
core with the rings off. It is an intention, and each record may change it:
the world prices risk (carry that differs with the spread, returns that move with spreads);
attribution splits the market's part from the selection's; positions are sized on expected
return after costs; costs differ with liquidity; one page a turn gives the PM the trades,
their reasons, the risk and each signal's health. The rings come back after that.

## Results
Nothing but the scorecard was added. The core's verdict and all 60 run summaries on seeds
0-19 (run `20261127_v1120_core`, about 2 minutes) equal those of v1.11.0
(`20261126_v1110_core_b`) apart from the new keys: `scorecard` and each turn's `turnover`
and `turnover_scaled`. Development seeds 100-119 were run first
(`20261127_v1120_core_dev100`). Both were run a second time after a review added
`turnover_scaled` (`..._core_b`, `..._core_dev100_b`), with equal results.

**Expected before the run** (written to the owner beforehand): an information ratio too
high to be believed, a drawdown near zero, a very small tracking error.

| Core, 44 turns (11 years) | Cause holds, seeds 0-19 | Cause stops, seeds 0-19 | Cause holds, seeds 100-119 |
|---|---|---|---|
| Seeds that hold a book | 16 | 16 | 17 |
| Active return a year, median of 20 | 0.111% | -0.014% | 0.128% |
| Tracking error a year, median of 20 | 0.078% | 0.028% | 0.076% |
| Information ratio, median (lowest to highest) of the seeds with a book | 1.42 (0.78 to 1.82) | -0.54 (-1.17 to -0.11) | 1.59 (0.26 to 2.43) |
| Maximum drawdown, median of 20 (highest) | 0.053% (0.143%) | 0.171% (0.334%) | 0.051% (0.150%) |
| Turnover a year, median of 20 | 19.7% | 7.9% | 19.8% |
| Cost share, median (lowest to highest) | 25% (17% to 46%) | above 100% in 7 seeds, undefined in the other 9 with a book | 22% (18% to 58%) |

The medians "of 20" include the seeds that approve nothing, whose book is flat at zero.
Over the 16 seeds with a book (seeds 0-19, cause holds) the medians are 0.117% of active
return, 0.093% of tracking error and 0.058% of drawdown.

**The expectation was right about the size and wrong about the ratio.** "A drawdown near
zero" was not a statement that could be scored: the drawdown is small, and of the same order
as a year's tracking error.
- The book is very small. A full underweight is 1/200 of the book and a downgrade loses 8%,
  so one avoided downgrade earns 0.5% x 8% = 4 basis points. Tracking error is 0.078% a year.
- The information ratio is high, 1.42, not absurd. In 14 of the 16 seeds it is above 1.
  From 44 quarters one seed's ratio has a standard error of about 0.34: for the quarterly
  ratio 0.71, sqrt((1 + 0.71^2 / 2) / 44) = 0.17, times 2 (the approximation for
  independent returns).
- **The ratio depends on the sqrt(4) convention, and the data do not support it.** The
  quarterly returns are not independent: their lag-1 autocorrelation is 0.20 on average
  over the 16 seeds and positive in 13. Computed from the 11 yearly sums, which assumes
  nothing about the quarters, the median ratio is 1.11 (0.68 to 2.94), not 1.42; on the
  development seeds 1.46 against 1.59. The scorecard keeps the quarterly figure, because
  11 yearly points are too few to estimate from, and it is to be read as an upper reading.
  Part of the autocorrelation may be the book's ramp at the turnover limit (a rising mean)
  rather than dependence between quarters; the two were not separated. Under it the
  standard error above is a lower bound.
- **The turnover limit scales the trades in most turns.** The limit is 5% a turn, 20% a
  year; the median seed trades 19.7%. In the 16 seeds with a book the limit scaled the
  turn's trades in 608 of 704 turns (86%; development seeds 675 of 748). So in most turns
  the book wanted to trade more than it was allowed. Whether a looser limit would raise the
  return or the ratio is not shown: no run was made with one, the limit is a convention
  (stated in `invest.py`), and the core has no risk limit to compare with. That trading and not risk
  holds this book back is a hypothesis for the step that sizes positions. No condition or
  summary figure reported this before; the turn log held it only as a cost per turn.
- **Where the cause stops the book loses a little, steadily.** The median drawdown is
  0.171% against 0.053%. It is mostly the loss restated: over the 16 seeds with a book the
  median return over the 11 years is -0.179% and the median drawdown 0.185% (medians of 20:
  -0.155% and 0.171%); the drawdown equals the total loss in 5 of the 16 and exceeds it in
  the other 11, by 9% at the median. The costs exceed the gain in every seed that has a gain.

## Consequences
- From here a change to the core is reported in these six numbers against this baseline, as
  well as in the conditions.
- The scorecard cannot yet be read as a judgement of the strategy. The cause is planted and
  strong, an underweight gives up no carry, and there is no risk budget to compare the
  tracking error with. The numbers are a baseline for the next world, not a claim.
- The first thing the PM's units showed is a limit that scales the trades in 86% of turns.
  It belongs to the step that sizes positions; it is recorded here and not acted on.
- The information ratio and the conditions can disagree: a core change may hold the nine
  conditions and halve the ratio. Both are reported; neither is tuned to.
- Limits. Six numbers from 44 quarters a seed; the ratio's error per seed is about 0.3 and
  its level moves from 1.42 to 1.11 with the way a year is formed. The drawdown is on
  summed, not compounded, returns, and is a figure over the whole 11 years while the return
  and the tracking error are per year: the three are not to be compared directly. Nothing here separates the market's
  return from the selection's: in this world there is no market return to separate.
- Revisit the "measured, not judged" rule when the world prices risk: a condition on the
  book after costs in a PM's units may then replace condition 5 (above zero in 13 seeds).
