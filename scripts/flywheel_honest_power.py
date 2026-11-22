"""What an honest point-in-time pipeline can learn from the mock world (Design 08, "Why").

For each seed: decide at every quarter end t, feature = the latest 4-quarter change visible in
the PIT store at t, label = any downgrade in (t, t + 4 quarters]. One in-sample logistic per seed
pooled over its decision dates (features are point in time; the slope is not out of sample);
ordinary and issuer-clustered t-statistics. Rows: the real factor, one decoy, and the real
factor in a world with b = 0. Not the acceptance test (step 3 uses the p2 Evaluator); a check
that the world is learnable without look-ahead.

Reproduce: ``uv run python scripts/flywheel_honest_power.py`` (about 30 s).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from common.pit import AVAILABLE_AT, assert_no_look_ahead
from flywheel.store import PITStore
from flywheel.world import NOISE_FIELDS, TRUTH, Truth, generate

B2 = Truth(a=-4.83, b=2.0)  # the world this measurement ran on, before ADR-0029 set b = 6


def _fit(x: np.ndarray, y: np.ndarray, groups: np.ndarray) -> tuple[float, float, float]:
    """Slope, ordinary t and issuer-clustered (sandwich) t of y ~ logistic(a + b x)."""
    X = np.column_stack([np.ones(len(x)), x])
    beta = np.zeros(2)
    for _ in range(30):
        p = 1 / (1 + np.exp(-X @ beta))
        beta += np.linalg.solve(X.T @ (X * (p * (1 - p))[:, None]), X.T @ (y - p))
    p = 1 / (1 + np.exp(-X @ beta))
    bread = np.linalg.inv(X.T @ (X * (p * (1 - p))[:, None]))
    scores = pd.DataFrame(X * (y - p)[:, None]).groupby(groups).sum().to_numpy()
    se = np.sqrt(bread[1, 1])
    se_cl = np.sqrt((bread @ (scores.T @ scores) @ bread)[1, 1])
    return beta[1], beta[1] / se, beta[1] / se_cl


def _seed(seed: int, truth: Truth, field: str) -> tuple[float, float, float]:
    w = generate(seed, truth=truth)
    store = PITStore()
    store.append(w.records, at=w.records[AVAILABLE_AT].min())
    dg = w.records[w.records["field"] == "downgrade"]
    h = truth.horizon_q
    parts = []
    for k in range(h + 1, len(w.quarter_ends) - h):
        t, t_end = w.quarter_ends[k], w.quarter_ends[k + h]
        seen = store.as_of(t)
        rows = seen[seen["field"] == field]
        f = rows.pivot(index="period_end", columns="issuer", values="value")
        x = f.iloc[-1] - f.iloc[-1 - h]
        used = rows[rows["period_end"].isin(f.index[[-1 - h, -1]])]
        assert_no_look_ahead(used.assign(decision_at=t))  # rule 1, on the rows the feature used
        hit = dg[(dg[AVAILABLE_AT] > t) & (dg[AVAILABLE_AT] <= t_end)]["issuer"]
        parts.append(pd.DataFrame({"x": x.to_numpy(), "y": x.index.isin(hit), "g": x.index}))
    d = pd.concat(parts)
    return _fit(d["x"].to_numpy(), d["y"].to_numpy(float), d["g"].to_numpy())


def main(seeds: int = 20) -> None:
    rows = [
        ("real factor", B2, [TRUTH.factor]),
        ("10 decoys", B2, list(NOISE_FIELDS)),  # pooled: 10 x seeds null trials
        ("factor, b = 0", Truth(a=B2.a, b=0.0), [TRUTH.factor]),  # as run for F65
    ]
    for name, truth, fields in rows:
        r = np.array([_seed(s, truth, f) for s in range(seeds) for f in fields])
        print(
            f"{name:15s} median b {np.median(r[:, 0]):5.2f}  t {np.median(r[:, 1]):5.1f}"
            f"  t_clustered {np.median(r[:, 2]):5.1f}  pass |t|>1.96: ordinary"
            f" {np.mean(abs(r[:, 1]) > 1.96):4.0%}, clustered {np.mean(abs(r[:, 2]) > 1.96):4.0%}"
        )


if __name__ == "__main__":
    main()
