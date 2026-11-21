"""Inputs for p1: decision grid, sectors and point-in-time fundamentals from ``common`` tables.

Everything here is keyed by (decision_at, cik) and carries ``feature_available_at``, the latest
``available_at`` among the inputs used, so p2 can check that no feature came from the future.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from common import store
from common.fundamentals import (  # noqa: F401  (moved to common, ADR-0024)
    FLOWS,
    STALE,
    fundamentals,
    latest_by_field,
    shares_facts,
    ttm_facts,
)
from common.pit import AVAILABLE_AT

START = "2010-08-01"  # first month with 500 members (Design 01 §13)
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
