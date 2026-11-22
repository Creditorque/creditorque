# Design 03 — `p1_systematic_credit`: multi-factor credit scoring and backtest

Status: prototype v0 (20261120T0930); draft v0.2 (20261119T2122) revised after self-critique rounds 1–3 ([reviews](reviews/README.md)); §12 holds what v0 changed and its pre-registered expectations · Depends on: `common`, `p2` · Used by: p5 (backtest harness)

## In plain words

**What it does:** each month, takes about 500 companies that borrow money and scores each on four
classic traits: **value** (paid well for the risk), **quality** (healthy finances), **momentum**
(improving recently) and **low risk** (stable). Companies are compared only with others in their
own sector. The four scores are averaged, companies are split into five groups from best to worst,
and the backtest checks whether the best group beat the worst after trading costs. p2 judges the result.

**Why:** this is the standard method of systematic credit investing. The goal is not a record
return; it is a pipeline where every number can be traced and reproduced, with an honest verdict
even if the factors turn out not to work here. The weights are deliberately plain equal averages:
tuning them would add trials and invite overfitting.

## 1. Purpose

Score about 500 credit issuers each month on transparent factor groups, form portfolios from the
scores, and backtest them net of costs, with every result judged by p2. The deliverable is not
a high Sharpe ratio; it is a factor pipeline whose every number can be traced and reproduced,
with an honest verdict.

## 2. Scope

| Minimum | Stretch |
|---|---|
| 500-name point-in-time universe (`common.universe`) | Constrained optimizer (duration match, issuer and sector caps) |
| Four factor groups: value, quality, momentum, low risk | Text factor from p4 / p3 (commitment follow-through, tone change) |
| Sector-neutral z-scores, equal-weight composite | Cost sensitivity grid beyond 0×/1×/2× |
| Quintile sort backtest, monthly rebalance, costs on | Attribution by factor group via cross-sectional regression |
| p2 report for the composite and each factor group | |

**Non-goals:** fitting factor weights (equal weights avoid an extra layer of trials),
intraday execution, a production risk model.

## 3. Monthly pipeline

```mermaid
flowchart TD
    U["Universe as of t<br/>(~500 issuers)"] --> F["Raw factors<br/>value · quality · momentum · low risk"]
    F --> W["Winsorize 1/99 %<br/>within sector"]
    W --> Z["Sector z-score<br/>sign so higher = better"]
    Z --> G["Group scores<br/>(mean of factors)"]
    G --> C["Composite<br/>(mean of groups)"]
    C --> Q["Quintile sort<br/>within duration terciles"]
    Q --> B["Backtest: fill next close,<br/>costs on"]
    B --> R["StrategyResult"] --> P2["p2 verdict"]
```

## 4. Data plan dependency (decision D1)

The target and the value factor depend on the bond data available. The code isolates this
behind one interface, `CreditPanel`, with two implementations:

| | Plan A/B: `BondPanel` | Plan C: `IssuerPanel` |
|---|---|---|
| Unit | Bond, aggregated to issuer for scoring | Issuer |
| Monthly return | Bond total return from price + accrued coupon; excess return over duration-matched Treasury | Issuer credit proxy: rating-bucket index excess return (FRED) + equity-implied idiosyncratic component (§6.4) |
| Value factor | Spread minus peer median (same rating bucket, sector, maturity bucket) | Market leverage and distance to default vs rating-bucket median |
| Honesty label | "Bond-level backtest on public holdings data" | "Pipeline demonstration; production would use TRACE or vendor spreads" |

Plan B (public trade data) produces the same `BondPanel` shape as plan A.

```python
class CreditPanel(Protocol):
    def entities_as_of(self, t: pd.Timestamp) -> pd.DataFrame       # entity_id, issuer_id, sector, rating_bucket
    def forward_return(self, t: pd.Timestamp) -> pd.Series          # next period's excess return, execution-lagged
    def characteristics_as_of(self, t: pd.Timestamp) -> pd.DataFrame  # spread, duration, etc., with available_at
```

## 5. Factor definitions

All inputs read through `common.pit.as_of` at `decision_at`; each factor row carries
`feature_available_at` = max `available_at` of its inputs.

| Group | Factor | Definition | Sign |
|---|---|---|---|
| Value | Relative spread (A/B) | OAS or yield spread minus median of peers in the same rating bucket × sector × maturity bucket | + |
| Value | Market leverage (C) | Total debt / (total debt + equity market cap), relative to rating-bucket median | − |
| Quality | Leverage | Total debt / trailing-12-month EBITDA (XBRL) | − |
| Quality | Interest coverage | TTM EBIT / TTM interest expense, capped at 20 | + |
| Quality | FCF to debt | TTM (operating cash flow − capex) / total debt | + |
| Momentum | Equity momentum | 12-month equity return skipping the latest month | + |
| Momentum | Spread momentum (A/B) | −(change in spread over 6 months) | + |
| Low risk | Duration (A/B) | Modified duration | − |
| Low risk | Equity volatility | 12-month daily return volatility | − |

TTM values sum the latest four quarterly XBRL values available at `decision_at`, using
first-reported values (Design 01 §4). Fiscal fourth quarters are not filed separately: Q4 is
derived as annual (10-K) minus the first three quarters, and is available only from the 10-K's
acceptance time. Missing inputs leave the factor missing for that issuer;
an issuer needs at least three of the four groups to receive a composite.

**Standardization.** Within each sector at each date: winsorize at the 1st / 99th percentile,
z-score, and flip signs so higher is better. Group score = mean of its factor z-scores.
Composite = mean of available group scores.

## 6. Portfolio and backtest

### 6.1 Minimum: quintile sort
- Each month end, sort eligible issuers into quintiles by composite score within duration
  terciles (a simple duration neutralization). Equal weight within quintile.
- Reported portfolios: Q5 (best), Q1 (worst), Q5 − Q1, and the equal-weight universe as benchmark.

### 6.2 Stretch: constrained optimizer
Maximize composite exposure subject to: portfolio duration within ±0.5 years of benchmark,
issuer weight ≤ 2 %, sector weight within ±5 % of benchmark, one-way turnover ≤ 20 % per month.
Solved with `scipy.optimize` (linear program).

### 6.3 Costs
One-way transaction cost by rating bucket: IG 20 bps, HY 50 bps of traded value (assumption,
stated in every report). Reported at 0×, 1×, 2× of these values; the 1× run is the one judged by p2.

### 6.4 Plan C return proxy
`r_issuer = r_bucket + β · (r_equity − β_mkt · r_market)` where `r_bucket` is the monthly excess
return of the issuer's rating-bucket index and the second term is the equity-implied idiosyncratic
move scaled by a sensitivity `β` set from the issuer's market leverage (Merton-style hedge ratio).
This is a modelling assumption, not observed bond returns, and every plan C report says so.

### 6.5 Timing
Decision at month-end 21:00 UTC; fill at the next trading close; the period return runs from
that close to the next month's fill. p2's execution check (Design 02 §5.4) verifies this alignment.

### 6.6 Exits during a holding period
An issuer that defaults, is acquired or stops trading mid-period keeps its weight until the exit,
and the portfolio books the exit return (the last available price, or the recovery assumption of
40 % of par for a default with no price). Dropping exiting issuers silently from the return
calculation is survivorship bias inside the backtest, even when the universe itself is correct.
A unit test covers this case.

## 7. Trials and validation

- Family `p1_composite`: the composite with 8 pre-declared variants (winsorization 1 % / 2.5 %,
  sector-neutral on/off, momentum skip on/off). All 8 are registered before running; p2 computes
  DSR and PBO over the family.
- Family `p1_groups`: each factor group alone (4 trials), BH-adjusted.
- Splits: walk-forward, 60-month initial window, 12-month test blocks. The composite has no
  fitted parameters, so the training window only matters for the stretch optimizer and for the
  winsorization thresholds.
- Outputs per trial: p2 report, plus a p1 report with yearly returns table, factor group
  correlations, turnover, cost sensitivity, and quintile monotonicity (Q1…Q5 mean returns).

## 8. Components and API

```
p1_systematic_credit/
  panel.py       CreditPanel protocol; BondPanel; IssuerPanel
  factors.py     one function per factor: (panel, t) -> pd.Series indexed by entity_id
  scoring.py     winsorize, sector_zscore, group_scores, composite
  portfolio.py   quintile_weights, optimizer (stretch)
  backtest.py    run_backtest(panel, weights_fn, cost_model) -> p2 StrategyResult
  attribution.py yearly table, group contribution, cost sensitivity
  run.py         `uv run python -m p1_systematic_credit.run --plan {a,c}`
```

`run_backtest` is the harness p5 reuses: it accepts any function `(panel, t) -> scores` and
returns a `StrategyResult`, so a p5 hypothesis is evaluated by the same code path as p1's own factors.

## 9. Tests

- Factor functions on a fixture panel with hand-computed values (leverage, coverage cap, TTM sum).
- `sector_zscore`: mean 0 and standard deviation 1 within each sector; invariant to sector order.
- `quintile_weights`: weights sum to 1 per quintile; each issuer in exactly one quintile.
- `run_backtest`: a constant-score strategy equals the benchmark minus costs; a strategy with
  perfect foresight on the fixture is caught by p2's look-ahead check (integration test).

## 10. Limitations

- Plan C returns are modelled, not observed; plan A covers only bonds held by the chosen ETFs,
  which skews toward large, liquid issues.
- XBRL tag usage varies across filers; the leverage and coverage inputs use a fallback list of
  concepts per field, and the coverage rate per field is reported.
- Costs are flat assumptions by rating bucket; no size or liquidity dependence.
- 500 names over roughly 2012–2025 gives limited breadth for small-cap high-yield behaviour.
- Evaluated bond prices (plan A) are smoothed; Sharpe ratios are reported with the
  autocorrelation adjustment (Design 02 §5.3).

## 11. Open decisions

- D1: decided, plan C plus real bond returns (ADR-0010, ADR-0011).
- Duration neutrality: v0 uses excess returns over duration-matched Treasuries instead of
  duration terciles (§12).

## 11a. Target: agent judgement, fixed rails (ADR-0027)

Beyond v0, agents take over the judgement and fixed code keeps the discipline.

| Level | Agents do | Fixed code does | Status |
|---|---|---|---|
| 1 | Propose, build, run and report strategies through the engine | Everything that touches money | next |
| 2 | Score issuers from filings, calls and news (covenants, management credibility, refinancing); scores enter as factors | Sizing, costs, limits | planned |
| 3 | Write a thesis per position, propose entries and exits; a broken premise proposes an exit | Risk and cost rails check every proposal | target |

Every agent trial goes to the ledger. Agent books are judged against the rules-based book over the
same dates, after costs: by paper trading forward and on dates after the model's training cutoff.
Masked backtests are a weak check only. Why: a model asked about 2019 already knows 2020, so an
in-sample backtest of its judgement measures memory, not skill.

## 12. Prototype v0: as built, deviations, pre-registered expectations

Built: `data.py` (decision grid, sectors, TTM fundamentals), `factors.py`, `panel.py` (two plans,
cached in `data/p1/`), `scoring.py`, `backtest.py`, `run.py`
(`uv run python -m p1_systematic_credit.run`). Decisions 2010-08 onward; bond plan to 2025-02
(its next month is the panel's last), plan C to the latest complete month.

| Draft said | v0 does | Why |
|---|---|---|
| One `CreditPanel`, same factors for A/B and C | Two panels with their own value, momentum and low-risk factors; quality (XBRL) is shared. Bonds: relative spread, spread change, duration. Plan C: market leverage, 12-month equity return, equity volatility | Each plan uses the market data it has. The bond plan needs no stock, so issuers without listed equity (22 % of its rows) stay in |
| Universe of ~500 | Universe minus financials (SIC 6000–6799): about 380 per month; scored 171–303 per month after data needs | Debt / EBITDA and interest coverage do not describe a bank's or a REIT's credit, so the quality group would rank business models, not credit |
| Quintiles within duration terciles | Plain quintiles; bond returns are excess over duration-matched Treasuries (`ret_vw_bgn − tret`) | Taking out the Treasury return removes the rate-duration exposure the terciles were for; plan C has no duration |
| Costs IG 20 / HY 50 bps | Flat 30 bps one way | p2 re-derives costs from one rate. 75 % of bond-plan issuers are IG: 0.75 × 20 + 0.25 × 50 = 27, rounded up |
| Rating-bucket return for plan C | One IG credit return (LQD − IEF) for every issuer | No free ratings history. A common term cancels in a dollar-neutral long–short, so only the issuer term matters |
| 40 % recovery for defaults with no price | Bonds: the panel's default-event returns. Plan C: last price before the next fill; no recovery rule | Exit reasons are not parsed (backlog). A held position with no next return is booked at 0; its share is reported |
| Price levels | As-traded close (`close_raw`) × cover-page shares for market cap | Split-adjusted levels mix units across splits (fixed in `common`) |

**Weights and timing.** Q5 long, Q1 short, each leg equal weight summing to ±1, reset monthly
(drift ignored). Decided at month end 21:00 UTC; plan C fills at the next close; bond returns
start with the first trade of the next month (`ret_vw_bgn`). Bond characteristics come from the
latest month known at the decision (the month before). Turnover includes entering both legs.

**Known before running.** The plan C hedge ratio (naive Merton) is near zero for most issuers:
median 0.000, 99th percentile 0.07, above 0.05 for 2 % of rows. Plan C issuer returns therefore
differ little from one another, which is the "wrong if" condition in ADR-0010.

**Pre-registered expectations** (committed before any backtest result was computed; thresholds
are p2's and unchanged):

1. **Bonds, composite (8 variants):** mean net Q5 − Q1 return positive, annual net Sharpe between
   0 and 0.8. Verdict most likely INCONCLUSIVE or REJECT: with 24 p1 trials plus earlier ledger
   trials, a DSR ≥ 0.95 needs a Sharpe well above that range.
2. **Bonds, groups:** value (relative spread) has the highest gross return, and the most risk;
   low risk (short duration) positive on excess returns; quality alone close to zero or
   negative in returns, since safer issuers pay lower spreads; momentum (spread tightening) weak.
3. **Plan C:** long–short returns small because of the hedge ratio, so net returns near zero or
   negative after costs; expected REJECT. Plan C may also fail p2's survivorship check because
   exited issuers often have no current ticker and so no prices. If plan C and bonds disagree in
   the sign of the baseline composite, plan C is reported as failed (ADR-0011), not tuned.
4. **Data:** held bond positions with no next-month return below 10 %.

An acceptable outcome is every trial REJECT or INCONCLUSIVE; it is reported as such.

**Results (run at 214cc92; [summary](../../reports/p1/summary.md)).** All 24 trials REJECT. Bond
composite gross Sharpe 0.14–0.48, net −0.41 to −1.23 (turnover 5–6.6× a year one way); plan C
long–short uncorrelated with the bond one (0.00) and with 11× less cross-sectional dispersion, so
plan C fails as a proxy (ADR-0010 "wrong if"). The bond REJECT rests on returns: the best gross
Sharpe (0.48 over 14.6 years, t ≈ 1.8) is not significant even before costs, and DSR ≈ 0. p2's
survivorship check also fails the bond plan, but that measures data coverage, not selection:
exited issuers are scored in 82 % of their months, survivors in 88.5 %, with no drop near the
exit; the check compares with an absolute 1 % (backlog). For plan C the check is right: 65 % of
exited issuers have no current ticker, against 14 % of survivors. Simplifications recorded in
ADR-0012. Scorecard against the expectations: journal 20261120T1000; review: 20261120T1030.

## Why these choices

Each choice below is argued from what is fundamentally true about the problem, not from habit.
Where a number is a convention, the row says so and says what it trades off. "Revisit if" names
the evidence that would change the choice; a change goes in the journal and, for real
alternatives, a decision record.

| Choice | Reasoning from first principles | Revisit if |
|---|---|---|
| About 500 issuers | Quintiles of 500 hold 100 names each. One default at a 60 % loss costs 0.6 % of a 100-name equal-weight portfolio but 1.2 % of a 50-name one, so smaller portfolios measure single defaults, not the factor. 500 is also what the free data supports with enough history. | Plan A/B coverage is much smaller or larger. |
| Quintiles, not deciles or terciles | More extreme groups show the factor more strongly but hold fewer names (more noise from single defaults); terciles dilute the factor. Quintiles are the usual balance and leave about 33 names per duration-tercile cell. | The universe shrinks below about 300 (use terciles). |
| Sort within duration terciles | Most of a bond's return variation comes from duration and the overall spread level. Without neutralizing, a "quality" portfolio can just be a short-duration portfolio. Terciles do this with no fitted parameters. | The stretch optimizer is built (it matches duration directly). |
| Sector-neutral z-scores | Normal leverage differs by sector (utilities run high, software low). Comparing across sectors would make each factor partly a sector bet; comparing within sector isolates the company. | Sector bets are wanted as a separate, labelled strategy. |
| Winsorize at 1 % / 99 % | A ratio with a near-zero denominator (EBITDA close to zero) produces values like 500×, and one such value dominates a z-score. Clipping the tails keeps one company from setting the scale. 2.5 % is a registered variant, so the choice is tested, not assumed. | The 1 % and 2.5 % variants disagree in sign. |
| Equal-weight composite | Estimating weights adds parameters and trials, and with a few hundred months the estimation error usually exceeds the gain: equal weights often beat optimized weights out of sample. It also removes a whole layer of selection. | A fitted-weight variant is registered as its own family and passes p2. |
| At least three of four groups for a composite | A composite from one or two groups is a different strategy with the same name; requiring three keeps the meaning stable across issuers. | Data coverage leaves too few issuers (report coverage first). |
| Interest coverage capped at 20 | Above 20×, interest is under 5 % of operating profit and more coverage barely changes default risk, while the ratio explodes as interest approaches zero. | Never; the cap only removes a scale artefact. |
| Equity momentum skips the latest month | The most recent month's return tends to reverse (short-term reversal, bid–ask bounce), which contaminates a 12-month trend measure. | Never; standard construction. |
| Costs 20 bps IG, 50 bps HY, run at 0×, 1×, 2× | High-yield bonds trade less and at wider bid–ask spreads than investment grade. The exact level is uncertain, so the result is shown at three cost levels and judged at 1×. | Plan B trade data allows measuring the spread directly. |
| 40 % recovery for a default with no price | Long-run average recovery on senior unsecured bonds is close to 40 %, and it is the market's standard assumption in CDS pricing. Using a price when one exists keeps the assumption rare. | Defaults with prices show a very different recovery in this sample. |
| 8 pre-declared composite variants | PBO needs at least 4 completed trials; 8 lets it work while keeping N small and declared before running, so the variants cannot be chosen after the results. | Never after results are seen. |

## 13. Glossary

| Term | Definition | Plain language |
|---|---|---|
| Hindsight contamination | A language model's judgement on a past date is informed by training text written after that date | The model has read the ending |
| Paper trading | Running a strategy forward on live data, recording trades and results, with no money at risk | A rehearsal with real prices and fake money |
| Systematic credit | Rule-based selection of credit instruments using quantitative factors | Picking bonds by a fixed recipe, not by gut |
| Factor | A characteristic expected to explain or predict returns across instruments | A trait like "low debt" that tends to pay off |
| Value factor | Spread relative to similar peers | Paid more than similar borrowers for the same risk |
| Quality factor | Balance-sheet strength: leverage, coverage, cash flow | How healthy the borrower is |
| Momentum factor | Recent price or spread trend | What has been improving lately tends to keep improving |
| Low-risk factor | Lower duration or volatility | Calmer bonds tend to give better risk-adjusted returns |
| Leverage | Total debt / EBITDA | Years of earnings needed to repay the debt |
| EBITDA / EBIT | Earnings before interest, taxes, depreciation and amortization / before interest and taxes | Operating profit, two common versions |
| Interest coverage | EBIT / interest expense | How many times over the company can pay its interest |
| FCF (free cash flow) | Operating cash flow minus capital expenditure | Cash left after running and maintaining the business |
| OAS | Option-adjusted spread: spread after removing the value of embedded options | Spread net of the call option's effect |
| Duration (modified) | Percentage price change for a 1 % change in yield | Sensitivity to interest-rate moves |
| Rating bucket | Grouping by credit rating (e.g. AAA–A, BBB, BB, B, CCC) | Grade band of the borrower |
| IG / HY | Investment grade (BBB− and above) / high yield (below BBB−) | Safer / riskier borrowers |
| Excess return | Bond return minus the return of duration-matched Treasuries | Return earned for credit risk only |
| Distance to default | Merton-model number of standard deviations between asset value and default point | How far the company is from going bust, measured with its stock |
| Winsorize | Cap values at chosen percentiles | Trim extreme outliers |
| z-score | (value − mean) / standard deviation | How unusual a value is in its group |
| Sector-neutral | Standardized within each sector | Compare banks with banks, not with utilities |
| Composite score | Combination of factor group scores | The overall rating we rank by |
| Quintile sort | Ranking into five equal groups by score | Top 20 %, next 20 %, … |
| Q5 − Q1 | Return of the best quintile minus the worst | The long–short spread of the recipe |
| Benchmark | The reference portfolio (equal-weight universe) | What we compare against |
| Rebalance | Periodic reset of portfolio weights | Monthly re-pick |
| Transaction cost (bps) | Trading cost in basis points (1 bp = 0.01 %) of traded value | The toll paid each time we trade |
| Attribution | Decomposition of returns into sources | Which ingredient earned the money |
| Optimizer (LP) | Linear program maximizing score exposure under constraints | Best portfolio within the rules |
| TRACE | FINRA's reporting system for US corporate bond trades | The official record of bond trades (licensed for history) |
| TTM | Trailing twelve months: sum of the last four quarterly values | The last year's total |
| Tercile | One of three equal-size groups | Short / medium / long |
| Merton model | Model treating equity as a call option on the firm's assets, giving default probability from equity value and volatility | Reading credit risk from the stock price |
| Short-term reversal | Tendency of the most recent month's return to partly reverse the next month | Last month's jump often gives some back |
| Bid–ask spread | Gap between the price dealers pay and the price they charge | The cost of a round trip, paid on every trade |
| Hedge ratio (debt to equity) | % change in debt value per 1 % change in equity value; in Merton, (E / D)(1 − Δ) / Δ with Δ = N(d1) | How much a company's bonds move when its stock moves |
| Naive Merton (Bharath–Shumway) | Merton distance to default with debt volatility set to 0.05 + 0.25 × equity volatility instead of solved for | A quick version of reading default risk from the stock |
| Duration-matched Treasury return | Return of a Treasury position with the same duration as the bond | What the bond would have earned from rate moves alone |
| Long–short (dollar neutral) | Long one portfolio and short another of equal size | Bet on the gap between best and worst, not on the market |
| Pre-registration | Writing down expected results and success criteria before running | Calling the shot before taking it |
| CDS (credit default swap) | Contract paying the loss on a borrower's default in exchange for a regular premium | Insurance against a company not paying its debt |

DSR, PBO and walk-forward are defined in the [Design 02 glossary](02_p2_validation_engine.md#12-glossary).
