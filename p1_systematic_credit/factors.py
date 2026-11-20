"""Raw factor inputs per (decision_at, cik), each with the time it became available.

Two sources of market data, one per return plan (ADR-0010, ADR-0011):
- equity (plan C): market leverage, 12-month momentum, volatility, and the Merton hedge ratio
  that scales the plan C return;
- bonds (real returns): relative spread, spread change, duration, from the monthly bond panel.
Fundamentals (quality) come from ``data.fundamentals`` and are shared by both.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import norm

from common import store
from common.calendar import closes_at
from common.pit import AVAILABLE_AT

WINDOW = 252  # trading days for volatility and beta
MIN_OBS = 200
MARKET, IG_CREDIT, TREASURY = "SPY", "LQD", "IEF"


def quality(fund: pd.DataFrame, debt: pd.Series) -> pd.DataFrame:
    """Leverage (debt / EBITDA), interest coverage (EBIT / interest, capped at 20) and free cash
    flow to debt. Negative EBITDA gets the worst leverage (50x) instead of a negative ratio,
    which would otherwise rank as the best; missing EBITDA stays missing."""
    ebitda = fund["ebit"] + fund["da"].fillna(0.0)
    lev = (debt / ebitda).where(ebitda > 0, 50.0).where(ebitda.notna()).clip(upper=50.0)
    cov = (fund["ebit"] / fund["interest"]).where(fund["interest"] > 0).clip(upper=20.0)
    fcf = (fund["ocf"] - fund["capex"].fillna(0.0)) / debt
    return pd.DataFrame({"leverage": lev, "coverage": cov, "fcf_debt": fcf})


# ---- equity ----


def _prices(tickers: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    px = store.read_table("prices", ["ticker", "date", "adj_close", "close_raw"])
    px = px[px["ticker"].isin(tickers)]
    adj = px.pivot_table(index="date", columns="ticker", values="adj_close").sort_index()
    raw = px.pivot_table(index="date", columns="ticker", values="close_raw").sort_index()
    return adj, raw


def _last_close_index(dates: pd.DatetimeIndex, t: pd.DatetimeIndex) -> np.ndarray:
    """Index of the last trading date whose close is known at each decision time."""
    known = closes_at(pd.Series(dates)).to_numpy()
    return np.searchsorted(known, t.to_numpy(), side="right") - 1


def equity(grid: pd.DatetimeIndex, tickers: list[str]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Equity features per (decision_at, ticker) and plan C forward returns per
    (period_end, ticker).

    Features: momentum with and without skipping the latest month, 12-month daily volatility,
    beta to the market, as-traded price. Forward return: from the close of the first trading
    day after each decision (the fill) to the next fill, using the last price before the next
    fill if the stock stops trading in between (Design 03 §6.5–6.6).
    """
    adj, raw = _prices(sorted(set(tickers) | {MARKET, IG_CREDIT, TREASURY}))
    adj = adj[adj[MARKET].notna()]  # NYSE trading days
    raw = raw.reindex(adj.index)
    dates = adj.index
    i_t = _last_close_index(dates, grid)
    logret = np.log(adj).diff()
    vol = logret.rolling(WINDOW, min_periods=MIN_OBS).std() * np.sqrt(252)
    m = logret[MARKET]
    beta = (
        logret.rolling(WINDOW, min_periods=MIN_OBS)
        .cov(m)
        .div(m.rolling(WINDOW, min_periods=MIN_OBS).var(), axis=0)
    )

    def px_months_ago(k: int) -> pd.DataFrame:  # from the full price history, not the grid
        return adj.iloc[_last_close_index(dates, grid - pd.DateOffset(months=k))].set_axis(grid)

    feats = {
        "mom_12_1": px_months_ago(1) / px_months_ago(12) - 1,
        "mom_12_0": px_months_ago(0) / px_months_ago(12) - 1,
        "eq_vol": vol.iloc[i_t].set_axis(grid),
        "eq_beta": beta.iloc[i_t].set_axis(grid),
        "price_raw": raw.iloc[i_t].set_axis(grid),
    }
    f = pd.concat({k: v.stack() for k, v in feats.items()}, axis=1)
    f.index.names = ["decision_at", "ticker"]
    f = f.reset_index()
    f["eq_available_at"] = f["decision_at"].map(
        dict(zip(grid, closes_at(pd.Series(dates[i_t])), strict=True))
    )

    # Fill at the first close after each decision; hold to the next fill.
    fill = np.minimum(i_t + 1, len(dates) - 1)
    held = adj.ffill()
    start = adj.iloc[fill].to_numpy()
    end = held.iloc[fill].to_numpy()
    ret = pd.DataFrame(end[1:] / start[:-1] - 1, index=grid[1:], columns=adj.columns)
    fwd = ret.stack().rename("eq_ret").reset_index()
    fwd.columns = ["period_end", "ticker", "eq_ret"]
    return f, fwd


def merton(equity_value, debt, vol, rf) -> tuple[pd.Series, pd.Series]:
    """Naive Merton (Bharath–Shumway): distance to default and the debt-to-equity hedge ratio.

    Debt volatility 0.05 + 0.25 × equity volatility; one-year horizon; drift = risk-free rate.
    The hedge ratio is the % move in debt value per 1 % move in equity value,
    (E / D) × (1 − Δ) / Δ with Δ = N(d1), capped to [0, 1].
    """
    v = equity_value + debt
    sv = equity_value / v * vol + debt / v * (0.05 + 0.25 * vol)
    dd = (np.log(v / debt) + (rf - 0.5 * sv**2)) / sv
    delta = pd.Series(norm.cdf(dd + sv), index=dd.index)
    h = (equity_value / debt) * (1 - delta) / delta.clip(lower=1e-6)
    return dd, h.clip(0.0, 1.0)


def bucket_return(fwd: pd.DataFrame) -> pd.Series:
    """Investment-grade credit excess return per period: credit ETF minus Treasury ETF."""
    w = fwd.pivot_table(index="period_end", columns="ticker", values="eq_ret")
    return (w[IG_CREDIT] - w[TREASURY]).rename("bucket_ret")


# ---- bonds ----


def bond_issuer_months(link: pd.DataFrame) -> pd.DataFrame:
    """Issuer-month bond characteristics and returns (amount-outstanding weighted).

    rel_spread: bond credit spread minus the median spread of all panel bonds in the same month,
    rating class (IG / HY) and maturity bucket (<5, 5–10, >10 years), then weighted per issuer.
    ret: excess return over duration-matched Treasuries of the month-begin return, weighted by
    the previous month's amount outstanding (known when the position is taken).
    """
    cols = ["cusip", "issuer_cusip", "date", "ret_vw_bgn", "tret", "cs", "md_dur", "tmat"]
    b = store.read_table("bond_returns", [*cols, "sze", "ig", AVAILABLE_AT])
    mat = pd.cut(b["tmat"], [-np.inf, 5, 10, np.inf], labels=False)
    peer = b.groupby([b["date"], b["ig"].fillna(False), mat])["cs"].transform("median")
    b["rel_spread"] = b["cs"] - peer
    b = b.merge(link[["issuer_cusip", "cik"]], on="issuer_cusip")
    b = b.sort_values(["cusip", "date"])
    prev = b.groupby("cusip")[["date", "sze"]].shift(1)
    month = b["date"].dt.year * 12 + b["date"].dt.month
    contiguous = month - prev["date"].dt.year * 12 - prev["date"].dt.month == 1
    b["w_prev"] = prev["sze"].where(contiguous)
    b["xret"] = b["ret_vw_bgn"] - b["tret"]

    def wavg(df, val, wcol):
        ok = df[val].notna() & df[wcol].notna() & (df[wcol] > 0)
        num = (df[val] * df[wcol]).where(ok).groupby([df["cik"], df["date"]]).sum(min_count=1)
        den = df[wcol].where(ok).groupby([df["cik"], df["date"]]).sum(min_count=1)
        return num / den

    out = pd.DataFrame(
        {
            "spread": wavg(b, "cs", "sze"),
            "rel_spread": wavg(b, "rel_spread", "sze"),
            "duration": wavg(b, "md_dur", "sze"),
            "ret": wavg(b, "xret", "w_prev"),
            "ig_share": wavg(b.assign(igf=b["ig"].astype(float)), "igf", "sze"),
            AVAILABLE_AT: b.groupby(["cik", "date"])[AVAILABLE_AT].max(),
        }
    ).reset_index()
    return out


def bond_features(issuer_months: pd.DataFrame, grid: pd.DatetimeIndex) -> pd.DataFrame:
    """Per (decision_at, cik): latest known month's spread, relative spread and duration, and
    spread changes over 6 months, with and without skipping the latest month. A month is used
    only if it is known at the decision and at most 3 months old."""
    im = issuer_months.copy()
    im["m"] = im["date"].dt.to_period("M")
    spread = im.set_index(["m", "cik"])["spread"]
    out = []
    for t in grid:
        k = im[im[AVAILABLE_AT] <= t]
        if k.empty:
            continue
        last = k.sort_values("m").groupby("cik").tail(1)
        tm = t.tz_convert(None).to_period("M")
        last = last[last["m"] >= tm - 3].set_index("cik")
        m0 = last["m"]

        def at(lag, m0=m0):
            idx = pd.MultiIndex.from_arrays([m0.to_numpy() - lag, m0.index])
            return pd.Series(spread.reindex(idx).to_numpy(), index=m0.index)

        last["dspread_6_0"] = last["spread"] - at(6)
        last["dspread_7_1"] = at(1) - at(7)
        out.append(
            last[["rel_spread", "duration", "ig_share", "dspread_6_0", "dspread_7_1", AVAILABLE_AT]]
            .rename(columns={AVAILABLE_AT: "bond_available_at"})
            .reset_index()
            .assign(decision_at=t)
        )
    return pd.concat(out, ignore_index=True)


def bond_forward(issuer_months: pd.DataFrame, grid: pd.DatetimeIndex) -> pd.DataFrame:
    """(period_end, cik, ret): the bond month after each decision's month, labelled with the
    next decision time so p2's one-period execution check lines up."""
    month_to_t = {t.tz_convert(None).to_period("M"): t for t in grid}
    im = issuer_months.dropna(subset=["ret"])
    pe = im["date"].dt.to_period("M").map(month_to_t)
    return pd.DataFrame({"period_end": pe, "cik": im["cik"], "ret": im["ret"]}).dropna()
