# L04 — Probability of backtest overfitting (PBO)

Version 0.3 · Used by: p2, p1, p5 · Design: [02 §5.3](../design/02_p2_validation_engine.md)

## 1. The question

You tried N configurations and picked the best one in the backtest. How likely is it that the one
you picked would be merely average, or worse, on data it was not picked on?

## 2. Intuition first

DSR (L02) asks whether the winner's Sharpe is too high to be luck. PBO asks a different question:
**does the selection process itself work?** If picking the in-sample best reliably finds a
configuration that also does well out of sample, selection is adding value. If the in-sample best
is a coin flip out of sample, the selection step is fitting noise.

The trick is to replay the selection many times. Cut history into blocks. Use half the blocks to
pick a winner, the other half to see how the winner ranks. Do this for every way of splitting the
blocks in half. The share of splits in which the winner lands in the bottom half out of sample is PBO.

```mermaid
flowchart TD
    M["Returns of N configurations<br/>over T periods"] --> B["Cut time into S blocks"]
    B --> C["For every way to pick S/2 blocks:<br/>in-sample = those, out-of-sample = the rest"]
    C --> W["Pick the in-sample winner"]
    W --> R["Where does it rank<br/>out of sample?"]
    R --> P["PBO = share of splits where it ranks<br/>at or below the median"]
```

## 3. Precise version

Matrix `M`: `T` periods × `N` configurations of returns. Split rows into `S` contiguous blocks
(`S` even). For each of the `C(S, S/2)` combinations:

1. In-sample (IS) = the chosen `S/2` blocks; out-of-sample (OOS) = the others.
2. `n*` = the configuration with the highest IS Sharpe.
3. `r` = rank of `n*` by OOS Sharpe (1 = worst, N = best); `ω = r / (N + 1)`.
4. `λ = ln(ω / (1 − ω))`; `λ ≤ 0` means the winner is at or below the OOS median.

`PBO = (number of combinations with λ ≤ 0) / C(S, S/2)`.

Reading it: PBO near 0, selection finds real winners; near 0.5, selection is a coin flip, as with
pure noise; above 0.5, the in-sample winner tends to be an out-of-sample loser (selection is
anti-informative, typical of strong overfitting).

## 4. Worked example

Illustrative: `N = 3` configurations, `S = 4` blocks (A, B, C, D), so `C(4, 2) = 6` splits.

| IS blocks | OOS blocks | IS winner | Its OOS rank (of 3) | ω = r/4 | λ ≤ 0? |
|---|---|---|---|---|---|
| A B | C D | #2 | 1 | 0.25 | yes |
| A C | B D | #2 | 3 | 0.75 | no |
| A D | B C | #3 | 2 | 0.50 | yes |
| B C | A D | #1 | 1 | 0.25 | yes |
| B D | A C | #2 | 3 | 0.75 | no |
| C D | A B | #3 | 2 | 0.50 | yes |

PBO = 4/6 ≈ 0.67: in two thirds of the replays, the configuration picked in-sample was at or below
the middle out of sample. Picking the "best" configuration here is worse than picking at random.

With `S = 16` there are 12,870 splits, which is why the result is stable enough to report, and why
p2 also reports PBO at `S = 8` and `S = 24`, to show the answer does not hinge on that choice.

## 5. In this repository

- `p2_research_validation/stats.py`: `pbo_cscv(matrix, S)`.
- p1's 8 pre-declared composite variants form the matrix for p1's PBO; in p5 the matrix is every
  hypothesis that reached a backtest.
- Tested property: on pure noise, PBO averages about 0.5 across seeds; with one configuration
  that has a strong true edge among noise, PBO is near 0.

## 6. Common mistakes

- Computing PBO over a hand-picked shortlist instead of every configuration actually tried.
- Using too few configurations (PBO needs at least a handful; p2 requires N ≥ 4).
- Reading PBO as "the probability this strategy is fake". It measures the selection process, not one strategy.
- Shuffling rows into blocks: blocks must be contiguous in time, or serial correlation leaks across the split.

## 7. Check yourself

<details><summary>1. All N configurations are nearly identical (highly correlated). What PBO do you expect, and what does it mean?</summary>

Close to 0.5 if they are all noise, but the number says little either way: when the candidates
barely differ, which one wins is arbitrary. Low variety means low power, not safety.
</details>

<details><summary>2. DSR is high but PBO is 0.7. What would you conclude?</summary>

The winner's Sharpe is unlikely to be luck *given N*, but the way it was selected does not carry
over out of sample. Look for a regime change or a configuration that won only in one block,
and do not trust the selection.
</details>

## 8. What building it taught me

**1. PBO is very noisy for a single family.** On pure noise it averages 0.5, as the theory says,
but its standard deviation across seeds is 0.13 to 0.20 (T = 60 or 240, N = 20 or 200). The
12,870 splits are not independent samples: they reuse the same 16 blocks. One run's PBO of 0.3 or
0.7 is not evidence of much.

**2. PBO measures whether selection helps, not whether the strategy works.** Demo case 4 is a
family of 8 variants that all carry a real signal. On two seeds PBO was 0.83 and 0.67, yet the
variant chosen in-sample was profitable out of sample in 100 % of splits. When all candidates are
good, the in-sample winner is just one of several good ones, and it lands below the median of the
others about half the time. The pre-registered rule "PBO ≥ 0.6 → REJECT" rejected a real effect.
The fix is proposed in ADR-0007: also require that the chosen strategy fails out of sample.
*Update 20261120:* ADR-0007 accepted and applied. Those two seeds now get INCONCLUSIVE ("selection
added nothing"), not REJECT. They do not get PASS: a high PBO can still tell you the choice among
variants was arbitrary, and that is worth saying.

**3. I had half-known this.** Section 6 of this note already said near-identical candidates give
PBO ≈ 0.5 regardless of skill, and the design added a "low variety" cut-off at correlation 0.95.
The case 4 variants have median correlation 0.74 to 0.81, well below the cut-off, and the same
thing happened. The issue is not similarity; it is that all candidates are good.

**4. A tie at the median is not overfitting.** With an odd number of candidates the in-sample
winner can land exactly on the out-of-sample median; the paper's `λ ≤ 0` counts that as overfit.
On pure noise with N = 5 that gave a mean PBO of 0.60 and a REJECT more than half the time. I had
tested the "noise ≈ 0.5" property only at N = 20, an even number, so the test could not see it.
Counting a tie as half restores 0.5 (now tested at N = 5, 7, 20).

**5. Testing the rule I changed.** ADR-0007 was accepted before its own falsification test ran,
which the review rightly flagged. Run afterwards on 200 synthetic families per cell: noise families
never PASS, all-good families are almost never rejected (ADR-0007 moves 35–44 % of them from
REJECT to INCONCLUSIVE), and a family with one real strategy among noise PASSes 63 % of the time.
The rule held, but the order was wrong; the test belongs before the decision.

## 9. Revision log

| Version | Date | Change |
|---|---|---|
| 0.1 | 20261119 | First version, written before building p2 |
| 0.2 | 20261120 | Section 8 written from the first p2 build and demo run |
| 0.3 | 20261120 | Section 8 points 4–5: tie at the median; family-level test of ADR-0007 |

## References

- Bailey, D. H., Borwein, J., López de Prado, M., and Zhu, Q. J. (2017). The Probability of Backtest
  Overfitting. *Journal of Computational Finance*.
