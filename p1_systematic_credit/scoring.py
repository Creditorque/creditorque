"""Factor scores: winsorize and z-score within sector, sign so higher is better, average into
group scores and an equal-weight composite (Design 03 §5)."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from p1_systematic_credit.data import MIN_SECTOR

# factor -> sign (+1: higher is better)
GROUPS = {
    "bonds": {
        "value": {"rel_spread": +1},
        "quality": {"leverage": -1, "coverage": +1, "fcf_debt": +1},
        "momentum": {"dspread": -1},
        "low_risk": {"duration": -1},
    },
    "planc": {
        "value": {"mkt_leverage": -1},
        "quality": {"leverage": -1, "coverage": +1, "fcf_debt": +1},
        "momentum": {"mom": +1},
        "low_risk": {"eq_vol": -1},
    },
}
MIN_GROUPS = 3


@dataclass(frozen=True)
class Spec:
    """One pre-declared variant (Design 03 §7)."""

    winsor: float = 0.01
    sector_neutral: bool = True
    skip_month: bool = True
    groups: tuple[str, ...] = ("value", "quality", "momentum", "low_risk")


def _momentum_column(panel: pd.DataFrame, plan: str, skip: bool) -> pd.Series:
    if plan == "bonds":
        return panel["dspread_7_1" if skip else "dspread_6_0"]
    return panel["mom_12_1" if skip else "mom_12_0"]


def _peer_groups(panel: pd.DataFrame, sector_neutral: bool) -> pd.Series:
    if not sector_neutral:
        return pd.Series("all", index=panel.index)
    n = panel.groupby(["decision_at", "sector"])["cik"].transform("size")
    return panel["sector"].where(n >= MIN_SECTOR, "Other")


def zscore(x: pd.Series, keys: list[pd.Series], winsor: float) -> pd.Series:
    """Winsorize at (winsor, 1 − winsor) then z-score within each group of ``keys``."""
    g = x.groupby(keys)
    lo, hi = (
        g.transform(lambda s: s.quantile(winsor)),
        g.transform(lambda s: s.quantile(1 - winsor)),
    )
    w = x.clip(lo, hi)
    g = w.groupby(keys)
    sd = g.transform("std")
    return ((w - g.transform("mean")) / sd).where(sd > 0)


def score(panel: pd.DataFrame, plan: str, spec: Spec) -> pd.DataFrame:
    """decision_at, cik, one column per group score, and ``score`` (mean of available groups;
    NaN with fewer than MIN_GROUPS groups, or for a single-group spec, the group itself)."""
    p = panel.assign(
        **{"dspread" if plan == "bonds" else "mom": _momentum_column(panel, plan, spec.skip_month)}
    )
    keys = [p["decision_at"], _peer_groups(p, spec.sector_neutral)]
    out = p[["decision_at", "cik"]].copy()
    for group in spec.groups:
        zs = [sign * zscore(p[f], keys, spec.winsor) for f, sign in GROUPS[plan][group].items()]
        out[group] = pd.concat(zs, axis=1).mean(axis=1)
    g = out[list(spec.groups)]
    need = MIN_GROUPS if len(spec.groups) > 1 else 1
    out["score"] = g.mean(axis=1).where(g.notna().sum(axis=1) >= need)
    return out


def quintiles(scores: pd.DataFrame) -> pd.Series:
    """1 (worst) … 5 (best) per decision, by score rank; NaN scores get no quintile."""
    pct = scores.groupby("decision_at")["score"].rank(pct=True, method="first")
    return np.ceil(pct * 5).clip(1, 5)
