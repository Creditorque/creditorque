"""Fetch public data and build the point-in-time tables.

    uv run python -m common.run                # all steps, in order
    uv run python -m common.run --step fred    # one step: fred, edgar, universe, master, prices

EDGAR steps need ``SEC_USER_AGENT`` in ``.env``. Raw downloads are cached per day under
``data/raw/``; tables are written to ``data/pit/``; each run appends to ``data/fetch_log.jsonl``.
"""

from __future__ import annotations

import argparse

import pandas as pd

from common import store, universe, xbrl
from common.calendar import decision_times
from common.fetch import edgar, fred, prices
from common.pit import AVAILABLE_AT

UNIVERSE_START = "2010-01-01"
# Rating-bucket and market proxies for the plan C return model (ADR-0010).
PROXY_TICKERS = ["LQD", "HYG", "SPY", "IEF", "SHY"]


def _write(name: str, df: pd.DataFrame) -> None:
    """Write a table; warn when the row count moved more than 20 % since the last build."""
    path = store.table_path(name)
    if path.exists():
        before = len(store.read_table(name, [store.REQUIRED[name][0]]))
        if before and abs(len(df) - before) / before > 0.2:
            print(f"WARNING {name}: {before} -> {len(df)} rows (more than 20 % change)")
    store.write_table(name, df)
    print(f"{name}: {len(df):,} rows -> {path}")


def step_fred() -> None:
    _write("macro_series", fred.fetch_all())


def step_edgar() -> None:
    f = edgar.sec_fetcher()
    path = edgar.companyfacts_bulk(f)
    facts, stats = xbrl.from_zip(path)
    f.log(table="xbrl_facts", **stats)
    print(stats)
    _write("xbrl_facts", facts)


def step_universe() -> None:
    facts = store.read_table("xbrl_facts")
    end = facts[AVAILABLE_AT].max().tz_convert(None)
    uni, stats = universe.build(facts, decision_times(UNIVERSE_START, end))
    print(stats)
    _write("universe", uni)


def step_master() -> None:
    ciks = sorted(store.read_table("universe", ["cik"])["cik"].unique().tolist())
    f = edgar.sec_fetcher()
    master = edgar.security_master(f, ciks)
    f.log(table="security_master", ciks=len(ciks), with_ticker=int(master["ticker"].notna().sum()))
    _write("security_master", master)


def step_prices() -> None:
    uni = store.read_table("universe", ["cik", "decision_at"])
    master = store.read_table("security_master")
    tickers = sorted(set(master["ticker"].dropna()) | set(PROXY_TICKERS))
    px, missing = prices.fetch(tickers)
    _write("prices", px)
    # Coverage by exit status (Design 01 §10): exited = not in the latest universe.
    last = uni.groupby("cik")["decision_at"].max()
    exited = last < uni["decision_at"].max()
    priced = set(master.loc[master["ticker"].isin(set(px["ticker"])), "cik"])
    for label, ciks in (("still listed", last.index[~exited]), ("exited", last.index[exited])):
        print(f"price coverage, {label}: {pd.Index(ciks).isin(priced).mean():.0%} of {len(ciks)}")
    print(f"no price data: {len(missing)} tickers")


STEPS = {
    "fred": step_fred,
    "edgar": step_edgar,
    "universe": step_universe,
    "master": step_master,
    "prices": step_prices,
}


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--step", choices=STEPS)
    args = ap.parse_args(argv)
    for name in [args.step] if args.step else STEPS:
        STEPS[name]()


if __name__ == "__main__":
    main()
