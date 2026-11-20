"""ADR-0009 item 4, the pre-registered smoothing test (criteria in the ADR, commit ee3c91f).

Reproduce: ``uv run python -m p2_research_validation.smoothing_test``. Prints the false positive
rate (true Sharpe 0) and power for the Bartlett taper used by p2 and the rejected flat window.
"""

from __future__ import annotations

import numpy as np

from . import demo
from . import stats as st
from .verdict import DSR_PASS


def _t_eff_flat(r: np.ndarray, max_lag: int) -> float:
    """effective_t with uniform weights instead of Bartlett (the rejected candidate)."""
    lags = min(max_lag, len(r) // 4)
    factor = 1.0 + 2.0 * sum(st.autocorr(r, k) for k in range(1, lags + 1))
    rho = st.autocorr1(r)
    if rho > st.RHO_THRESHOLD:
        factor = max(factor, (1 + rho) / (1 - rho))
    return len(r) / max(1.0, factor)


def _passes(x: np.ndarray, window: str, max_lag: int) -> float:
    out = []
    for r in x:
        t = st.sharpe_test(r, 1, max_lag=max_lag)
        t_eff = t.t_eff if window == "bartlett" else _t_eff_flat(r, max_lag)
        out.append(st.psr(t.sharpe, t_eff, t.skew, t.kurt) >= DSR_PASS)
    return float(np.mean(out))


def _held_out(rng, n, t, sr):
    return demo._smoothed(rng, n, t, sr, theta=0.6, lag=6)


def main(n: int = 500) -> None:
    gens = [
        ("gaussian", demo._gaussian),
        ("fat-tailed", demo._fat_tailed),
        ("smoothed lag 3", demo._smoothed),
        ("held-out lag 6", _held_out),
    ]
    for window in ("bartlett", "flat"):
        rng = np.random.default_rng(0)
        print(f"== {window}: PASS rate by years / true annualized Sharpe")
        for name, gen in gens:
            cells = []
            for years in (5, 10, 20):
                for sr in (0.0, 0.3, 0.6, 1.0):
                    x = gen(rng, n, 12 * years, sr / np.sqrt(12))
                    cells.append(f"{years}y/{sr}:{_passes(x, window, 12):.1%}")
            print(f"{name:15}", " ".join(cells))
        rng = np.random.default_rng(1)
        e = rng.standard_normal((n, 1260 + 21))
        daily = (e[:, 21:] + 0.8 * e[:, :-21]) / np.sqrt(1.64)
        print(f"daily lag 21, 5 y, Sharpe 0: {_passes(daily, window, 252):.1%}")


if __name__ == "__main__":
    main()
