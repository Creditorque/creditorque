"""Daily equity and ETF prices from Yahoo's public chart endpoint, stored as dated snapshots.

``close`` is split-adjusted, ``adj_close`` also dividend-adjusted, both as of ``retrieved_at``:
a 2015 row is divided by splits (and dividends) that happened later, so their levels are not
point in time; use them for **ratios** (returns, momentum, volatility). ``close_raw`` is the price
as traded that day: ``close`` times every later split ratio, from the split events the endpoint
returns with the series. Later splits only undo an adjustment made after the fact, so the
result is the price printed on that date; use it for levels (market cap).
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
COLUMNS = [
    "ticker",
    "date",
    "close",
    "close_raw",
    "adj_close",
    "volume",
    "retrieved_at",
    AVAILABLE_AT,
]


def _later_splits(r: dict, dates: pd.Series) -> pd.Series:
    """Product of split ratios (numerator / denominator) with ex-date after each date."""
    factor = pd.Series(1.0, index=dates.index)
    for ev in (r.get("events") or {}).get("splits", {}).values():
        ex = pd.Timestamp(ev["date"], unit="s", tz="UTC").tz_convert(ET).normalize()
        ratio = ev["numerator"] / ev["denominator"]
        if ratio > 0:
            factor[dates < ex.tz_localize(None)] *= ratio
    return factor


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
    df["close_raw"] = df["close"] * _later_splits(r, df["date"])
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
