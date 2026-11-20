"""Quintile long–short backtest producing a p2 ``StrategyResult`` (Design 03 §6).

Each decision: long the best quintile (Q5), short the worst (Q1), equal weight within each leg
(+1 and −1 of NAV). Weights decided at ``t_k`` earn the period labelled ``t_{k+1}`` (fill at the
next close). Costs: one-way turnover × 2 × ``one_way_bps``, charged in the period the trade
is made for; the first decision pays for entering both legs. Weights are reset to equal each
month; drift within the month is ignored.
"""

from __future__ import annotations

import pandas as pd

from p2_research_validation.contracts import StrategyResult

ONE_WAY_BPS = 30.0  # IG 20 / HY 50 blended by the 75 % IG share of bond issuers, rounded up


def weights(scores: pd.DataFrame, q: pd.Series) -> pd.DataFrame:
    s = scores.assign(q=q).dropna(subset=["q"])
    legs = s[s["q"].isin([1, 5])].copy()
    n = legs.groupby(["decision_at", "q"])["cik"].transform("size")
    legs["weight"] = (legs["q"] == 5).map({True: 1.0, False: -1.0}) / n
    return legs[["decision_at", "cik", "weight"]].rename(columns={"cik": "entity_id"})


def _period_map(decisions: pd.DatetimeIndex) -> dict:
    return dict(zip(decisions[:-1], decisions[1:], strict=True))


def run(
    scores: pd.DataFrame,
    q: pd.Series,
    returns: pd.DataFrame,
    features: pd.DataFrame,
    decisions: pd.DatetimeIndex,
    one_way_bps: float = ONE_WAY_BPS,
) -> StrategyResult:
    """``returns``: period_end, cik, ret. ``decisions``: the full decision grid of the plan;
    the last decision has no period after it and is not traded."""
    nxt = _period_map(decisions)
    w = weights(scores, q)
    w = w[w["decision_at"].isin(nxt)]
    asset = returns.rename(columns={"cik": "entity_id"})
    m = w.assign(period_end=w["decision_at"].map(nxt)).merge(
        asset, on=["period_end", "entity_id"], how="left"
    )
    periods = pd.DatetimeIndex(sorted(nxt.values()))
    gross = (m["weight"] * m["ret"].fillna(0.0)).groupby(m["period_end"]).sum()
    gross = gross.reindex(periods, fill_value=0.0)
    wide = w.pivot_table(index="decision_at", columns="entity_id", values="weight", fill_value=0.0)
    wide = wide.reindex(sorted(nxt), fill_value=0.0)
    turnover = (wide.diff().fillna(wide).abs().sum(axis=1) / 2).set_axis(
        pd.DatetimeIndex([nxt[t] for t in wide.index])
    )
    net = gross - 2 * turnover * one_way_bps / 1e4
    return StrategyResult(
        returns=net,
        gross_returns=gross,
        turnover=turnover,
        weights=w,
        universe=scores[["decision_at", "cik"]].rename(columns={"cik": "entity_id"}),
        features=features,
        periods_per_year=12,
        cost_model={"one_way_bps": one_way_bps, "basis": "flat, IG/HY blend"},
        asset_returns=asset[asset["period_end"].isin(periods)][["period_end", "entity_id", "ret"]],
    )


def quintile_returns(q: pd.Series, scores: pd.DataFrame, returns: pd.DataFrame, decisions):
    """Mean next-period return per quintile per period (equal weight), plus the universe."""
    nxt = _period_map(decisions)
    s = scores.assign(q=q).dropna(subset=["q"])
    s = s[s["decision_at"].isin(nxt)]
    m = s.assign(period_end=s["decision_at"].map(nxt)).merge(
        returns, on=["period_end", "cik"], how="left"
    )
    m["ret"] = m["ret"].fillna(0.0)
    by_q = m.pivot_table(index="period_end", columns="q", values="ret", aggfunc="mean")
    by_q.columns = [f"Q{int(c)}" for c in by_q.columns]
    by_q["universe"] = m.groupby("period_end")["ret"].mean()
    return by_q


def missing_return_share(w: pd.DataFrame, returns: pd.DataFrame, decisions) -> float:
    """Share of held positions (by count) with no next-period return (booked at 0)."""
    nxt = _period_map(decisions)
    w = w[w["decision_at"].isin(nxt)]
    m = w.assign(period_end=w["decision_at"].map(nxt)).merge(
        returns.rename(columns={"cik": "entity_id"}), on=["period_end", "entity_id"], how="left"
    )
    return float(m["ret"].isna().mean())
