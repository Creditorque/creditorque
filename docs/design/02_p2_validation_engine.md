# Design 02 — `p2_research_validation`: the validation engine

Status: v1.1 (20261122): signal verdicts use the sign-flip and issuer tests of ADR-0033 (§5.3); prototype v1 (20261120): strategies validated, signal verdicts uncalibrated (open items in [backlog](../backlog.md)); v0.8 ADR-0009 applied; v0.7 quant review 2 fixes; v0.6 ADR-0008 applied; v0.5 review fixes (quant review 1); v0.4 PBO rule per ADR-0007; v0.3 first implementation; v0.2 revised after self-critique rounds 1–3 ([reviews](reviews/README.md)) · Depends on: `common` · Used by: p1, p3, p4 (replay), p5

## In plain words

**What it does:** every strategy or prediction from the other modules is handed to p2, which returns
PASS, INCONCLUSIVE or REJECT with the reasons. It catches three kinds of self-deception:

1. **Peeking at the future:** data used before it was available, checked against the `available_at` stamps.
2. **Picking the best of many tries:** try 200 random strategies and one will look excellent by luck.
   The ledger records every attempt, including failed and abandoned ones, and the Deflated Sharpe
   Ratio asks whether the winner beats what the luckiest of 200 coin-flippers would show.
3. **Overfitting:** a strategy tuned to the past that does not hold up afterwards. Time-ordered
   splits and PBO ask how often the best strategy in one period is mediocre in the next.

It also tests itself: on pure noise it should rarely say PASS; on a real effect it should usually
catch it (demo case 6).

**Why:** anyone can produce a beautiful backtest. What is rare is a process that separates real from
lucky and says "this failed" when it did. Everything else reports to the referee, so it is built first.

**Analogy:** a drug trial's independent statistician, who knows how many trials were run, not only
the one someone wants to publish.

## 1. Purpose

Decide whether a backtest or a signal is evidence or noise, and say why. Every evaluation in
the repository ends in a p2 verdict (`PASS`, `INCONCLUSIVE`, `REJECT`) with the reasons attached.
p2 is deliberately the first module built: the other modules are written against its contracts.

Three ways a research result goes wrong, and the p2 component that catches each:

| Failure | Mechanism | p2 component |
|---|---|---|
| Information leak | Features or training labels use data from after the decision | Bias checks (§5.4) |
| Selection bias | The best of many trials is reported as if it were the only one | Ledger + Deflated Sharpe (§5.1, §5.3) |
| Overfitting | In-sample winner does not stay a winner out of sample | Time-ordered splits + PBO (§5.2, §5.3) |

## 2. Scope

| Minimum | Stretch |
|---|---|
| Experiment ledger with trial families | Effective trial count from return correlations |
| Walk-forward and purged k-fold with embargo | Combinatorial purged CV (CPCV) |
| Sharpe, PSR, DSR, PBO (CSCV), Benjamini–Hochberg | Minimum track record length |
| Bias checks: look-ahead, survivorship, label leakage, delay canary (v0.6) | Re-running the caller's strategy code (p2 only sees its outputs) |
| Verdict rules and report (Markdown + JSON) | LLM look-ahead test (original vs masked text) |
| Five demo cases (incl. 200-trial selection) + referee calibration study (case 6) | |

**Non-goals:** a backtesting engine (p1 owns portfolio simulation), model training (p3), plotting
beyond the report's static charts.

## 3. Inputs and outputs

Inputs: a `StrategyResult` or `SignalResult` (§4), a registered `Trial`, and the ledger.
Outputs: a `Verdict` object, `reports/validation/<trial_id>.md`, `reports/validation/<trial_id>.json`,
and a `complete` event appended to the ledger.

```mermaid
flowchart TD
    A["Caller (p1, p3, p5)"] -->|"1 register trial<br/>before running"| L[("Ledger")]
    A -->|"2 run backtest / model"| R["StrategyResult or SignalResult"]
    R --> B["Bias checks<br/>look-ahead · survivorship · leakage"]
    R --> S["Statistics<br/>Sharpe · PSR · DSR · PBO · BH"]
    L -->|"family: N trials,<br/>their returns"| S
    B --> V{"Verdict rules"}
    S --> V
    V --> P["PASS"]
    V --> I["INCONCLUSIVE"]
    V --> X["REJECT"]
    V --> W["Report .md + .json"]
    V -->|"3 complete event"| L
```

## 4. Contracts

```python
@dataclass(frozen=True)
class StrategyResult:
    returns: pd.Series            # net of costs, indexed by period end (UTC), one value per period
    gross_returns: pd.Series      # same index, before costs
    turnover: pd.Series           # one-way turnover per period, fraction of NAV
    weights: pd.DataFrame         # decision_at, entity_id, weight
    universe: pd.DataFrame        # decision_at, entity_id (who was eligible at each decision)
    features: pd.DataFrame        # feature panel with decision_at and feature_available_at
    periods_per_year: int         # 12 for monthly
    cost_model: dict              # e.g. {"one_way_bps": {"IG": 20, "HY": 50}}
    asset_returns: pd.DataFrame | None  # period_end, entity_id, ret; lets p2 re-derive gross
                                        # returns from the weights and check the execution lag

@dataclass(frozen=True)
class SignalResult:
    predictions: pd.DataFrame     # decision_at, entity_id, score, ref (reference model's probability), fold
    labels: pd.DataFrame          # decision_at, entity_id, label, label_start, label_end
    features: pd.DataFrame        # feature panel with feature_available_at
    task: Literal["binary", "continuous"]
    reference_model: str          # what "no skill" means, e.g. "naive history: size decile × past events"
    splits: list[tuple[ndarray, ndarray]]  # (train, test) row indices actually used
    label_horizon: pd.DateOffset
    embargo: pd.DateOffset | None
```

*v0.3:* `splits` was added because `fold` alone does not say which rows trained each fold; p2
re-checks the indices the caller actually used. `asset_returns` was added so the execution check
re-derives returns instead of trusting them.

`fold` in `SignalResult.predictions` is the out-of-sample fold that produced the prediction; p2
uses it to re-check the split for leakage (§5.4) rather than trusting the caller.

## 5. Method

### 5.1 Experiment ledger

Append-only JSONL at `data/ledger/ledger.jsonl`, written under a file lock. Each line is an event:

| Event | Fields |
|---|---|
| `register` | `trial_id`, `family_id`, `module`, `hypothesis` (one sentence), `params`, `data_range`, `git_commit`, `git_dirty`, `config_hash`, `seed`, `created_at` |
| `complete` | `trial_id`, `metrics` (Sharpe, T, skew, kurtosis, …), `returns_path`, `inputs_hash` (returns, or a signal's predictions, labels and splits) |
| `fail` / `abandon` | `trial_id`, `reason` |

- **Register before running.** A trial is registered before its results exist, so an abandoned
  or crashed run is still counted. `evaluate_*` refuses a trial that was not registered first.
- **A trial ends once.** `complete`, `fail` and `abandon` are terminal; a second one is refused
  (checked under the same lock as the write). A failed or abandoned trial cannot be evaluated
  later, and a completed one is evaluated only on returns whose hash matches the one stored
  at completion. Otherwise a caller could swap in a better series without adding a trial. *(v0.5;
  v0.7 extends it to signals: predictions, labels and splits are hashed.)* Trial ids starting with
  `family:` are reserved.
- **Closing a family.** `close_family` records that no more trials will join; registering into a
  closed family is refused. A report on an open family carries the reason "provisional: N may
  grow" and is re-evaluated after closing (ADR-0008 item 7). Every report records the N it used.
  *v0.8 (ADR-0009 item 3):* a verdict on an open family is at most INCONCLUSIVE; after closing,
  the same inputs are judged again and may PASS.
- **Family.** `family_id` groups the trials that compete for the same claim (a parameter sweep,
  one p5 run). N for the Deflated Sharpe is the number of registered trials in the family, of any
  status. Returns of completed trials are stored at `data/ledger/returns/<trial_id>-<hash>.parquet` and
  feed both the variance of Sharpe ratios (DSR) and the trial matrix (PBO).
- The ledger is not committed (it lives in `data/`); each report embeds the family summary it used
  (N, statuses, Sharpe of every trial), so the evidence ships with the report.

### 5.2 Time-ordered splits

All splitters take the label panel (`decision_at`, `label_start`, `label_end`) and yield
`(train_idx, test_idx)` pairs.

- **Walk-forward (default for strategies):** expanding training window, test block of `k`
  periods, step `k`. Training rows with `label_end >= test_start` are purged.
- **Purged k-fold with embargo (default for signals):** contiguous folds in time order.
  For a test fold spanning `[t_a, t_b]` (from its earliest `label_start` to its latest `label_end`,
  not just its decision dates: the last test rows' labels reach one horizon further), remove training rows whose `[label_start, label_end]`
  intersects `[t_a, t_b]`, then remove training rows with `label_start` in `(t_b, t_b + embargo]`.
  Default embargo = label horizon (e.g. 6 months for a 6-month event label). The horizon is a
  constructor argument, so it is stated in code.
Example: one test fold of a purged k-fold, monthly decisions, 6-month labels.

```mermaid
gantt
    title Purged k-fold, one test fold (6-month label horizon, 6-month embargo)
    dateFormat YYYY-MM
    axisFormat %Y
    section Training
    Train (kept)                 :done,   t1, 2012-01, 2016-07
    Purged (label overlaps test) :crit,   p1, 2016-07, 2017-01
    Embargo (dropped)            :crit,   e1, 2019-01, 2019-07
    Train (kept)                 :done,   t2, 2019-07, 2024-12
    section Test
    Test fold                    :active, f1, 2017-01, 2019-01
```

Training rows just before the test fold are purged because their 6-month labels reach into the
test period; rows just after it are embargoed because their features can be correlated with the
test fold's labels (serial correlation).

- **CPCV (stretch):** `n` groups, `k` test groups, `C(n, k)` splits, `k·C(n,k)/n` backtest paths.

### 5.3 Statistics

Sharpe ratios are computed per period and annualized only for display
(`SR_ann = SR · sqrt(periods_per_year)`). All tests use per-period values.

**Probabilistic Sharpe Ratio** (Bailey and López de Prado, 2012). With `T` observations,
sample skewness `g3` and sample kurtosis `g4` (not excess):

```
PSR(SR*) = Φ( (SR − SR*) · sqrt(T − 1) / sqrt(1 − g3·SR + (g4 − 1)/4 · SR²) )
```

**Deflated Sharpe Ratio** (Bailey and López de Prado, 2014). The benchmark `SR*` becomes the
expected maximum Sharpe of `N` independent trials with true Sharpe zero:

```
SR0 = sqrt(V) · ( (1 − γ) · Φ⁻¹(1 − 1/N) + γ · Φ⁻¹(1 − 1/(N·e)) ),   γ ≈ 0.5772
DSR = PSR(SR0)
```

`V` is the cross-sectional variance of per-period Sharpe ratios of the family's completed trials.
If fewer than 5 trials have returns, `V` falls back to the null sampling variance `1/(T_eff − 1)`,
and the report says so. *v0.8 (ADR-0009 item 1):* `V` never falls below that null variance
(`var_sr_source` = "null floor" when it binds). Noise trials spread at least by their sampling
error; a smaller spread means the completed trials are near-copies, which says nothing about the
registered trials that were never completed. Without the floor, completing only the best of 200
noise trials plus four near-copies raised DSR from about 0.5 to 0.97–1.00. The formula is undefined at `N = 1` (Φ⁻¹(0) = −∞); by convention
`SR0 = 0` there, so DSR reduces to PSR(0).

**Probability of Backtest Overfitting** via CSCV (Bailey, Borwein, López de Prado, Zhu, 2017).
Input: matrix `M` of per-period returns, `T` rows × `N` trials (the family).

1. Split the rows into `S` contiguous blocks of equal size (default `S = 16`). When `T` is not a
   multiple of `S`, the oldest `T mod S` rows are dropped and the report says how many.
2. For each of the `C(S, S/2)` ways to choose half the blocks as in-sample (IS), the rest are
   out-of-sample (OOS).
3. Pick the trial `n*` with the highest IS Sharpe. Compute its OOS Sharpe rank `r` among the `N`
   trials, `ω = r / (N + 1)`, `λ = ln(ω / (1 − ω))`.
4. `PBO = share of combinations with λ < 0, plus half the share with λ = 0` (the IS winner is
   below the OOS median; exactly at it counts as half). *v0.6 (ADR-0008 item 4):* the paper counts
   λ = 0 as overfit, which with an odd N puts pure-noise PBO at about 0.60 (N = 5); counting it as
   half restores 0.5. This departs from the paper and is stated in every report.

```mermaid
flowchart TD
    M["Trial matrix<br/>T periods × N trials"] --> B["Cut into S blocks"]
    B --> C["Each of C(S, S/2) splits:<br/>half the blocks IS, half OOS"]
    C --> W["Best trial in IS"]
    W --> R["Its rank in OOS<br/>ω = rank / (N+1)"]
    R --> G["λ = logit(ω)"]
    G --> P["PBO = share of splits<br/>with λ < 0 (λ = 0 counts half)"]
```

The report also gives the regression slope of OOS Sharpe on IS Sharpe (performance degradation)
and PBO at `S = 8` and `S = 24` as a sensitivity check (S = 24 has 2,704,156 splits, so a seeded
random sample of 20,000 is used). PBO needs `N ≥ 4` completed trials;
otherwise it is reported as "not assessed". It is also "not assessed (low variety)" when the median
pairwise correlation of the family's returns exceeds 0.95: when candidates barely differ, which one
wins is arbitrary and PBO sits near 0.5 regardless of skill (L04). Both thresholds are pre-registered.

**Two trial counts.** Families stop a sweep from inflating N for an unrelated claim, but they
also let selection across families go uncounted (a researcher can try four families and report
the best). Every report therefore shows DSR twice: with the family's N (used for the verdict) and
with the project-wide N (all trials in the ledger). *v0.8 (ADR-0009 item 2):* the project-wide
DSR is binding: below 0.95 it caps the verdict at INCONCLUSIVE with "passes at family level
only". Otherwise 200 one-trial families let the best of 200 noise trials PASS at N = 1.

**Autocorrelation.** Monthly returns built from evaluated (matrix-priced) bond prices are smoothed,
which makes volatility look lower and Sharpe higher. Two corrections, because the per-period
Sharpe itself is unchanged by autocorrelation; what is wrong is how much independent information
the sample holds and how it scales to a year:
- **Tests:** PSR and DSR use an effective sample size `T_eff = T / f` in place of `T`, where `f`
  is the largest of 1, the Bartlett long-run variance factor `1 + 2 Σ_{k≤L} (1 − k/(L+1)) ρ_k`
  with `L = min(periods per year, T/4)` (v0.7: was 12 at every frequency), and, when ρ₁ > 0.1, the AR(1) factor `(1 + ρ₁)/(1 − ρ₁)`. *v0.6
  (ADR-0008 item 5):* ρ₁ alone misses smoothing at longer lags; the truncated sum alone is capped
  at 1 + L and would let a near random walk keep T/13 observations, so both are applied.
- **Display:** the annualized Sharpe uses Lo's (2002) factor `η(q)` with `q = 12` and all 11 lags,
  instead of `√12`.

**Multiple testing.** When a module tests several distinct hypotheses (p5, p3 feature groups),
p-values `1 − PSR(0)` are adjusted with Benjamini–Hochberg at FDR `q = 0.10`.

**Signals (binary events).** Brier skill score against the caller's reference model (for p3, the
naive history model), `BSS = 1 − Brier_model / Brier_reference`, with a 95 % moving-block bootstrap interval
(block = label horizon). Also AUC, calibration curve (10 bins), and event rate by score decile.
*v0.6 (ADR-0008 items 2, 3):* the same interval is computed against p2's own reference, the event
rate of labels already resolved at each decision, and the lower end used for the verdict is the
smaller of the two. Each signal trial stores a one-sided bootstrap p-value (share of draws ≤ 0,
the larger of the two references); Benjamini–Hochberg at q = 0.10 runs over every registered
trial of the family, with p = 1 for trials not completed.
*v1.1 (ADR-0033):* the bootstrap no longer decides anything; its interval stays in the report as
a description. The verdict uses a p-value from two tests on the per-row loss difference
`d = (reference − label)² − (score − label)²`, whose mean is positive exactly when BSS > 0:

- **Time (sign-flip test).** The decision dates are cut into B consecutive blocks of one label
  horizon (a short last block joins the one before). With no skill each block mean of `d` is as
  likely to be +x as −x, so the p-value is the share of the 2^B sign assignments whose sum is at
  least the observed sum. It is exact under that symmetry and cannot be below 1 / 2^B: three
  blocks give at best 0.125, so they cannot pass. Up to 22 blocks every assignment is counted;
  beyond that 200,000 are drawn.
- **Issuers (cluster-robust t-test).** The mean of `d` over rows, with a variance clustered by
  `entity_id` (factor G / (G − 1)) and Student's t on G − 1 degrees of freedom. Rows of one
  issuer count as one piece of evidence.

Both tests run against both references and the trial's p-value is the largest of the four.
Benjamini–Hochberg runs on that p-value. Each stored p-value carries the name of the test that
produced it (`signal_test`). When a completed trial stored under an earlier test is judged
again on the same inputs, the ledger gets a `rejudge` event with the new p-value; the old one
stays in the log and in the report (`p_value_before_rejudge`). Until then it enters
Benjamini–Hochberg as p = 1, so a family is never ranked on a mix of two tests.

### 5.4 Bias checks

Each check returns `PASS`, `WARN` or `FAIL` with a one-line reason and the offending rows.

| Check | Rule | Status on violation |
|---|---|---|
| Look-ahead (features) | `feature_available_at <= decision_at` for every feature row (`common.pit.assert_no_look_ahead`); a missing timestamp counts as a violation *(v0.5)* | FAIL |
| Look-ahead (execution) | Each period's return comes from weights decided before the period starts (`decision_at < period_start`, with execution at `next_trading_close`) | FAIL |
| Survivorship | Compare the entities the strategy actually scored (its feature panel; without one the check is "not checked", v0.7) at each decision with `common.universe.universe_as_of`. Entities eligible then and later exited but missing: share > 1 % | FAIL |
| Survivorship (no reference) | Sample longer than 3 years and zero entities ever exit | WARN |
| Label leakage (splits) | Recompute, from the splits actually used and the label panel, whether any training row's label interval overlaps its test fold or the embargo. The audit embargo is the largest of the caller's embargo, the caller's horizon and the longest label in the data *(v0.5; v0.7: cannot be shrunk)* | FAIL |
| Out-of-fold predictions | Each prediction row lies in the test set of the split its `fold` names, no row is tested twice, and every tested row has exactly one prediction *(v0.5; coverage v0.7)* | FAIL |
| Return gaps | A missing value inside the return series span *(v0.7)*: dropping losing periods looks like a data gap | FAIL |
| Costs | Net above gross in any period → FAIL; reported turnover below the turnover implied by the weights → WARN (caps, v1, review 3); gross − net differs from `2 × turnover × one_way_bps` → WARN (caps); no `one_way_bps` → not checked (caps) *(v0.7)*. The verdict is computed on net returns, which nothing else ties to the weights. | FAIL / WARN |
| Label leakage (timing) | `label_start < decision_at` for any row (a label may start at the decision, never before it) | FAIL |
| Implausible skill | Out-of-fold cross-sectional IC of a single feature with forward return > 0.3 in absolute value | WARN |
| Delay canary | p2 re-derives gross returns with every trade filled one period later; the delayed Sharpe keeps less than 40 % of the on-time Sharpe *(v0.6, ADR-0008 item 8: needs no caller timestamps)* | WARN (caps) |

*v0.6 (ADR-0008 item 1):* a WARN from look-ahead (features or execution), survivorship or the
delay canary, and for signals from label leakage (splits) or out-of-fold predictions, limits the
verdict to INCONCLUSIVE: what p2 could not verify cannot support a PASS. *v0.7:* implausible
skill and costs also cap. A waiver (non-empty written reason) lifts a cap only when the check
lacked an input; a WARN that measured something (a canary decay, an IC above 0.3, a cost
mismatch) is evidence and cannot be waived. Waivers appear in the verdict reasons and the
report. A backtest whose gross equals its net is capped and labelled zero-cost, whatever its
cost model says. *v0.8:* an open family and a project-wide DSR below 0.95 also cap (§5.1, §5.3).

### 5.5 Verdict

| Verdict | Rule |
|---|---|
| `PASS` | No bias FAIL, DSR ≥ 0.95, and PBO < 0.5 (or not assessed, stated in the report) |
| `INCONCLUSIVE` | No bias FAIL, and DSR in [0.80, 0.95), or PBO in [0.5, 0.6), or PBO ≥ 0.6 while the in-sample winner is profitable out of sample in more than half the splits |
| `REJECT` | Any bias FAIL, or DSR < 0.80, or PBO ≥ 0.6 with the in-sample winner profitable out of sample in at most half the splits (or unknown), or any statistic undefined |

*v0.4 (ADR-0007):* a high PBO alone no longer rejects. PBO asks whether picking the in-sample best
helps; when every variant is good, the answer is "no" without anything being wrong. What separates
"selection added nothing" from "selection picks losers" is whether the picked strategy holds up
out of sample, so that is the second condition.

```mermaid
flowchart TD
    Start["Bias checks + statistics"] --> F{"Any bias check FAIL?"}
    F -->|yes| RJ["REJECT"]
    F -->|no| Q{"DSR < 0.80?"}
    Q -->|yes| RJ
    Q -->|no| H{"PBO ≥ 0.6?"}
    H -->|yes| W{"In-sample winner profitable<br/>out of sample in more<br/>than half the splits?"}
    W -->|no or unknown| RJ
    W -->|yes| IN
    H -->|no| D{"DSR ≥ 0.95 and<br/>PBO < 0.5 or not assessed?"}
    D -->|yes| PS["PASS"]
    D -->|no| IN["INCONCLUSIVE"]
```

For signals, DSR is replaced by the lower end of the BSS bootstrap interval > 0 (against both
references), and PASS also needs Benjamini–Hochberg across the family to reject "no skill".
*v1.1 (ADR-0033):* the first condition is now "p-value ≤ 0.025" (§5.3); a larger p-value is
REJECT, as an interval that included zero was. The second condition is unchanged.

**Caps (v0.6, ADR-0008).** After the rules above, any of these limits the verdict to INCONCLUSIVE
(never changes a REJECT): a capping check that returned WARN and was not waived (§5.4), a
zero-cost backtest, PBO not assessed because trials ended early while 4 or more were registered,
and for signals, BH not rejecting. *v0.8 (ADR-0009):* an open family, and for strategies a
project-wide DSR below 0.95.

These thresholds are conventions, not laws; they are fixed before any demo case is run and
recorded in the report so a reader can apply different ones. **Pre-registration:** thresholds,
demo expectations (§8) and each module's success criteria (Design 00 §1.1) live in committed
config and documents before the first real run; every report cites the commit it ran on, so the
git history shows the rules were not moved after the results were seen.

## 6. Report

`reports/validation/<trial_id>.json` (schema version 1):

```
trial_id, family_id, module, hypothesis, created_at, git_commit, schema_version
verdict, reasons[]
metrics: sharpe_ann, sharpe_per_period, T, skew, kurtosis, psr0, dsr, n_trials, var_sr, var_sr_source,
         pbo, pbo_S, pbo_sensitivity{8, 24}, degradation_slope, turnover_ann, cost_model,
         gross_sharpe_ann
bias_checks[]: name, status, reason, n_offending
splits: scheme, n_splits, label_horizon, embargo
family: [{trial_id, status, sharpe_ann}]
series: equity_curve, drawdown, pbo_logits, is_vs_oos  (arrays for site charts)
```

The Markdown version renders the same content for reading on GitHub, with charts saved as PNG
next to it.

## 7. Components and API

```
p2_research_validation/
  ledger.py      Ledger.register / complete / rejudge / fail / abandon / family(family_id)
  splits.py      WalkForward, PurgedKFold, CPCV (stretch), check_splits(predictions, labels, embargo)
  stats.py       sharpe, psr, expected_max_sharpe (returns 0 for N = 1), dsr, pbo_cscv, benjamini_hochberg, brier_skill, block_signflip_pvalue, cluster_t_pvalue
  bias.py        check_look_ahead, check_execution, check_survivorship, check_label_leakage, check_ic
  verdict.py     decide(metrics, bias_results) -> Verdict
  report.py      write_report(verdict, result, family) -> paths
  evaluate.py    evaluate_strategy(result, trial, ledger), evaluate_signal(result, trial, ledger)
  synthetic.py   synthetic credit-like panel generator for demos and tests
  demo.py        the four cases and the 200-trial simulation
  run.py         `uv run python -m p2_research_validation.run` → runs demo.py, writes reports
```

## 8. Demo cases

All on one synthetic panel from `synthetic.py`: 400 issuers, 240 months, a one-factor return
model plus a weak true signal (strength calibrated so the clean case nets an annualized Sharpe of
about 0.8 after costs), idiosyncratic noise, and a default
process: issuers with deteriorating fundamentals exit with a −60 % final return. Seeds fixed.

| Case | What it does wrong | Expected check | Expected verdict |
|---|---|---|---|
| 1 Look-ahead | Feature uses next month's fundamentals, timestamp kept honest | Look-ahead (features) FAIL | REJECT |
| 2 Survivorship | Universe = issuers still alive at the end of the sample | Survivorship FAIL | REJECT |
| 3 Leakage | Model trained with shuffled k-fold on 12-month overlapping labels | Label leakage (splits) FAIL | REJECT |
| 4 Clean | True signal, walk-forward, costs on; 8-variant family whose variants capture the true signal to different degrees (different lookbacks, only some matching its horizon), so selection has something real to find | All checks PASS; PBO well below 0.5 | PASS |
| 5 Selection | 200 pure-noise strategies, 60 months; best annualized Sharpe ≈ 1.2 | DSR ≈ 0.5; PBO in [0.4, 0.6] (see note) | REJECT (on DSR) |
| 6 Calibration of the referee | 500 noise strategies and 500 strategies at each of three true Sharpe levels (0.3, 0.6, 1.0), each judged alone; repeated with a second generator (Student-t returns, volatility clustering, one regime shift) so the thresholds are not tuned to the engine's own Gaussian world | Share judged PASS | Noise: ≤ 7 % PASS (nominal 5 %; 7 % is the upper end of the 95 % sampling range for 500 draws); true Sharpe 1.0 over 20 years: ≥ 80 % PASS (power) |

**Measured, first run (20261120).** Cases 1, 2, 3 and 5 match on all 5 seeds. Case 4 is REJECTED on
2 of 5 seeds by the PBO ≥ 0.6 rule although its selected variant is profitable out of sample in
every split; the analysis and a rule change are in ADR-0007. **After ADR-0007 (accepted
20261120):** those two seeds get INCONCLUSIVE, the other three PASS; case 4 is no longer rejected on
any seed, but 2 of 25 verdicts still differ from the pre-registered expectations, which stay as written.
Case 5's PBO expectation was wrong as written: on a single noise family PBO has mean 0.5 but
standard deviation 0.13 to 0.20, so "[0.4, 0.6]" holds for the mean over seeds, not for one run.
Case 6: the false positive rate is 4.6 % to 6.2 % in five of six cells and 7.2 % (36 of 500) in
the fat-tailed 5-year cell, one strategy over the 7 % bound; power at true Sharpe 1.0 over 20
years is 98.8 % to 100 %. The expectations above are left as pre-registered; results are in
`reports/p2_demo/summary.md`.

**After ADR-0008 (20261120).** Cases 1–5 are unchanged on all 5 seeds (case 4: 3 PASS, 2
INCONCLUSIVE). Case 1 is now caught twice: by its timestamps and by the delay canary, which keeps
14 % of the Sharpe after one more period of delay (case 4's selected variant keeps 97 %). Case 6:
with the multi-lag T_eff the Gaussian and fat-tailed false positive rates are 3.4 % to 6.6 % (all
inside 7 %), power at Sharpe 1.0 over 20 years is 95.4 % to 99.8 %, and fat-tailed 5-year power
fell from 57.6 % to 43.6 %. The new lag-3 smoothed generator is **outside the bound** at 5 and 10
years (8.4 %) and 7.0 % at 20 years: the Bartlett taper estimates its variance factor at about 1.75
against a true 1.98. Not tuned here, because the generator that shows the gap cannot also confirm
the fix; a pre-registered fix with a different smoothing pattern is an open item.

**v0.8: the pre-registered smoothing test (ADR-0009 item 4) failed, so the gap is an accepted
limit.** The candidate was a flat lag window (uniform weights up to one year) in place of the
Bartlett taper; criteria were committed before the run (ee3c91f). False positive rate at true
Sharpe 0, 500 series per cell:

| Generator | Bartlett 5 / 10 / 20 y | Flat 5 / 10 / 20 y |
|---|---|---|
| Gaussian | 6.0 / 5.4 / 4.6 % | 6.0 / 5.4 / 5.0 % |
| Fat-tailed | 6.6 / 5.8 / 3.4 % | 6.8 / 5.6 / 2.8 % |
| Smoothed, lag 3 | 8.4 / 8.4 / 7.0 % | 8.8 / 8.8 / 6.6 % |
| Smoothed, lag 6, θ = 0.6 (held out) | 8.2 / 7.8 / 8.6 % | 8.0 / 6.8 / 7.6 % |
| Daily, lag 21, 5 y | 8.0 % | 8.8 % |

The flat window failed the false positive bound in 5 of 13 cells. Its power criterion held, at a
cost (fat-tailed 20 y: 95.4 % → 89.8 %). The results were mixed: better than Bartlett on the
held-out pattern, worse on lag 3 and daily, and above 7 % in both. So it does not close the gap. Likely reason (argued, not separately tested): with 60 to 240
observations the estimated variance factor scatters widely around its true value (about 1.7 to
2.0), false passes come from samples where it is underestimated, and any estimator of the same
lags has that scatter, whatever its weights. The limit: p2 v1 has a false positive rate of
about 8 % to 9 %, not 5 %, on returns smoothed at lags beyond 1. The defence is the ρ₁ / AR(1)
factor for the common case (smoothing concentrated at lag 1), plus this disclosure.

**Case 6b, whole families (ADR-0008 item 9), 200 families per cell, 20 years.** Criteria fixed
before the first run: noise families PASS ≤ 7 %, all-good families REJECT ≤ 20 %, one good among
noise PASS ≥ 50 %. Measured: noise 0 % PASS (N = 5 and 8); all good 0 % and 0.5 % REJECT, with
ADR-0007 turning 35 % to 44 % of families from REJECT into INCONCLUSIVE; one good among noise 63 %
PASS. All met, so ADR-0007 stands. Its REJECT branch is not dead: on noise families PBO ≥ 0.6 in
about a third of them, and the winner held up in only about 7 % to 10 % of those (2.5 % to
3.5 % of all noise families). Market-beta noise (zero alpha,
market Sharpe 0.4) passes 13 % to 15 %: a Sharpe-versus-zero test counts a market premium as skill.
*v0.8 (V floor):* noise 0 % PASS; all good 0.5 % and 2.5 % REJECT; one good among noise 63 %;
market-beta noise 9 % to 9.5 % (its correlated variants had understated V). All criteria still
met. Cases 1–5 unchanged across 5 seeds: case 4's DSR stays at 0.99 to 1.00 under the floor.

Cases 1–3 also print the headline Sharpe they would have reported, next to the verdict. The
acceptance test for p2 is that cases 1–5 match this table across 5 seeds, and case 6 meets its
rates. Case 6 validates the validator. Cases 1–5 are weak at this: a referee that rejects
everything fails only case 4, and cases 1–3 are caught by bias checks, not by the statistics. Only a
measured false positive rate and power show that the statistical thresholds are neither too loose
nor too strict. The power curve (PASS rate against true Sharpe and sample length) is published in
the p2 report, so a reader can see how large an effect the engine can detect.

## 9. Tests

| Function | Known value | Defining property |
|---|---|---|
| `psr` | Skew 0, kurtosis 3: equals `Φ(SR·sqrt(T−1) / sqrt(1 + SR²/2))` (v0.2 wrongly dropped the `SR²/2` term) | Increases with T for SR > SR* |
| `expected_max_sharpe` | Matches Monte Carlo mean of max of N normal Sharpes within 3 % (N = 10, 100, 1000) | Increases with N |
| `dsr` | N = 1 equals PSR(0) | Decreases as N grows, all else fixed |
| `pbo_cscv` | One trial with strong drift among noise → PBO < 0.05 | Pure noise: mean PBO over 20 seeds in [0.4, 0.6] |
| `benjamini_hochberg` | Textbook example from the original paper | Never rejects more than unadjusted |
| `block_signflip_pvalue` (v1.1) | Block means 1, 2, 6 → 1/8; 1, 2, −6 → 5/8; ties counted | Never below 1 / 2^B; with no skill, p ≤ a at most a of the time under unequal spread and heavy tails; the drawn version agrees with the exact count |
| `block_t_pvalue` (v1.1, bench only: failed its calibration, F78) | Block means 1, 2, 6 against Student's t with 2 degrees of freedom | Normal block means, 3 blocks: p ≤ 0.05 about 5 % of the time and p ≤ 0.0045 under 0.9 % |
| `cluster_t_pvalue` (v1.1) | Hand-built 3 issuers; one row per issuer equals the one-sample t-test | Holds 2.5 % when issuers persist, where treating rows as independent rejects over 20 % |
| `PurgedKFold` | Hand-built 12-row example | No training label interval intersects test fold + embargo (random horizons) |
| `check_label_leakage` | Shuffled k-fold on overlapping labels → FAIL | Purged k-fold output always PASS |
| `sharpe_test` V floor (v0.8) | Best of 200 noise + 4 near-copies: V = 1/(T_eff − 1), DSR equals the no-family DSR | V from completed trials never lowers the bar; a wider family spread is kept |
| Caps (v0.8) | Open family → INCONCLUSIVE, same inputs PASS after closing; family DSR 1.00 with 300 noise trials elsewhere → project DSR 0.49, INCONCLUSIVE | A cap never raises a verdict |

## 10. Limitations

- Returns smoothed at lags beyond 1 pass at about 8 % to 9 % at true Sharpe 0, against a nominal
  5 % (ADR-0009 item 4; §8).
- The delay canary only sees a leak concentrated in the first period; a leak spread over a
  later window, stamped at decision time, passes (quant review 3).
- Signal verdicts are uncalibrated: the bootstrap resamples dates only, and on persistent scores
  zero-skill signals clear the interval 5–6.5 % against a nominal 2.5 % (quant review 3).
  *v1.1:* replaced by the two tests of ADR-0033 (§5.3); their null rates on the flywheel bench
  are in `reports/p2_calibration/`.
- The signal test has no power with few time blocks: nothing passes below 6 blocks
  (1 / 2^6 ≤ 0.025), and a spec that is alone in clearing Benjamini–Hochberg in a family of 22
  needs 8 (1 / 2^8 ≤ 0.10 / 22); k specs that clear it together need p ≤ 0.10 · k / 22, so
  four correlated specs can pass at 6 blocks. This is the price of a p-value that holds;
  a t-test on block means kept some power at 3 blocks and failed its calibration (F78).
- The sign-flip test assumes block means are symmetric about zero when there is no skill and
  independent across blocks; neighbouring blocks share labels that overlap the boundary.
- For signals, Benjamini–Hochberg runs within the family only; the project-wide count binds for
  strategies (ADR-0009 item 2) but not yet for signals. Raised for the next review.

- DSR assumes trials are comparable draws; correlated trials overstate N (conservative). The
  stretch item estimates an effective N from return correlations.
- PBO measures the selection process within a family, not whether the family itself is
  well chosen.
- The survivorship check is only as good as the reference universe from `common`.
- Bias checks detect leakage visible in timestamps and splits. A feature computed from
  restated data with a correct-looking timestamp passes; `common`'s first-reported rule is the
  defence there.

## 11. Open decisions

- Default walk-forward test block: 12 months (proposal).
- Whether the ledger summary per release is also committed as `reports/ledger_summary.json`
  (proposal: yes, without returns).

## Why these choices

Each choice below is argued from what is fundamentally true about the problem, not from habit.
Where a number is a convention, the row says so and says what it trades off. "Revisit if" names
the evidence that would change the choice; a change goes in the journal and, for real
alternatives, a decision record.

| Choice | Reasoning from first principles | Revisit if |
|---|---|---|
| V never below the null sampling variance (v0.8) | V sets how good the best of N noise trials would look. The researcher chooses which trials to complete, so V from completed trials alone can be made small. The sampling variance 1/(T_eff − 1) is the least spread N noise trials can have, so it is a floor that no choice of what to complete can lower. Cost: a family of genuinely similar variants is deflated as if they were independent, which is conservative. | Case 6b power on all-good families falls far enough to REJECT them. |
| Project-wide DSR binding (v0.8) | How trials are grouped into families is the researcher's choice, so family N alone can be made 1. The count of everything tried in the project cannot be split. Cost: a project with many experiments finds every later PASS harder to get; that is the real price of searching more. | A principled effective-N across correlated families is implemented (it would lower N, not remove it). |
| Open family caps at INCONCLUSIVE (v0.8) | While a family is open, N can still grow, so a PASS would rest on a count that may be wrong. Closing is one call, so the rule costs discipline, not power. | Never. |
| Bartlett kept after the flat window failed (v0.8) | The criteria were fixed before the run and the flat window failed them. Trying further windows against the same generators would tune the referee to its own test. | A new estimator is proposed with a new pre-registered test on new patterns. |
| Register a trial before it runs | The count of tries is the input that turns a Sharpe ratio into evidence. Trials recorded after the fact are biased toward the ones that worked; registering first makes the count complete by construction. | Never. |
| DSR ≥ 0.95 to PASS | With one trial, DSR is PSR(0), and PSR(0) ≥ 0.95 is a one-sided test at 5 %: the familiar error rate, and the one case 6 measures. A false PASS is costlier than a false REJECT, because a rejected idea can be retested with more data while a passed one gets built on. | Case 6 shows the false positive rate above 7 % or power below 80 %. |
| DSR < 0.80 to REJECT, INCONCLUSIVE between | Below 0.80 the odds that the result beats luck are under 4 to 1; between 0.80 and 0.95 the evidence is real but not enough. A third verdict avoids forcing a weak result into PASS or REJECT. | Convention; revisit only with case 6 evidence, never after seeing a real result. |
| PBO < 0.5 to PASS, ≥ 0.6 to REJECT | 0.5 is what pure noise produces: if the in-sample winner is random, it lands below the out-of-sample median half the time. PASS needs better than a coin flip; the 0.1 margin to REJECT was meant to cover the spread of PBO on noise. **Corrected by measurement (v0.3):** that spread is a standard deviation of 0.13 to 0.20 for one family, so 0.1 does not cover it, and a family of equally good variants also sits near 0.5. See ADR-0007. | Triggered: case 5's spread is wider than 0.4 to 0.6, and case 4 is rejected on 2 of 5 seeds. |
| PBO ≥ 0.6 rejects only if the winner is profitable out of sample in ≤ half the splits (ADR-0007) | PBO measures whether selection helps, not whether the selected strategy works. A selected strategy that is profitable out of sample in most splits is not overfit even when the choice among variants was arbitrary. "Half" is the coin-flip line: a noise winner is profitable in about 50 % of splits. Missing evidence defaults to REJECT. | A noise family whose winner is profitable in > 50 % of splits often enough to give false INCONCLUSIVEs that later become PASS, or a family-level calibration study (case 6 extended) showing a false PASS rate above nominal. |
| `S = 16` blocks for PBO | A trade-off: more blocks give more split combinations, fewer give longer blocks that keep serial structure. C(16, 8) = 12,870 combinations is enough for a stable share; with 240 months each block is 15 months. S = 8 (70 combinations) and S = 24 are reported to show whether the answer depends on S. | PBO changes by more than 0.1 between S = 8 and S = 24. |
| PBO "not assessed" when median correlation > 0.95 | When candidates are near copies, which one wins is arbitrary, so PBO ≈ 0.5 regardless of skill. Reporting 0.5 would look like evidence of overfitting when it is evidence of nothing. | Case 4 shows PBO informative even for highly correlated families. |
| Two trial counts (family and project-wide) | A family stops one parameter sweep from penalizing an unrelated claim; but a researcher who tries four families and reports the best has made four tries. Showing both makes the second kind of selection visible. | Never; it is disclosure, not a rule change. |
| T_eff from all lags up to 12 plus the AR(1) factor (v0.6) | Lag 1 misses smoothing that sits at longer lags (an MA at lag 3 has ρ₁ = 0 and gave an 11.6 % false PASS rate). The Bartlett taper keeps the estimate positive and stable; the AR(1) factor covers near-random-walk returns that a 12-lag sum cannot. Taking the largest factor errs toward fewer observations. Cost: fat-tailed 5-year power fell from 58 % to 44 %. | The lag-3 smoothed generator stays above 7 % (it does: 8.4 %); a fix must be checked on a different smoothing pattern. |
| Unverified checks cap at INCONCLUSIVE (v0.6) | A referee is worth the cheapest way to get a PASS out of it. A check that could not run is no evidence of absence. Waivers keep it usable when an input truly does not exist, and are visible. | Waivers become routine, which would mean the inputs contract is wrong. |
| Delay canary keeps < 40 % → WARN (v0.6) | A real edge on slow information (credit quality, AR ≈ 0.95) survives one period of delay almost intact (97 % in case 4); a leak of next-period information mostly does not (14 % in case 1). 40 % sits between with room on both sides; it is a convention. | A genuine fast signal (e.g. one-month reversal) falls below 40 %; then waive with a reason or move the threshold by ADR. |
| Signals: BH across the family, p = 1 for unfinished trials (v0.6) | Testing many signals guarantees some pass by chance; BH controls the share of false discoveries, which is what a research lab cares about, and has more power than Bonferroni. Counting unfinished trials as p = 1 makes an open family conservative, never optimistic. | A family is always closed before verdicts are read; then p for unfinished trials no longer matters. |
| Effective sample size when ρ₁ > 0.1 (v0.1, superseded in v0.6) | Autocorrelated returns hold less independent information than T suggests: T_eff = T(1 − ρ₁)/(1 + ρ₁), so ρ₁ = 0.1 already removes 18 %. The standard error of ρ̂₁ is about 1/√T (0.13 at 60 months), so small estimates are mostly noise; the threshold corrects slightly more often than necessary, which errs toward a lower Sharpe, the safe side. | Smoothing is measured directly (bond-level data under plan A/B). |
| Fallback variance `1/(T − 1)` with fewer than 5 trials | A variance estimated from n values has a relative standard error of √(2/(n − 1)): 82 % with 4 trials. Below 5 trials the cross-sectional estimate is too noisy, so the null sampling variance is used. | Never in principle; the cut-off of 5 is a convention. |
| Signals: sign-flip test over time blocks, t-test clustered by issuer, the larger p-value decides (v1.1, ADR-0033) | With B independent blocks the evidence has about B − 1 degrees of freedom and no resampling scheme creates more; the block bootstrap reported p = 0.001 from 3 blocks and passed a world with no cause in 34 % of families (F77). The sign-flip test assumes only symmetry and is bounded below by 1 / 2^B, so it is honest about few blocks by construction. Dates and issuers are two separate ways rows fail to be independent, so each gets its own test and the weaker one decides. The 0.025 level is the old "95 % interval excludes zero" condition. | A real signal with 8 or more blocks is rejected only because blocks are weighted equally; or block means are far from symmetric at real event rates. |
| Benjamini–Hochberg at q = 0.10 | With 30 hypotheses, controlling the chance of any false discovery (Bonferroni, 0.05 / 30 ≈ 0.0017 each) leaves almost no power. Exploratory research can tolerate 10 % of its discoveries being false because each one is re-checked (holdout, p2 verdict). | Results are used directly for decisions without a further check (then use a stricter q). |
| Embargo = label horizon | The dependence between neighbouring rows comes from overlapping labels and persistent features; the label horizon bounds the first and is a conservative guess for the second. Too long only costs training rows. | Measured feature autocorrelation decays much faster than the horizon. |
| Survivorship checked on the scored entities, not the declared universe | The declared universe is a claim the caller makes; the feature panel is what was ranked. Quant review 1 showed a survivors-only strategy passing by declaring the honest universe. | A strategy that legitimately scores a narrower set than it can trade (then check the weights too). |
| Survivorship FAIL at more than 1 % missing exits | Some mismatch is identifier noise (CIK changes, mergers). Above 1 % the gap is systematic, and missing exits are the bad ones (defaults), so even a small share biases returns upward. | The universe reconciliation shows identifier noise alone exceeds 1 %. |
| WARN when a single feature's IC > 0.3 | Published single-factor monthly ICs are usually below 0.1. An IC above 0.3 is much more likely to be a leak than a discovery, but not certainly, so it warns rather than fails. | Never as a FAIL; the level is a convention. |
| PBO sensitivity at S = 24: sample combinations | C(24, 12) = 2,704,156 splits is too many to enumerate cheaply; a seeded random sample of 20,000 estimates the same share to within about ±0.007 (95 %). Changed in this pass (§5.3). | Runtime allows full enumeration. |

## 12. Glossary

| Term | Definition | Plain language |
|---|---|---|
| Sharpe ratio (SR) | Mean excess return divided by its standard deviation, per period | Return per unit of risk |
| Annualized Sharpe | Per-period SR × √(periods per year) | The same, scaled to a year |
| Skewness / kurtosis | Third / fourth standardized moments of returns; kurtosis 3 = normal | Lopsidedness / fat tails of the return distribution |
| PSR (Probabilistic Sharpe Ratio) | Probability that the true SR exceeds a benchmark SR*, given sample length, skew and kurtosis | "How sure are we this Sharpe is above X?" |
| DSR (Deflated Sharpe Ratio) | PSR with the benchmark set to the expected best SR among N trials of pure noise | Sharpe after charging for how many things you tried |
| Selection bias / multiple testing | Reporting the best of many trials as if it were the only one | Flip 200 coins, report the luckiest |
| Trial family | The set of trials competing for the same claim; N for DSR | All the attempts at one idea |
| Overfitting | A model that fits noise in the sample and fails out of sample | Memorizing the test instead of learning |
| IS / OOS | In-sample (used to choose or fit) / out-of-sample (held out) | Practice data / exam data |
| PBO (Probability of Backtest Overfitting) | Probability that the in-sample best configuration ranks below median out of sample | How often the "winner" turns out average or worse |
| CSCV | Combinatorially symmetric cross-validation: all half/half splits of S blocks | Try every way of splitting the history into practice and exam |
| Logit | ln(p / (1 − p)) | Turns a 0–1 rank into a number centred on 0 |
| Benjamini–Hochberg (BH) | Procedure that controls the false discovery rate across several tests | Limits the share of "discoveries" that are flukes |
| FDR | Expected share of false positives among the results called significant | Of what we call real, how much is noise |
| p-value | Probability of a result at least this extreme if there were no effect | "How surprising if nothing is there?" |
| Cross-validation (CV) | Repeated train/test splits to estimate out-of-sample performance | Several practice/exam rounds |
| Walk-forward | Train on the past, test on the next block, roll forward | Re-run history one step at a time |
| Purging | Dropping training rows whose labels overlap the test period | Remove practice questions that contain exam answers |
| Embargo | Dropping training rows just after the test period | A buffer zone so neighbouring data cannot leak |
| Label / label horizon | The outcome to predict / how far ahead it looks | The answer / how long until we know it |
| Label leakage | Training data containing information about test labels | The answer key leaks into practice |
| CPCV | Combinatorial purged CV: many purged train/test combinations, many backtest paths | Many purged practice/exam arrangements |
| Brier score / skill score | Mean squared error of probability forecasts / improvement over a reference forecast | How wrong the probabilities are / how much better than guessing the average |
| AUC | Probability a random positive is ranked above a random negative | How well scores separate yes from no |
| Calibration | Agreement between predicted probabilities and observed frequencies | When we say 30 %, it happens about 30 % of the time |
| Block bootstrap | Resampling contiguous blocks of data to estimate uncertainty with serial correlation | Re-shuffling chunks of history to get error bars |
| Sign-flip test | A test that compares the observed sum of block values with the sums under every assignment of + and − signs; exact when each value is symmetric about zero under the null | If there were no skill, each block could as easily have come out negative; count how often flipping signs does as well |
| Cluster-robust variance | A variance estimate that adds up errors within each cluster (here an issuer) before squaring, so correlated rows are not counted as independent | 40 rows from one company are one opinion, not 40 |
| Degrees of freedom | The number of independent pieces of information left to estimate spread | With 3 blocks you have 2 chances to see how much blocks differ |
| Rejudge | A ledger event recording that a completed trial was judged again on the same inputs with a changed test | The exam was re-marked; the paper is the same |
| IC (information coefficient) | Correlation between a signal and the next-period outcome across entities | How well the score lines up with what happened next |
| Turnover | Share of the portfolio traded per period | How much we trade |
| Delay canary | p2 re-derives returns with every trade filled one period later and compares Sharpe ratios | If one period's delay kills it, suspect a peek |
| V floor | The variance of Sharpe ratios used by DSR is at least the sampling variance 1/(T_eff − 1) of one noise trial | Near-copies can't make the bar easier |
| Project-wide N | The number of registered trials in the whole ledger, across families | Everything you tried, however you grouped it |
| Bartlett weights | Weights 1 − k/(L+1) on the lag-k autocorrelations when estimating long-run variance; they keep the estimate positive | Trust nearby lags more than distant ones |
| Cap | A condition that limits the verdict to INCONCLUSIVE without being a reason to reject | "Can't confirm", not "wrong" |
| Waiver | A caller's written reason for not supplying an input a capping check needs; printed in the report | Signing for a missing document |
| Closed family | A family to which no more trials can be added, so its N is final | The tally is locked |
| Stale report | A report whose family has more registered trials now than when it was written (`report.is_stale`) | The scoreboard has moved since |
| Look-ahead bias | Using information not available at decision time | Peeking at the future |
| Survivorship bias | Testing only on entities that still exist at the end of the sample | Ignoring the companies that went bust |
| Ledger | Append-only log of every registered trial and its outcome | The lab notebook nobody can erase |
| Serial correlation | Correlation of a series with its own past values | Today looks like yesterday |
| Standard error | The standard deviation of an estimate across repeated samples | How much a number would wobble if you reran history |
| Bonferroni correction | Test each of m hypotheses at level α/m, which bounds the chance of any false discovery at α | Very strict: with many tests, almost nothing passes |
