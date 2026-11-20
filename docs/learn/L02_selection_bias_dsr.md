# L02 — Selection bias and the Deflated Sharpe Ratio

Version 0.1 · Used by: p2 · Design: [02 §5.3](../design/02_p2_validation_engine.md)

## 1. The question

A backtest shows an annualized Sharpe ratio of 1.25 over five years. Is that evidence of skill,
or the expected result of having tried many things?

## 2. Intuition first

Ask 200 people to flip a coin 60 times. Someone will get 40 heads. That person is not a skilled
flipper; the result is what 200 tries produce. If you only hear from the winner, you cannot tell
the difference.

Backtesting is the same. Every parameter tweak, every factor tried and dropped, every "let me
just check with a different lookback" is a coin flipper. The best result of many tries is biased
upward, and the bias grows with the number of tries. The Sharpe ratio of the winner must be judged
against **what the best of N tries of pure noise would look like**, not against zero.

## 3. Precise version

Per-period Sharpe ratio: `SR = mean(r) / std(r)`. Annualized for display: `SR × √(periods per year)`.

**Probabilistic Sharpe Ratio**, the probability that the true Sharpe exceeds a benchmark `SR*`:

```text
PSR(SR*) = Φ( (SR − SR*) · √(T − 1) / √(1 − g3·SR + (g4 − 1)/4 · SR²) )
```

`T` = number of returns, `g3` = skewness, `g4` = kurtosis (3 for a normal distribution), `Φ` = the
standard normal CDF. With normal returns the denominator is close to 1, and PSR reduces to
`Φ((SR − SR*)·√(T − 1))`: the gap between Sharpe and benchmark, measured in standard errors.

**Expected maximum Sharpe of N noise strategies.** If N strategies have true Sharpe 0 and their
estimated Sharpe ratios have variance `V`, the expected best one is approximately

```text
SR0 = √V · ( (1 − γ)·Φ⁻¹(1 − 1/N) + γ·Φ⁻¹(1 − 1/(N·e)) ),   γ ≈ 0.5772 (Euler–Mascheroni)
```

**Deflated Sharpe Ratio:** `DSR = PSR(SR0)`. It is the probability that the observed Sharpe beats
the best that luck alone would produce in N tries.

## 4. Worked example

Monthly returns, 5 years (`T = 60`). Under pure noise the standard error of a monthly Sharpe
ratio is about `1/√59 = 0.130`.

How good does the best of N noise strategies look? (computed with the formula above)

| Tries N | Expected best, in standard errors | Expected best annualized Sharpe, 5 years | … with 20 years |
|---|---|---|---|
| 1 | 0 | 0.00 | 0.00 |
| 10 | 1.58 | 0.71 | 0.35 |
| 50 | 2.28 | 1.03 | 0.51 |
| 100 | 2.53 | 1.14 | 0.57 |
| 200 | 2.77 | 1.25 | 0.62 |
| 1000 | 3.26 | 1.47 | 0.73 |

```mermaid
%%{init: {"themeVariables": {"xyChart": {"plotColorPalette": "#dc2626, #2563eb"}}}}%%
xychart-beta
    title "Best annualized Sharpe of N pure-noise strategies"
    x-axis "Number of strategies tried" [1, 10, 50, 100, 200, 500, 1000]
    y-axis "Expected best Sharpe (luck only)" 0 --> 1.6
    line [0, 0.71, 1.03, 1.14, 1.25, 1.38, 1.47]
    line [0, 0.35, 0.51, 0.57, 0.62, 0.68, 0.73]
```

Red: 5 years of monthly data. Blue: 20 years. Any backtest Sharpe below the curve for its N and
sample length is what luck alone delivers.

Now the strategy from the question: annualized Sharpe 1.25 over 60 months, monthly Sharpe 0.36.

- Judged as if it were the only try: `PSR(0) = Φ(0.36 × √59) = Φ(2.77) = 0.997`. "99.7 % sure it is real."
- Judged as the best of 200 tries: `SR0 = 0.36` per month, so `DSR = PSR(0.36) = Φ(0) = 0.50`. A coin flip.

Same returns, same Sharpe; the only difference is knowing how many tries came before. That number
lives in the experiment ledger, which is why the ledger is the first component of p2.

Two more observations from the table:
- **Sample length is a defence.** With 20 years instead of 5, the best of 200 noise strategies
  shows only 0.62. Longer samples shrink luck.
- **The penalty grows slowly with N** (roughly with √(2 ln N)). Ten times more tries does not mean ten times the bias,
  which is why honest counting is affordable.

## 5. In this repository

- `p2_research_validation/ledger.py`: every trial is registered *before* it runs, so failed and
  abandoned tries still count.
- `p2_research_validation/stats.py`: `psr`, `expected_max_sharpe`, `dsr`.
- Demo case 5 in Design 02 §8 is exactly this example, run on synthetic data.
- Reports show DSR with the family's N and with the whole project's N (round 1 of the design review).

## 6. Common mistakes

- Counting only the trials that "worked" or that made it into the final notebook.
- Annualizing before testing, then mixing per-period and annual numbers in the formula.
- Ignoring fat tails: negative skew and high kurtosis widen the denominator and lower PSR.
- Treating 200 nearly identical parameter tweaks as 200 independent tries (overstates N; the
  formula uses the variance across tries, which partly corrects for this).
- Reporting a Sharpe without its sample length.

## 7. Check yourself

<details><summary>1. Two strategies both show annualized Sharpe 1.0. One was the only idea tested over 20 years; the other was the best of 50 over 5 years. Which is more credible, and roughly why?</summary>

The first. Over 20 years the best of 50 noise strategies would show about 0.51, and this one was
not even selected. Over 5 years the best of 50 noise strategies shows about 1.03, so the second
result is what luck alone would produce.
</details>

<details><summary>2. Why register a trial before running it rather than after?</summary>

A trial that crashes, or whose result is disappointing, tends not to be recorded afterwards. If
registration comes first, the count includes it automatically.
</details>

<details><summary>3. What happens to DSR when N = 1?</summary>

The formula is undefined there (Φ⁻¹(0) = −∞). By convention SR0 = 0 and DSR equals PSR(0).
</details>

## 8. What building it taught me

*To be filled in while building p2.*

## 9. Revision log

| Version | Date | Change |
|---|---|---|
| 0.1 | 20261119 | First version, written before building p2; table values computed from the formula |

## References

- Bailey, D. H., and López de Prado, M. (2012). The Sharpe Ratio Efficient Frontier. *Journal of Risk*.
- Bailey, D. H., and López de Prado, M. (2014). The Deflated Sharpe Ratio. *Journal of Portfolio Management*.
