"""FRED market series via the public CSV endpoint (no API key).

Only market series are fetched (not revised), so no ALFRED vintages are needed:
``available_at`` = next trading day 09:00 ET after the observation date (Design 00 §2).
ICE BofA index series on FRED carry only three years of history and restrict redistribution,
so they are not used (ADR-0010).
"""

from __future__ import annotations

import pandas as pd

from common.calendar import next_business_morning
from common.fetch.http import Fetcher
from common.pit import AVAILABLE_AT

URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={}"

SERIES = {
    "DTB3": "3-month Treasury bill, secondary market rate (%)",
    "DGS5": "5-year Treasury constant maturity (%)",
    "DGS10": "10-year Treasury constant maturity (%)",
    "DAAA": "Moody's seasoned Aaa corporate bond yield (%)",
    "DBAA": "Moody's seasoned Baa corporate bond yield (%)",
}


def parse(path, series_id: str) -> pd.DataFrame:
    raw = pd.read_csv(path)
    raw.columns = ["obs_date", "value"]
    df = raw.assign(value=pd.to_numeric(raw["value"], errors="coerce")).dropna()
    df["obs_date"] = pd.to_datetime(df["obs_date"])
    df["series_id"] = series_id
    df[AVAILABLE_AT] = next_business_morning(df["obs_date"])
    return df[["series_id", "obs_date", "value", AVAILABLE_AT]]


def fetch_all() -> pd.DataFrame:
    """One raw snapshot per series per retrieval day (raw files are never overwritten)."""
    f = Fetcher("fred", None, rate_per_s=2)
    day = f.started.strftime("%Y%m%d")
    frames = [parse(f.get(URL.format(s), f"{day}/{s}.csv"), s) for s in SERIES]
    f.log(series=list(SERIES))
    return pd.concat(frames, ignore_index=True)
