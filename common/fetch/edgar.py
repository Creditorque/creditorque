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


def company_names(f: Fetcher, cik: int) -> tuple[list[str], list[str]]:
    """Current and former registrant names, and current tickers, from the submissions index."""
    day = f.started.strftime("%Y%m%d")
    sub = json.loads(f.get(SUBMISSIONS.format(cik), f"submissions/{day}/{cik}.json").read_text())
    names = [sub.get("name") or ""] + [x["name"] for x in sub.get("formerNames") or []]
    return [n for n in names if n], list(sub.get("tickers") or [])


FILING_COLS = ["accessionNumber", "filingDate", "reportDate", "form", "items", "primaryDocument"]
ARCHIVE = "https://www.sec.gov/Archives/edgar/data/{cik}/{accn}/{doc}"


def filing_index(f: Fetcher, cik: int, since: str | None = None) -> pd.DataFrame:
    """All filings of one CIK from its submissions index, older pages fetched when needed.

    ``available_at`` is the end (23:59:59 ET) of the filing date, as for XBRL facts: the index's
    acceptance time carries a "Z" but is Eastern time, so the end of day is the safe reading.
    ``since`` (YYYY-MM-DD) skips older pages whose filings all end before it.
    """
    from common.calendar import ET
    from common.pit import AVAILABLE_AT

    day = f.started.strftime("%Y%m%d")
    sub = json.loads(f.get(SUBMISSIONS.format(cik), f"submissions/{day}/{cik}.json").read_text())
    pages = [sub["filings"]["recent"]]
    for page in sub["filings"].get("files", []):
        if since and page["filingTo"] < since:
            continue
        url = f"https://data.sec.gov/submissions/{page['name']}"
        pages.append(json.loads(f.get(url, f"submissions/{day}/{page['name']}").read_text()))
    df = pd.concat([pd.DataFrame({c: p[c] for c in FILING_COLS}) for p in pages])
    df.columns = ["accn", "filed", "report_date", "form", "items", "primary_doc"]
    df.insert(0, "cik", cik)
    df["filed"] = pd.to_datetime(df["filed"])
    end_of_day = df["filed"] + pd.Timedelta(hours=23, minutes=59, seconds=59)
    df[AVAILABLE_AT] = pd.DatetimeIndex(end_of_day).tz_localize(ET).tz_convert("UTC")
    return df.drop_duplicates("accn").sort_values("filed").reset_index(drop=True)


def filing_document(f: Fetcher, cik: int, accn: str, doc: str) -> Path:
    """Download one filing document (cached under ``data/raw/edgar/filings/``)."""
    nodash = accn.replace("-", "")
    url = ARCHIVE.format(cik=cik, accn=nodash, doc=doc)
    return f.get(url, f"filings/{cik}/{nodash}/{doc}")


def filing_exhibits(f: Fetcher, cik: int, accn: str) -> dict[str, str]:
    """Document type -> file name for one filing, from its EDGAR index page."""
    import re

    nodash = accn.replace("-", "")
    url = ARCHIVE.format(cik=cik, accn=nodash, doc=f"{accn}-index.htm")
    page = f.get(url, f"filings/{cik}/{nodash}/index.htm").read_text(errors="ignore")
    out = {}
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S):
        cells = [
            re.sub(r"<[^>]+>", "", c).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)
        ]
        if len(cells) >= 4 and cells[2]:
            out.setdefault(cells[3], cells[2].split()[0])
    return out
