"""Link 6-digit issuer CUSIPs (bond panel) to SEC CIKs by issuer name.

Names come from SEC Form 13F data sets (issuer CUSIP -> names it was reported under) and from
each CIK's submissions index (current and former names). Both sides are normalized the same way;
an issuer CUSIP is assigned to a CIK only when at least 80 % of all 13F reports for that CUSIP
carry a name matching that CIK, and that CIK is the only one matched; otherwise it is dropped
rather than guessed.
Subsidiaries without listed stock (utility operating companies, finance arms) rarely appear in
13F filings, so they mostly stay unmatched; the match rate is reported.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

import pandas as pd

MIN_SHARE = 0.8
# Former names dropped before the first 13F data set (Q4 2013) cannot be the name in any report
# used here; matching them linked CUSIPs to an unrelated company of the same old name (audit).
NAME_IN_USE_SINCE = "2013-01-01"
DESCRIPTORS = {
    "COM",
    "COMMON",
    "ORD",
    "ORDINARY",
    "CMN",
    "STK",
    "STOCK",
    "SHS",
    "SHARES",
    "CL",
    "CLASS",
    "NPV",
    "PAR",
    "W",
    "WI",
    "WHEN",
    "CD",
    "ADR",
    "SPONSORED",
}
SUFFIXES = {
    "INC",
    "INCORPORATED",
    "CORP",
    "CORPORATION",
    "CO",
    "COMPANY",
    "COS",
    "LTD",
    "LIMITED",
    "LLC",
    "LP",
    "PLC",
    "THE",
    "NEW",
    "HOLDINGS",
    "HLDGS",
    "HLDG",
    "GROUP",
    "GRP",
    "SA",
    "NV",
    "AG",
    "CL",
    "COM",
    "CLASS",
    "A",
    "B",
    "SHS",
    "DEL",
    "DE",
    "MD",
    "NY",
    "NJ",
    "PA",
    "TX",
    "VA",
    "OH",
    "OR",
    "WA",
    "MN",
    "MI",
    "IL",
    "IN",
    "FL",
    "GA",
    "MA",
    "CT",
    "TN",
    "MO",
    "LA",
}
ABBREV = {
    "INTL": "INTERNATIONAL",
    "MGMT": "MANAGEMENT",
    "SVCS": "SERVICES",
    "TECH": "TECHNOLOGIES",
    "TECHNOLOGY": "TECHNOLOGIES",
    "COMMUNICATION": "COMMUNICATIONS",
    "FINL": "FINANCIAL",
    "PPTYS": "PROPERTIES",
    "RES": "RESOURCES",
    "ENTMT": "ENTERTAINMENT",
    "AMER": "AMERICA",
    "SYS": "SYSTEMS",
    "PWR": "POWER",
    "PETE": "PETROLEUM",
}


def norm(name: str) -> str:
    s = re.sub(r"/[A-Z]{2,3}/?", " ", str(name).upper()).replace("&", " AND ")
    tokens = [ABBREV.get(t, t) for t in re.sub(r"[^A-Z0-9 ]", " ", s).split()]
    # 13F filers append the share description ("COMMON STOCK USD0.05", "ORD", "CL A"): cut there.
    for i, t in enumerate(tokens[1:], start=1):
        capital_stock = t == "CAPITAL" and tokens[i + 1 : i + 2] == ["STOCK"]
        if t in DESCRIPTORS or capital_stock or re.fullmatch(r"USD\d*", t):
            tokens = tokens[:i]
            break
    while tokens and tokens[-1] in SUFFIXES:
        tokens.pop()
    return " ".join(t for t in tokens if t not in {"THE"})


def cik_names(submissions_dir: Path) -> pd.DataFrame:
    """(cik, name): current names and former names still in use on or after NAME_IN_USE_SINCE."""
    rows = []
    for p in submissions_dir.glob("*.json"):
        sub = json.loads(p.read_text())
        cik = int(p.stem)
        former = [
            f.get("name")
            for f in sub.get("formerNames") or []
            if (f.get("to") or "9999")[:10] >= NAME_IN_USE_SINCE
        ]
        rows += [(cik, n) for n in [sub.get("name"), *former] if n]
    return pd.DataFrame(rows, columns=["cik", "name"])


def build(issuer_names: pd.DataFrame, ciks: pd.DataFrame, wanted: set[str]) -> pd.DataFrame:
    """Map issuer CUSIPs in ``wanted`` to CIKs by a report-weighted vote over names."""
    iss = issuer_names[issuer_names["issuer_cusip"].isin(wanted)].copy()
    iss["key"] = iss["name"].map(norm)
    ck = ciks.assign(key=ciks["name"].map(norm))
    ck = ck[ck["key"].str.len() >= 3]
    m = iss.merge(ck, on="key", suffixes=("_13f", "_sec")).drop_duplicates(
        ["issuer_cusip", "name_13f", "cik"]
    )
    # 13F filers sometimes type the wrong issuer name next to a CUSIP, so a CUSIP can match a
    # few stray CIKs. Weight each CIK by the number of reports behind its names and divide by ALL
    # reports for the CUSIP, matched or not: a subsidiary reported under its own unmatched name
    # must not go to a parent named in a few stray reports. Keep the winner only with MIN_SHARE.
    total = iss.groupby("issuer_cusip")["n"].sum()
    votes = m.groupby(["issuer_cusip", "cik"]).agg(n=("n", "sum"), matched_name=("key", "first"))
    votes["share"] = votes["n"] / total.reindex(votes.index.get_level_values(0)).to_numpy()
    win = votes[votes["share"] >= MIN_SHARE].reset_index()
    # Two CIKs sharing one CUSIP's name (an old and a new company, or a spun-off namesake) cannot
    # be told apart by name; in the audit one of the two was wrong each time, so drop both.
    win = win[~win["issuer_cusip"].duplicated(keep=False)]
    return win[["cik", "issuer_cusip", "matched_name", "share"]]
