"""Monthly factor panels and forward returns for the two return plans, cached under data/p1/.

``bonds``: issuers with linked bonds; returns are real bond excess returns (ADR-0011).
``planc``: issuers with listed stock; returns are the plan C model (ADR-0010, Design 03 §6.4):
  r = h · (r_equity − β · r_market) + r_IG credit, with h the Merton hedge ratio at the decision.
Each panel row: decision_at, cik, sector, raw factor columns, feature_available_at.
Returns: period_end, cik, ret (the period after decision_at, labelled with the next decision).
"""

from __future__ import annotations

import pandas as pd

from common import store
from common.pit import AVAILABLE_AT
from p1_systematic_credit import data, factors

PLANS = ("bonds", "planc")
BOND_END = (
    "2025-03-31"  # panel ends 2025-03: decisions to Feb are traded, March labels the last period
)


def _cache(name: str):
    path = store.data_root() / "p1" / f"{name}.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def _base(grid: pd.DatetimeIndex) -> pd.DataFrame:
    """Members (no financials) with TTM fundamentals and quality factors."""
    members = data.universe()
    members = members[members["decision_at"].isin(grid)]
    facts = store.read_table("xbrl_facts")
    fund = data.fundamentals(data.ttm_facts(facts), data.shares_facts(facts), grid)
    b = members.merge(fund, on=["decision_at", "cik"], how="left")
    q = factors.quality(b, b["total_debt"])
    return pd.concat([b, q], axis=1)


def _avail(df: pd.DataFrame, cols: list[str]) -> pd.Series:
    return df[cols].max(axis=1)


def build_planc(base: pd.DataFrame, grid: pd.DatetimeIndex) -> tuple[pd.DataFrame, pd.DataFrame]:
    eq, fwd = factors.equity(grid, base["ticker"].dropna().unique().tolist())
    p = base.merge(eq, on=["decision_at", "ticker"], how="inner")
    p["market_cap"] = p["price_raw"] * p["shares"]
    p = p[p["market_cap"] > 0]
    p["mkt_leverage"] = p["total_debt"] / (p["total_debt"] + p["market_cap"])
    rf = _rf(grid)
    p["dd"], p["hedge"] = factors.merton(
        p["market_cap"], p["total_debt"], p["eq_vol"], p["decision_at"].map(rf)
    )
    p["feature_available_at"] = _avail(p, ["decision_at", "fund_available_at", "eq_available_at"])

    # Returns: hedge and beta from the decision, equity move over the next period.
    nxt = dict(zip(grid[:-1], grid[1:], strict=True))
    pos = p[["decision_at", "cik", "ticker", "hedge", "eq_beta"]].assign(
        period_end=p["decision_at"].map(nxt)
    )
    w = fwd.pivot_table(index="period_end", columns="ticker", values="eq_ret")
    mkt = w[factors.MARKET].rename("mkt_ret")
    r = pos.merge(fwd, on=["period_end", "ticker"]).join(mkt, on="period_end")
    r = r.join(factors.bucket_return(fwd), on="period_end")
    r["ret"] = (
        r["hedge"] * (r["eq_ret"] - r["eq_beta"].fillna(1.0) * r["mkt_ret"]) + r["bucket_ret"]
    )
    return p, r[["period_end", "cik", "ret"]].dropna()


def build_bonds(base: pd.DataFrame, grid: pd.DatetimeIndex) -> tuple[pd.DataFrame, pd.DataFrame]:
    grid = grid[grid <= pd.Timestamp(BOND_END + " 23:59", tz="UTC")]
    link = store.read_table("issuer_cusip_map")
    im = factors.bond_issuer_months(link)
    bf = factors.bond_features(im, grid)
    p = base.merge(bf, on=["decision_at", "cik"], how="inner")
    p["feature_available_at"] = _avail(p, ["decision_at", "fund_available_at", "bond_available_at"])
    r = factors.bond_forward(im, grid)
    nxt = set(grid[1:])
    return p, r[r["period_end"].isin(nxt)]


def _rf(grid: pd.DatetimeIndex) -> pd.Series:
    """3-month T-bill rate (decimal) known at each decision."""
    m = store.read_table("macro_series")
    m = m[m["series_id"] == "DTB3"].dropna(subset=["value"]).sort_values(AVAILABLE_AT)
    idx = m[AVAILABLE_AT].searchsorted(grid, side="right") - 1
    return pd.Series(m["value"].to_numpy()[idx] / 100, index=grid)


def build(refresh: bool = False) -> dict[str, tuple[pd.DataFrame, pd.DataFrame]]:
    paths = {(k, part): _cache(f"{k}_{part}") for k in PLANS for part in ("features", "returns")}
    if not refresh and all(p.exists() for p in paths.values()):
        return {
            k: tuple(pd.read_parquet(paths[(k, x)]) for x in ("features", "returns")) for k in PLANS
        }
    grid = data.decisions()
    base = _base(grid)
    out = {"planc": build_planc(base, grid), "bonds": build_bonds(base, grid)}
    for k, (f, r) in out.items():
        f.to_parquet(paths[(k, "features")])
        r.to_parquet(paths[(k, "returns")])
    return out
