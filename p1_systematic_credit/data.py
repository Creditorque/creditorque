"""Inputs for p1: decision grid, sectors and point-in-time fundamentals from ``common`` tables.

Everything here is keyed by (decision_at, cik) and carries ``feature_available_at``, the latest
``available_at`` among the inputs used, so p2 can check that no feature came from the future.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from common import store
from common.pit import AVAILABLE_AT

START = "2010-08-01"  # first month with 500 members (Design 01 §13)
STALE = pd.DateOffset(months=15)  # same freshness rule as the universe
MIN_SECTOR = 10  # sectors with fewer names at a date are pooled into "Other" for z-scores


def decisions(end: str | None = None) -> pd.DatetimeIndex:
    t = store.read_table("universe", ["decision_at"])["decision_at"].drop_duplicates()
    t = t[t >= pd.Timestamp(START, tz="UTC")]
    if end is not None:
        t = t[t <= pd.Timestamp(end, tz="UTC")]
    return pd.DatetimeIndex(t.sort_values())


def sector(sic: float) -> str:
    """Broad sector from the SEC SIC code. Financials (60–67) return "Financials" and are
    excluded by the caller: debt-to-EBITDA and coverage do not describe a bank's credit."""
    if not np.isfinite(sic):
        return "Other"
    s, two = int(sic), int(sic) // 100
    if 6000 <= s < 6800:
        return "Financials"
    if two in (10, 12, 13, 14, 29):
        return "Energy"
    if s in range(2830, 2840) or s in range(3840, 3860) or two == 80:
        return "Healthcare"
    if two in (36, 73) or 3570 <= s < 3580:
        return "Technology"
    if two == 48:
        return "Telecom and media"
    if two == 49:
        return "Utilities"
    if two in (24, 26, 28, 30, 32, 33, 34):
        return "Materials"
    if two in (20, 21, 22, 23, 25, 27, 31, 39, 70, 72, 78, 79) or 50 <= two <= 59:
        return "Consumer"
    return "Industrials"


def universe() -> pd.DataFrame:
    """Universe members with sector; financials removed. decision_at, cik, total_debt, sector."""
    u = store.read_table("universe", ["cik", "decision_at", "total_debt", AVAILABLE_AT])
    sm = store.read_table("security_master", ["cik", "ticker", "sic"])
    u = u.merge(sm, on="cik", how="left")
    u["sector"] = u["sic"].map(sector)
    return u[u["sector"] != "Financials"].rename(columns={AVAILABLE_AT: "debt_available_at"})


def reference_universe(members: pd.DataFrame, grid: pd.DatetimeIndex) -> pd.DataFrame:
    """p2 survivorship reference over the traded decisions ``grid``: decision_at, entity_id,
    exit_at (NaT if still a member at the last decision). An issuer exits at the first decision
    after its last membership."""
    last = grid[-1]
    m = members[members["decision_at"].isin(grid)][["decision_at", "cik"]]
    grid = pd.DatetimeIndex(sorted(m["decision_at"].unique()))
    final = m.groupby("cik")["decision_at"].max()
    nxt = pd.Series(grid[1:].append(pd.DatetimeIndex([pd.NaT])), index=grid)
    exit_at = final.map(nxt).where(final < last)
    return m.assign(exit_at=m["cik"].map(exit_at)).rename(columns={"cik": "entity_id"})


# ---- fundamentals: trailing twelve months, first-reported values ----

FLOWS = {
    "ebit": ["OperatingIncomeLoss"],
    "da": ["DepreciationDepletionAndAmortization", "DepreciationAndAmortization"],
    "interest": ["InterestExpense", "InterestExpenseNonoperating"],
    "ocf": ["NetCashProvidedByUsedInOperatingActivities"],
    "capex": ["PaymentsToAcquirePropertyPlantAndEquipment"],
}


def ttm_facts(facts: pd.DataFrame) -> pd.DataFrame:
    """(cik, field, period_end, value, available_at) trailing-twelve-month values.

    A 12-month fact is used as is. A year-to-date fact of 3, 6 or 9 months is turned into TTM as
    YTD + last fiscal year − same YTD a year earlier, available when all three were. Only
    first-reported values are used (what the market saw first; Design 01 §4).
    """
    concept_field = {c: f for f, cs in FLOWS.items() for c in cs}
    rank = {c: i for cs in FLOWS.values() for i, c in enumerate(cs)}
    f = facts[
        facts["concept"].isin(list(concept_field))
        & facts["first_reported"]
        & facts["period_start"].notna()
        & (facts["unit"] == "USD")
    ].copy()
    f["concept"] = f["concept"].astype(str)
    days = (f["period_end"] - f["period_start"]).dt.days
    f["n"] = (days / 30.44).round().astype(int)
    f = f[f["n"].isin([3, 6, 9, 12])]
    f["em"] = f["period_end"].dt.to_period("M")
    f["field"] = f["concept"].map(concept_field)
    f["rank"] = f["concept"].map(rank)
    # One value per (cik, field, period end, length): the highest-priority tag.
    f = f.sort_values("rank").drop_duplicates(["cik", "field", "em", "n"])
    keep = ["cik", "field", "em", "n", "value", AVAILABLE_AT, "period_start"]
    f = f[keep]
    annual = f[f["n"] == 12]
    ytd = f[f["n"] < 12].sort_values("n").drop_duplicates(["cik", "field", "em"], keep="last")
    ytd = ytd.assign(
        fy_em=(ytd["period_start"] - pd.Timedelta(days=1)).dt.to_period("M"),
        prev_em=ytd["em"] - 12,
    )
    a = annual[["cik", "field", "em", "value", AVAILABLE_AT]]
    m = ytd.merge(
        a.rename(columns={"em": "fy_em", "value": "fy", AVAILABLE_AT: "fy_at"}),
        on=["cik", "field", "fy_em"],
    ).merge(
        f[["cik", "field", "em", "n", "value", AVAILABLE_AT]].rename(
            columns={"em": "prev_em", "value": "prev", AVAILABLE_AT: "prev_at"}
        ),
        on=["cik", "field", "prev_em", "n"],
    )
    m["value"] = m["value"] + m["fy"] - m["prev"]
    m[AVAILABLE_AT] = m[[AVAILABLE_AT, "fy_at", "prev_at"]].max(axis=1)
    out = pd.concat([a, m[a.columns]], ignore_index=True)
    out["period_end"] = out.pop("em").dt.to_timestamp(how="end").dt.normalize()
    return out.sort_values(AVAILABLE_AT).drop_duplicates(["cik", "field", "period_end"])


def shares_facts(facts: pd.DataFrame) -> pd.DataFrame:
    """(cik, period_end, value, available_at) cover-page shares outstanding."""
    s = facts[
        (facts["concept"] == "EntityCommonStockSharesOutstanding") & (facts["unit"] == "shares")
    ]
    s = s[["cik", "period_end", "value", AVAILABLE_AT]]
    # Several share classes are reported per date: sum them.
    return s.groupby(["cik", "period_end"], as_index=False).agg(
        value=("value", "sum"), **{AVAILABLE_AT: (AVAILABLE_AT, "max")}
    )


def latest_by_field(long: pd.DataFrame, t: pd.Timestamp) -> pd.DataFrame:
    """Latest period per (cik, field) known at ``t`` and no older than 15 months."""
    k = long[long[AVAILABLE_AT] <= t]
    k = k[k["period_end"] > (t - STALE).tz_localize(None)]
    return k.sort_values("period_end").groupby(["cik", "field"]).tail(1)


def fundamentals(ttm: pd.DataFrame, shares: pd.DataFrame, grid: pd.DatetimeIndex) -> pd.DataFrame:
    """Wide fundamentals per (decision_at, cik): ebit, da, interest, ocf, capex, shares and the
    latest availability among them."""
    sh = shares.assign(field="shares")
    long = pd.concat([ttm, sh], ignore_index=True)
    out = []
    for t in grid:
        k = latest_by_field(long, t)
        w = k.pivot_table(index="cik", columns="field", values="value", aggfunc="last")
        w["fund_available_at"] = k.groupby("cik")[AVAILABLE_AT].max()
        out.append(w.reset_index().assign(decision_at=t))
    return pd.concat(out, ignore_index=True)
