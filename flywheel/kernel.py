"""L1 shared kernel: the clock, the one feature and label definition, and the logistic fit.

Design 08 §3-4. Only ``turns`` advances time. The Signal Forge builds the rows of both its
calls (history and score) with ``panel``, so a feature is computed one way, from records
available at each decision date.
"""

from __future__ import annotations

from collections.abc import Iterator

import numpy as np
import pandas as pd
from scipy.special import expit

from .pit import AVAILABLE_AT

HORIZON_Q = 4  # label horizon: downgrade within 4 quarters after the decision
TARGET = "downgrade_4q"
TRANSFORMS = ("level", "change")


def turns(quarter_ends: pd.DatetimeIndex, start_q: int) -> Iterator[pd.Timestamp]:
    """The clock: one turn per quarter end from index ``start_q`` on. Nothing else moves time."""
    if not 0 <= start_q < len(quarter_ends):
        raise ValueError(f"start_q must be in [0, {len(quarter_ends)}), got {start_q}")
    yield from quarter_ends[start_q:]


def label_end(d: pd.Timestamp) -> pd.Timestamp:
    """End of the label window (d, d + HORIZON_Q quarters] for a quarter-end decision ``d``."""
    return d + pd.offsets.QuarterEnd(HORIZON_Q)


def feature_at(
    view: pd.DataFrame, field: str, transform: str, dates: pd.DatetimeIndex
) -> pd.DataFrame:
    """One row per (decision date, issuer) that has the feature: ``decision_at``, ``issuer``,
    ``x``, ``feature_available_at`` and ``fact_ids`` (source ids used). At each date only
    records with ``available_at <= date`` are used; ``change`` is the latest known value minus
    the value HORIZON_Q quarters before it."""
    if transform not in TRANSFORMS:
        raise ValueError(f"transform must be one of {TRANSFORMS}, got {transform!r}")
    rows = view[view["field"] == field]
    val = rows.pivot(index="period_end", columns="issuer", values="value").sort_index()
    avail = rows.pivot(index="period_end", columns="issuer", values=AVAILABLE_AT).loc[val.index]
    sid = rows.pivot(index="period_end", columns="issuer", values="source_id").loc[val.index]
    periods, issuers = val.index, val.columns
    v, a, s = val.to_numpy(), avail.to_numpy("datetime64[ns]"), sid.to_numpy()
    back_period = periods - pd.offsets.QuarterEnd(HORIZON_Q)
    back_pos = periods.get_indexer(back_period)  # -1 when that quarter is not in the data
    out = []
    for d in dates:
        known = a <= np.datetime64(d)
        if not known.any():
            continue
        pos = np.where(known, np.arange(len(periods))[:, None], -1).max(axis=0)
        cols = np.flatnonzero(pos >= 0)
        p0 = pos[cols]
        x, used_at, ids = v[p0, cols], a[p0, cols], [[i] for i in s[p0, cols]]
        if transform == "change":
            pb = back_pos[p0]
            ok = pb >= 0
            ok[ok] &= known[pb[ok], cols[ok]]
            cols, p0, pb = cols[ok], p0[ok], pb[ok]
            x = v[p0, cols] - v[pb, cols]
            used_at = np.maximum(a[p0, cols], a[pb, cols])
            ids = [[i, j] for i, j in zip(s[p0, cols], s[pb, cols], strict=True)]
        out.append(
            pd.DataFrame(
                {
                    "decision_at": d,
                    "issuer": issuers[cols],
                    "x": x.astype(float),
                    "feature_available_at": used_at,
                    "fact_ids": ids,
                }
            )
        )
    cols_ = ["decision_at", "issuer", "x", "feature_available_at", "fact_ids"]
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame(columns=cols_)


def labels(view: pd.DataFrame, rows: pd.DataFrame) -> pd.DataFrame:
    """Add ``label`` (downgrade in (decision_at, label_end]), ``label_start`` and ``label_end``.
    The caller must pass a view in which every row's label window has closed."""
    dg = view[view["field"] == "downgrade"][["issuer", AVAILABLE_AT]]
    end = rows["decision_at"].map(label_end)
    m = rows[["decision_at", "issuer"]].assign(label_end=end).merge(dg, on="issuer", how="left")
    hit = (m[AVAILABLE_AT] > m["decision_at"]) & (m[AVAILABLE_AT] <= m["label_end"])
    y = hit.groupby([m["decision_at"], m["issuer"]]).any()
    key = pd.MultiIndex.from_frame(rows[["decision_at", "issuer"]])
    return rows.assign(
        label=y.reindex(key).to_numpy(bool).astype(int),
        label_start=rows["decision_at"],
        label_end=end,
    )


def panel_dates(calendar: pd.DatetimeIndex, t: pd.Timestamp) -> pd.DatetimeIndex:
    """The decision dates on ``calendar`` whose label window closed by ``t``."""
    return calendar[calendar.map(label_end) <= t]


def panel(
    view: pd.DataFrame, field: str, transform: str, t: pd.Timestamp, calendar: pd.DatetimeIndex
) -> pd.DataFrame:
    """Labelled rows for decision dates on ``calendar`` whose label window closed by ``t``."""
    return labels(view, feature_at(view, field, transform, panel_dates(calendar, t)))


def fit_logit(x: np.ndarray, y: np.ndarray, iters: int = 50) -> np.ndarray:
    """Maximum-likelihood (a, b) of y ~ logistic(a + b x), by Newton's method."""
    X = np.column_stack([np.ones(len(x)), x])
    beta = np.zeros(2)
    for _ in range(iters):
        p = expit(X @ beta)
        step = np.linalg.solve(X.T @ (X * (p * (1 - p))[:, None]), X.T @ (y - p))
        beta += step
        if np.abs(step).max() < 1e-10:
            break
    return beta


def predict(beta: np.ndarray, x: np.ndarray) -> np.ndarray:
    return expit(beta[0] + beta[1] * np.asarray(x, float))
