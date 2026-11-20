"""Point-in-time credit universe: the N largest debt issuers at each month end.

At decision time ``t`` an issuer is eligible if it filed a 10-K or 10-Q in the previous 15
months and its latest reported total debt (as known at ``t``) is positive. Ranking uses that
debt, so membership changes over time and issuers that later stop filing stay in history until
they drop out. Exit reasons from Form 15 / 8-K items are not parsed yet (docs/backlog.md).
"""

from __future__ import annotations

import pandas as pd

from common.pit import AVAILABLE_AT, as_of
from common.xbrl import DEBT, DEBT_CURRENT, DEBT_NONCURRENT, DEBT_TOTAL, MIN_EVER_DEBT

N_ISSUERS = 500
STALE_AFTER = pd.DateOffset(months=15)


def debt_facts(facts: pd.DataFrame) -> pd.DataFrame:
    """USD balance-sheet debt facts (instants), sorted by availability."""
    d = facts[facts["concept"].isin(DEBT) & (facts["unit"] == "USD") & facts["period_start"].isna()]
    cols = ["cik", "concept", "period_end", "value", AVAILABLE_AT]
    return d[cols].assign(concept=d["concept"].astype(str)).sort_values(AVAILABLE_AT)


def _first(k: pd.DataFrame, tags: list[str]) -> pd.Series:
    """Per row, the value of the first tag in ``tags`` that is reported."""
    return k[tags].bfill(axis=1).iloc[:, 0]


def total_debt_as_of(debt: pd.DataFrame, t: pd.Timestamp) -> pd.DataFrame:
    """Total debt per issuer at its latest balance-sheet date with a complete total known at ``t``.

    The first reported total tag (``DEBT_TOTAL``, which includes the current portion); otherwise
    the first noncurrent tag plus the first current tag (0 if none) of the same date.
    Balance sheets older than 15 months at ``t`` are ignored.
    """
    known = as_of(debt, t).groupby(["cik", "concept", "period_end"]).tail(1)
    k = known.pivot_table(
        index=["cik", "period_end"], columns="concept", values="value", aggfunc="last"
    ).reindex(columns=DEBT)
    parts = _first(k, DEBT_NONCURRENT) + _first(k, DEBT_CURRENT).fillna(0.0)
    total = _first(k, DEBT_TOTAL).fillna(parts).dropna().reset_index(name="total_debt")
    fresh = total["period_end"] > (t - STALE_AFTER).tz_localize(None)
    return total[fresh].groupby("cik").tail(1).set_index("cik")[["total_debt", "period_end"]]


def build(facts: pd.DataFrame, decisions: pd.DatetimeIndex, n: int = N_ISSUERS):
    """Monthly membership table and a stats dict (months where the size cut could bind)."""
    debt = debt_facts(facts)
    filed = facts[["cik", AVAILABLE_AT]].drop_duplicates().sort_values(AVAILABLE_AT)
    out, short_months = [], []
    for t in decisions:
        last_filed = as_of(filed, t).groupby("cik")[AVAILABLE_AT].max()
        recent = last_filed[last_filed > t - STALE_AFTER]
        d = total_debt_as_of(debt, t)
        d = d[(d["total_debt"] > 0) & d.index.isin(recent.index)]
        top = d.nlargest(n, "total_debt")
        if len(top) < n or top["total_debt"].min() < MIN_EVER_DEBT:
            short_months.append(t)
        out.append(
            top.assign(
                decision_at=t,
                rank=range(1, len(top) + 1),
                last_filed_at=recent.reindex(top.index).array,
            )
            .rename_axis("cik")
            .reset_index()
        )
    uni = pd.concat(out, ignore_index=True)
    uni[AVAILABLE_AT] = uni["decision_at"]
    stats = {
        "months": len(decisions),
        "months_size_cut_may_bind": len(short_months),
        "first_short": str(short_months[0]) if short_months else None,
    }
    return uni, stats


def universe_as_of(universe: pd.DataFrame, t: pd.Timestamp) -> pd.DataFrame:
    """Members at the latest decision time at or before ``t``."""
    known = as_of(universe, t)
    return known[known["decision_at"] == known["decision_at"].max()]
