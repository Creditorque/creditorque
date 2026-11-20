"""The 30 p4 issuers, the pilot five and the replay event, by the rules of ADR-0013.

Every function here applies a rule fixed before the data was looked at; none takes a name.
"""

from __future__ import annotations

import pandas as pd

from common.store import read_table

SECTORS = {48: "communications", 13: "oil and gas extraction"}
SELECTION_MONTH = "2019-06"
PER_SECTOR = 15
PILOT_POSITIONS = (1, 7, 13, 19, 25)  # 1-based, of the 30 sorted by universe rank
EVENT_WINDOW = ("2019-07-01", "2021-06-30")
EVENT_ITEM = "1.03"  # 8-K Item 1.03: bankruptcy or receivership


def select_issuers(universe: pd.DataFrame, master: pd.DataFrame) -> pd.DataFrame:
    """Largest ``PER_SECTOR`` issuers by debt per sector at the selection month.

    An issuer whose total debt equals a larger same-sector issuer's is a subsidiary reporting its
    parent's consolidated debt, and is dropped.
    """
    u = universe[universe["decision_at"].dt.strftime("%Y-%m") == SELECTION_MONTH]
    u = u.merge(master[["cik", "name", "sic"]], on="cik", how="left")
    u["sector"] = (u["sic"] // 100).map(SECTORS)
    u = u.dropna(subset=["sector"]).sort_values("rank")
    u = u.drop_duplicates(["sector", "total_debt"], keep="first")
    out = u.groupby("sector", sort=False).head(PER_SECTOR).sort_values("rank")
    cols = ["cik", "name", "sector", "sic", "rank", "total_debt", "decision_at"]
    return out[cols].reset_index(drop=True)


def load_issuers() -> pd.DataFrame:
    return select_issuers(read_table("universe"), read_table("security_master"))


def pilot(issuers: pd.DataFrame) -> pd.DataFrame:
    return issuers.iloc[[p - 1 for p in PILOT_POSITIONS]].reset_index(drop=True)


def _has_item(items: pd.Series, item: str) -> pd.Series:
    return items.fillna("").str.split(",").apply(lambda xs: item in [x.strip() for x in xs])


def replay_event(issuers: pd.DataFrame, filings: pd.DataFrame) -> dict | None:
    """Earliest in-window 8-K with Item 1.03 among the issuers, and its control issuer."""
    lo, hi = (pd.Timestamp(d) for d in EVENT_WINDOW)
    f = filings[(filings["form"] == "8-K") & filings["filed"].between(lo, hi)]
    f = f[f["cik"].isin(issuers["cik"]) & _has_item(f["items"], EVENT_ITEM)]
    if f.empty:
        return None
    ev = f.sort_values(["available_at", "accn"]).iloc[0]
    me = issuers.set_index("cik").loc[ev["cik"]]
    bad = set(f["cik"])
    peers = issuers[(issuers["sector"] == me["sector"]) & ~issuers["cik"].isin(bad)].copy()
    peers["dist"] = (peers["rank"] - me["rank"]).abs()
    ctrl = peers.sort_values(["dist", "rank"]).iloc[0] if len(peers) else None
    return {
        "cik": int(ev["cik"]),
        "accn": ev["accn"],
        "filed": ev["filed"],
        "available_at": ev["available_at"],
        "control_cik": None if ctrl is None else int(ctrl["cik"]),
    }
