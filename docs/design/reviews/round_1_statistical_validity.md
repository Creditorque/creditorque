# Design self-critique, round 1: statistical validity

Lens: assume the design is implemented exactly as written. Where could it still produce a result
that looks valid but is not, or reject a result that is valid?

| # | Finding | Severity | Change | Where |
|---|---|---|---|---|
| 1 | Trial families let selection *across* families go uncounted: four families tried, best one reported, each with a small N. | major | DSR reported at family N (verdict) and project-wide N (disclosed stress test). | Design 02 §5.3 |
| 2 | The referee itself was never validated. A p2 that rejects everything passes demo cases 1–5. | major | Demo case 6: false positive rate on noise (≤ 5 %) and power at three true Sharpe levels; power curve published. | Design 02 §8 |
| 3 | Evaluated bond prices are smoothed; positive autocorrelation understates volatility and inflates Sharpe. | major | Lo (2002) autocorrelation-adjusted Sharpe; DSR uses it when first-order autocorrelation > 0.1. | Design 02 §5.3, Design 03 §10 |
| 4 | A correct point-in-time universe does not prevent survivorship bias *inside* the backtest if exiting issuers are dropped from period returns. | major | Exit returns booked (last price or 40 % recovery); unit test. | Design 03 §6.6 |
| 5 | Fiscal Q4 is not reported in XBRL as a quarter; naive TTM sums would mix periods or use the 10-K value too early. | minor | Q4 = annual − Q1..Q3, available at the 10-K acceptance time. | Design 03 §5 |
| 6 | Beating the overall event frequency is trivial for call/refinancing events: large, frequent issuers dominate. | major | Skill measured against a naive history model (size decile × past events). | Design 04 §5 |

Correction (found by the pre-commit review of this round): finding 2 overstated the gap. A referee
that rejects everything fails case 4, so cases 1–5 do catch that extreme. The real gap is
narrower and still holds: cases 1–5 cannot show whether the *statistical* thresholds are too loose
or too strict. Case 6 remains. The same review found that case 6's "≤ 5 %" false positive target
would fail about half the time at a nominal 5 % (sampling error over 500 draws); now ≤ 7 %.

Considered and kept:
- PBO over 8 highly correlated variants has little power. Kept: the variants are the honest set of
  choices made; low PBO power is stated in the report rather than padded with artificial variants.
- Thresholds (DSR 0.95, PBO 0.5) are conventions. Kept, but case 6 now shows what they imply.
