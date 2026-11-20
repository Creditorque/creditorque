"""OSBAP monthly bond panel -> ``bond_returns`` point-in-time table (ADR-0011).

One row per (cusip, month). ``date`` is the calendar month end; every price used for that row
(``dt_e``, ``sig_dt``) is on or before it, so ``available_at`` = next trading day 09:00 ET.

Two returns, and which one a backtest may use:
- ``ret_vw``: last trade of month t-1 (any of its last 5 sessions) to last trade of month t.
  Its start price can be *before* a month-end decision, so a backtest deciding at month end
  would earn days it could not trade. Kept for comparison with published studies only.
- ``ret_vw_bgn``: first trade of month t (first 5 sessions) to last trade of month t. It starts
  after the decision at the end of month t-1, so it is the implementable forward return.
Ratings in the public file are collapsed to investment grade (``ig`` True) or not.
The panel is a 2025 vintage: bond inclusion filters were applied by its authors with the
data then available, which is a known limit (Design 01 §13).
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from common.calendar import next_business_morning
from common.pit import AVAILABLE_AT

COLUMNS = {
    "cusip": "cusip",
    "issuer_cusip": "issuer_cusip",
    "date": "date",
    "ret_vw": "ret_vw",
    "ret_vw_bgn": "ret_vw_bgn",
    "rfret": "rfret",
    "tret": "tret",
    "ret_type": "ret_type",
    "spc_rat": "spc_rat",
    "ff17num": "ff17num",
    "cs": "cs",
    "ytm": "ytm",
    "md_dur": "md_dur",
    "tmat": "tmat",
    "sze": "sze",
    "144a": "is_144a",
}


def normalize(panel_path: Path) -> pd.DataFrame:
    df = pd.read_parquet(panel_path, columns=list(COLUMNS)).rename(columns=COLUMNS)
    df["date"] = pd.to_datetime(df["date"])
    df["ig"] = df.pop("spc_rat").map({1: True, 11: False}).astype("boolean")
    for c in ("cusip", "issuer_cusip"):
        df[c] = df[c].astype(str).str.upper()
    df["ret_type"] = df["ret_type"].astype("category")
    months = pd.Series(df["date"].unique())
    stamp = pd.Series(next_business_morning(months), index=months)
    df[AVAILABLE_AT] = df["date"].map(stamp)
    return df
