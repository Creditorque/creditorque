"""SEC EDGAR: the nightly company-facts bulk archive and per-company submissions indexes.

``SEC_USER_AGENT`` (name and contact, from ``.env``) is required by the SEC; the fetcher fails
fast without it. Rate: 8 requests/s, under the SEC's limit of 10.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from common.env import require
from common.fetch.http import Fetcher, FetchError

COMPANYFACTS_ZIP = "https://www.sec.gov/Archives/edgar/daily-index/xbrl/companyfacts.zip"
SUBMISSIONS = "https://data.sec.gov/submissions/CIK{:010d}.json"


def sec_fetcher() -> Fetcher:
    return Fetcher("edgar", require("SEC_USER_AGENT"), rate_per_s=8)


def companyfacts_bulk(f: Fetcher) -> Path:
    """Download the all-company XBRL facts archive (about 1.4 GB), one snapshot per day."""
    day = f.started.strftime("%Y%m%d")
    return f.get(COMPANYFACTS_ZIP, f"companyfacts/{day}.zip")


def security_master(f: Fetcher, ciks: list[int]) -> pd.DataFrame:
    """Name, SIC and current ticker per CIK. Tickers are as of retrieval, not point in time."""
    day = f.started.strftime("%Y%m%d")
    rows = []
    for cik in ciks:
        try:
            sub = json.loads(
                f.get(SUBMISSIONS.format(cik), f"submissions/{day}/{cik}.json").read_text()
            )
        except FetchError:
            continue
        tickers = sub.get("tickers") or [None]
        rows.append(
            {
                "cik": cik,
                "ticker": tickers[0],
                "name": sub.get("name"),
                "sic": int(sub["sic"]) if sub.get("sic") else None,
                "retrieved_at": f.started,
            }
        )
    return pd.DataFrame(rows)
