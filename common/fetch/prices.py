"""Daily equity and ETF prices from Yahoo's public chart endpoint, stored as dated snapshots.

``close`` is split-adjusted, ``adj_close`` also dividend-adjusted, both as of ``retrieved_at``:
a 2015 row is divided by splits (and dividends) that happened later. ``available_at`` = trading
date 16:00 ET is therefore correct only for **ratios** of ``adj_close`` (returns, momentum,
volatility). Price *levels* (market cap, price floors) are not point in time: use them only with
``retrieved_at`` in mind, or rebuild unadjusted prices from split history (docs/backlog.md).
Delisted tickers are usually missing at this source (Design 01 §10: coverage is reported).
"""

from __future__ import annotations

import json

import pandas as pd

from common.calendar import ET, closes_at
from common.fetch.http import Fetcher, FetchError
from common.pit import AVAILABLE_AT

URL = (
    "https://query1.finance.yahoo.com/v8/finance/chart/{t}"
    "?period1={p1}&period2={p2}&interval=1d&events=div%7Csplit"
)
GENERIC_UA = "credit-lab-research/0.1"
START = pd.Timestamp("2005-01-01", tz="UTC")
COLUMNS = ["ticker", "date", "close", "adj_close", "volume", "retrieved_at", AVAILABLE_AT]


def parse(path, ticker: str, retrieved_at: pd.Timestamp) -> pd.DataFrame:
    res = json.loads(path.read_text())["chart"]["result"]
    if not res or "timestamp" not in res[0]:
        return pd.DataFrame(columns=COLUMNS)
    r = res[0]
    quote = r["indicators"]["quote"][0]
    dates = pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert(ET).normalize()
    df = pd.DataFrame(
        {
            "ticker": ticker,
            "date": dates.tz_localize(None),
            "close": quote["close"],
            "adj_close": r["indicators"]["adjclose"][0]["adjclose"],
            "volume": quote["volume"],
        }
    ).dropna(subset=["close", "adj_close"])
    df["retrieved_at"] = retrieved_at
    df[AVAILABLE_AT] = closes_at(df["date"])
    return df[COLUMNS]


def fetch(tickers: list[str]) -> tuple[pd.DataFrame, list[str]]:
    """Fetch daily history for ``tickers``; return (prices, tickers with no data)."""
    f = Fetcher("prices", GENERIC_UA, rate_per_s=2)
    day = f.started.strftime("%Y%m%d")
    p1, p2 = int(START.timestamp()), int(f.started.normalize().timestamp())
    frames, missing = [], []
    for t in tickers:
        try:
            path = f.get(URL.format(t=t, p1=p1, p2=p2), f"{day}/{t}.json")
            df = parse(path, t, f.started)
        except (FetchError, KeyError, ValueError):
            df = pd.DataFrame()
        if len(df):
            frames.append(df)
        else:
            missing.append(t)
    f.log(tickers=len(tickers), missing=len(missing))
    prices = pd.concat(frames, ignore_index=True) if frames else pd.DataFrame(columns=COLUMNS)
    return prices, missing
