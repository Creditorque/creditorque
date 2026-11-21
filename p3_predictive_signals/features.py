"""Structured features per issuer-quarter, as of ``decision_at`` (ADR-0024, design 04 §4).

One function per feature group; ``panel`` joins them onto the label rows. Every group reads only
rows with ``available_at`` at or before the decision, and ``feature_available_at`` is the latest
such time over the inputs a row used, so ``common.pit.assert_no_look_ahead`` can check it.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from common import fundamentals as fd
from common.calendar import closes_at
from common.pit import AVAILABLE_AT, as_of, assert_no_look_ahead
from common.universe import debt_facts, total_debt_as_of

KEY = ["decision_at", "cik"]
LOOKBACK_3M = pd.Timedelta(days=91)
ISSUE_DAYS, HISTORY_DAYS = 365, 730
COST_CAP = 0.25  # an implied cost above 25 % is a tagging or scale error, not a coupon
# Guards against tagging and scale errors, not modelling choices: principal due within two
# years cannot exceed total debt, and cash beyond 10x debt says nothing more about refinancing.
MAT_CAP, CASH_CAP = 1.0, 10.0
INSTANTS = {
    "cash": [
        "CashAndCashEquivalentsAtCarryingValue",
        "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents",
    ],
    "due_1y": ["LongTermDebtMaturitiesRepaymentsOfPrincipalInNextTwelveMonths"],
    "due_2y": ["LongTermDebtMaturitiesRepaymentsOfPrincipalInYearTwo"],
}
FEATURES = [
    "log_debt", "implied_cost", "coupon_gap", "mat_12m", "mat_24m", "leverage", "coverage",
    "cash_debt", "ust10", "ust10_chg3m", "baa_spread", "baa_spread_chg3m",
    "issued_12m", "events_24m", "financial",
]  # fmt: skip
# eq_ret_3m is computed and stored but not a model input (ADR-0025): tickers are as of
# retrieval, so a missing return marks issuers that later stopped trading, which is look-ahead.
STORED = [*FEATURES, "eq_ret_3m"]


def debt(facts: pd.DataFrame, grid: pd.DatetimeIndex) -> pd.DataFrame:
    """Total debt as the universe defines it, with the time its balance sheet became known."""
    d = debt_facts(facts)
    out = []
    for t in grid:
        tot = total_debt_as_of(d, t).reset_index()
        seen = as_of(d, t).groupby(["cik", "period_end"])[AVAILABLE_AT].max().rename("debt_at")
        out.append(tot.merge(seen.reset_index(), on=["cik", "period_end"]).assign(decision_at=t))
    return pd.concat(out, ignore_index=True)[[*KEY, "total_debt", "debt_at"]]


def instants(facts: pd.DataFrame, grid: pd.DatetimeIndex) -> pd.DataFrame:
    """Cash and the next two years of scheduled principal: the latest balance-sheet value per
    field known at each decision from any 10-K or 10-Q (the latest filing of it), no older than
    15 months; the first listed tag wins a tie (ADR-0025)."""
    concept_field = {c: f for f, cs in INSTANTS.items() for c in cs}
    rank = {c: i for cs in INSTANTS.values() for i, c in enumerate(cs)}
    f = facts[facts["concept"].isin(list(concept_field)) & facts["period_start"].isna()]
    f = f[f["unit"] == "USD"].assign(concept=lambda x: x["concept"].astype(str))
    f = f.assign(field=f["concept"].map(concept_field), rank=f["concept"].map(rank))
    f = f[["cik", "field", "rank", "period_end", "value", AVAILABLE_AT]]
    out = []
    for t in grid:
        k = as_of(f, t)
        k = k[k["period_end"] > (t - fd.STALE).tz_localize(None)]
        # Latest period, then the preferred tag, then the latest filing of it.
        k = k.sort_values(["period_end", "rank", AVAILABLE_AT], ascending=[True, False, True])
        k = k.groupby(["cik", "field"]).tail(1)
        w = k.pivot_table(index="cik", columns="field", values="value", aggfunc="last")
        w["inst_at"] = k.groupby("cik")[AVAILABLE_AT].max()
        out.append(w.reset_index().assign(decision_at=t))
    return pd.concat(out, ignore_index=True).reindex(columns=[*KEY, *INSTANTS, "inst_at"])


def _as_of_series(s: pd.DataFrame, t: pd.Series) -> pd.DataFrame:
    """Latest value of a time series (obs_date, value, available_at) known at each time in t."""
    s = s.sort_values(AVAILABLE_AT)
    i = np.searchsorted(s[AVAILABLE_AT].to_numpy(), t.to_numpy(), side="right") - 1
    j = np.clip(i, 0, None)
    ok = pd.Series(i >= 0)
    return pd.DataFrame({
        "value": pd.Series(s["value"].to_numpy()[j]).where(ok),
        "at": pd.Series(s[AVAILABLE_AT].to_numpy()[j]).where(ok),
    })  # fmt: skip


def rates(macro: pd.DataFrame, grid: pd.DatetimeIndex) -> pd.DataFrame:
    """10-year Treasury and Baa − 10-year spread (both %), levels and 91-day changes."""
    t = pd.Series(grid)

    def series(sid, when):
        return _as_of_series(macro[macro["series_id"] == sid].dropna(subset=["value"]), when)

    now10, now_baa = series("DGS10", t), series("DBAA", t)
    ago10, ago_baa = series("DGS10", t - LOOKBACK_3M), series("DBAA", t - LOOKBACK_3M)
    spread, spread_ago = now_baa["value"] - now10["value"], ago_baa["value"] - ago10["value"]
    return pd.DataFrame({
        "decision_at": grid, "ust10": now10["value"],
        "ust10_chg3m": now10["value"] - ago10["value"],
        "baa": now_baa["value"], "baa_spread": spread, "baa_spread_chg3m": spread - spread_ago,
        "rates_at": pd.concat([now10["at"], now_baa["at"]], axis=1).max(axis=1),
    })  # fmt: skip


def equity(prices: pd.DataFrame, tickers: pd.Series, grid: pd.DatetimeIndex) -> pd.DataFrame:
    """3-month total return (adjusted close) to the last close known at each decision.
    ``tickers`` maps cik to ticker; issuers without one get no row."""
    px = prices[prices["ticker"].isin(set(tickers.dropna()))][["ticker", "date", "adj_close"]]
    px = px[px["adj_close"] > 0].assign(at=lambda x: closes_at(x["date"]))
    out = []
    for tk, g in px.groupby("ticker"):
        s = g.rename(columns={"adj_close": "value", "at": AVAILABLE_AT})
        now, ago = (
            _as_of_series(s, pd.Series(grid)),
            _as_of_series(s, pd.Series(grid - LOOKBACK_3M)),
        )
        out.append(pd.DataFrame({"decision_at": grid, "ticker": tk,
                                 "eq_ret_3m": now["value"] / ago["value"] - 1,
                                 "eq_at": now["at"]}))  # fmt: skip
    e = pd.concat(out, ignore_index=True)
    stale = e["eq_at"] < e["decision_at"] - pd.Timedelta(days=10)  # delisted or halted
    e.loc[stale, "eq_ret_3m"] = np.nan
    link = tickers.dropna().rename("ticker").rename_axis("cik").reset_index()
    return e.merge(link, on="ticker")[[*KEY, "eq_ret_3m", "eq_at"]]


def counts_before(rows: pd.DataFrame, keys: pd.DataFrame, days: int, name: str) -> pd.DataFrame:
    """Per (decision_at, cik) in ``keys``: rows of ``rows`` (cik, available_at) with available_at
    in (decision − days, decision]."""
    m = keys[KEY].merge(rows[["cik", AVAILABLE_AT]], on="cik")
    inside = (m[AVAILABLE_AT] <= m["decision_at"]) & (
        m[AVAILABLE_AT] > m["decision_at"] - pd.Timedelta(days=days)
    )
    n = m[inside].groupby(KEY).size().rename(name)
    return n.reset_index()


def ratios(p: pd.DataFrame) -> pd.DataFrame:
    """Balance-sheet and refinancing ratios from total_debt, interest, ebit, da, baa (%), cash,
    due_1y and due_2y. Missing inputs give missing ratios; zero or negative debt gives none."""
    p = p.copy()
    p[["leverage", "coverage"]] = fd.quality(p, p["total_debt"])[["leverage", "coverage"]]
    td = p["total_debt"].where(p["total_debt"] > 0)
    p["log_debt"] = np.log(td)
    p["implied_cost"] = (p["interest"] / td).clip(0, COST_CAP)
    p["coupon_gap"] = p["implied_cost"] - p["baa"] / 100
    p["mat_12m"] = (p["due_1y"] / td).clip(0, MAT_CAP)
    p["mat_24m"] = (p["mat_12m"] + p["due_2y"] / td).clip(0, MAT_CAP)
    p["cash_debt"] = (p["cash"] / td).clip(0, CASH_CAP)
    return p


def panel(labels, facts, macro, prices, master, index, events) -> pd.DataFrame:
    """Feature panel on the label rows: KEY, ``FEATURES``, ``feature_available_at``."""
    grid = pd.DatetimeIndex(sorted(labels["decision_at"].unique()))
    keys = labels[KEY].drop_duplicates()
    fund = fd.fundamentals(fd.ttm_facts(facts), fd.shares_facts(facts), grid)
    p = (
        keys.merge(debt(facts, grid), on=KEY, how="left")
        .merge(fund, on=KEY, how="left")
        .merge(instants(facts, grid), on=KEY, how="left")
        .merge(rates(macro, grid), on="decision_at", how="left")
        .merge(equity(prices, master.set_index("cik")["ticker"], grid), on=KEY, how="left")
    )
    p = ratios(p)
    issues = index[index["form"].isin(["424B2", "424B5"])]
    p = p.merge(counts_before(issues, keys, ISSUE_DAYS, "issues"), on=KEY, how="left")
    p = p.merge(counts_before(events, keys, HISTORY_DAYS, "events_24m"), on=KEY, how="left")
    p = p.fillna({"issues": 0, "events_24m": 0})
    p["issued_12m"] = (p["issues"] > 0) * 1.0
    p["financial"] = p["cik"].map(master.set_index("cik")["sic"]).between(6000, 6799) * 1.0
    at = ["debt_at", "fund_available_at", "inst_at", "rates_at", "eq_at"]
    p["feature_available_at"] = p[at].max(axis=1)
    out = p[[*KEY, *STORED, "feature_available_at"]].copy()
    if out.duplicated(KEY).any() or len(out) != len(keys):
        raise ValueError("feature panel is not one row per label row")
    assert_no_look_ahead(out, col="feature_available_at")
    return out
