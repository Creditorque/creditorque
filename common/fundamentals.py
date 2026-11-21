"""Point-in-time fundamentals from ``xbrl_facts``: trailing-twelve-month flows, cover-page
shares and the credit ratios of design 03 §5. Shared by p1 and p3 (moved from p1, ADR-0024).

Everything is keyed by (decision_at, cik); a value is used only if its ``available_at`` is at or
before the decision and its period ended no more than 15 months earlier.
"""

from __future__ import annotations

import pandas as pd

from common.pit import AVAILABLE_AT

STALE = pd.DateOffset(months=15)  # same freshness rule as the universe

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


def quality(fund: pd.DataFrame, debt: pd.Series) -> pd.DataFrame:
    """Leverage (debt / EBITDA), interest coverage (EBIT / interest, capped at 20) and free cash
    flow to debt. Negative EBITDA gets the worst leverage (50x) instead of a negative ratio,
    which would otherwise rank as the best; missing EBITDA stays missing."""
    ebitda = fund["ebit"] + fund["da"].fillna(0.0)
    lev = (debt / ebitda).where(ebitda > 0, 50.0).where(ebitda.notna()).clip(upper=50.0)
    cov = (fund["ebit"] / fund["interest"]).where(fund["interest"] > 0).clip(upper=20.0)
    fcf = (fund["ocf"] - fund["capex"].fillna(0.0)) / debt
    return pd.DataFrame({"leverage": lev, "coverage": cov, "fcf_debt": fcf})
