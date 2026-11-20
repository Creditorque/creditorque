"""Synthetic credit-like panel for demos and tests (Design 02 §8).

Each issuer has a latent fundamental quality ``x`` (persistent AR(1)). Each month:

- default hazard falls with quality: h = BASE_HAZARD * exp(-x); a default returns -60 %
  (40 % recovery) and the issuer exits; a new issuer takes its slot next month;
- carry pays the expected default loss, h * 60 %, so low quality is fairly priced on average:
  its higher yield is exactly eaten by its defaults (the survivorship case depends on this);
- return = carry + beta * market + SIGNAL * x + idiosyncratic noise. ``SIGNAL`` is the weak
  true effect a clean strategy can find;
- next month's quality absorbs part of this month's idiosyncratic shock (fundamentals reveal
  what moved the bond), so using next month's fundamentals is a real look-ahead.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

BASE_HAZARD = 0.002  # monthly default probability at x = 0
LGD = 0.60  # loss given default
PHI = 0.95  # persistence of quality
SHOCK_LINK = 0.5  # share of next month's quality innovation that is this month's return shock
IDIO_VOL = 0.06
SIGNAL = 0.0019  # monthly return per unit of quality (tuned: clean case nets about 0.8 Sharpe)
MARKET_MEAN, MARKET_VOL = 0.002, 0.02


@dataclass(frozen=True)
class Panel:
    quality: pd.DataFrame  # period_end, entity_id, x  (observed at period end)
    returns: pd.DataFrame  # period_end, entity_id, ret (earned over the period ending there)
    universe: pd.DataFrame  # decision_at, entity_id, exit_at (point-in-time reference)
    dates: pd.DatetimeIndex


def make_panel(n_issuers: int = 400, n_months: int = 240, seed: int = 0) -> Panel:
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2005-01-31", periods=n_months + 1, freq="ME")
    ids = np.arange(n_issuers)
    next_id = n_issuers
    x = rng.standard_normal(n_issuers)
    beta = rng.uniform(0.5, 1.5, n_issuers)
    q_rows, r_rows, u_rows = [], [], []
    exits: dict[int, pd.Timestamp] = {}

    for t in range(n_months):
        d, d_next = dates[t], dates[t + 1]
        q_rows.append(pd.DataFrame({"period_end": d, "entity_id": ids.copy(), "x": x.copy()}))
        u_rows.append(pd.DataFrame({"decision_at": d, "entity_id": ids.copy()}))

        hazard = BASE_HAZARD * np.exp(-x)
        m = rng.normal(MARKET_MEAN, MARKET_VOL)
        eps = rng.standard_normal(n_issuers)
        ret = hazard * LGD + beta * m + SIGNAL * x + IDIO_VOL * eps
        default = rng.uniform(size=n_issuers) < hazard
        ret[default] = -LGD
        r_rows.append(pd.DataFrame({"period_end": d_next, "entity_id": ids.copy(), "ret": ret}))

        innov = SHOCK_LINK * eps + np.sqrt(1 - SHOCK_LINK**2) * rng.standard_normal(n_issuers)
        x = PHI * x + np.sqrt(1 - PHI**2) * innov
        for i in np.flatnonzero(default):
            exits[int(ids[i])] = d_next
            ids[i] = next_id
            next_id += 1
            x[i] = rng.standard_normal()
            beta[i] = rng.uniform(0.5, 1.5)

    # Quality observed at the final date (after the last period), for look-ahead features.
    q_rows.append(
        pd.DataFrame({"period_end": dates[n_months], "entity_id": ids.copy(), "x": x.copy()})
    )
    universe = pd.concat(u_rows, ignore_index=True)
    universe["exit_at"] = universe["entity_id"].map(exits)
    quality = pd.concat(q_rows, ignore_index=True)
    # Quality at the exit date of a defaulted issuer: visibly distressed (used only by look-ahead).
    exit_rows = pd.DataFrame(
        {"period_end": list(exits.values()), "entity_id": list(exits.keys()), "x": -3.0}
    )
    quality = pd.concat([quality, exit_rows], ignore_index=True)
    return Panel(quality, pd.concat(r_rows, ignore_index=True), universe, dates[:n_months])


def quintile_weights(
    scores: pd.DataFrame, long_q: int | None = 5, short_q: int | None = 1
) -> pd.DataFrame:
    """Equal weights within quintiles of ``score`` per decision date. Long ``long_q``
    (+1 total), short ``short_q`` (-1 total); either may be None."""
    s = scores.copy()
    s["q"] = s.groupby("decision_at")["score"].transform(
        lambda v: pd.qcut(v.rank(method="first"), 5, labels=False) + 1
    )
    parts = []
    for q, sign in ((long_q, 1.0), (short_q, -1.0)):
        if q is None:
            continue
        sel = s[s["q"] == q].copy()
        sel["weight"] = sign / sel.groupby("decision_at")["entity_id"].transform("size")
        parts.append(sel[["decision_at", "entity_id", "weight"]])
    return pd.concat(parts, ignore_index=True)


def backtest(
    weights: pd.DataFrame, returns: pd.DataFrame, one_way_bps: float = 30.0
) -> tuple[pd.Series, pd.Series, pd.Series]:
    """Weights decided at period end k earn period k + 1 (fill at the next close).
    Returns (net, gross, one-way turnover), indexed by period end."""
    periods = np.sort(returns["period_end"].unique())
    nxt = dict(zip(periods[:-1], periods[1:], strict=True))
    first = returns["period_end"].min()
    nxt[first - pd.offsets.MonthEnd(1)] = first
    w = weights.assign(period_end=weights["decision_at"].map(nxt)).dropna(subset=["period_end"])
    m = w.merge(returns, on=["period_end", "entity_id"], how="left").fillna({"ret": 0.0})
    gross = (m["weight"] * m["ret"]).groupby(m["period_end"]).sum()

    wide = weights.pivot_table(
        index="decision_at", columns="entity_id", values="weight", fill_value=0.0
    )
    traded = wide.diff().abs().sum(axis=1)
    traded.iloc[0] = wide.iloc[0].abs().sum()
    turnover = (traded / 2).rename(index=nxt)
    cost = (traded * one_way_bps / 1e4).rename(index=nxt)
    gross = gross.sort_index()
    net = gross - cost.reindex(gross.index).fillna(0.0)
    return net, gross, turnover.reindex(gross.index).fillna(0.0)
