"""Normalize the SEC company-facts archive into the ``xbrl_facts`` point-in-time table.

``available_at`` is the end (23:59:59 ET) of the fact's ``filed`` date. The archive has filing
dates, not acceptance times; acceptance is never later than the end of the filing date, so this
is the conservative choice (ADR-0003). Each (cik, concept, unit, period) keeps every filing that
reported it; the earliest is ``first_reported``. A decision at ``t`` takes the latest row
available at ``t``, which is the value the market saw then.
"""

from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pandas as pd

from common.calendar import ET
from common.pit import AVAILABLE_AT

PERIODIC_FORMS = {"10-K", "10-Q", "10-K/A", "10-Q/A"}
# Debt tags in priority order. Filers use different tags for the same quantity (one large
# issuer tags only LongTermNotesPayable), so each part is a fallback list.
DEBT_TOTAL = [  # includes the current portion
    "LongTermDebt",
    "DebtAndCapitalLeaseObligations",
    "DebtLongtermAndShorttermCombinedAmount",
    "LongTermDebtAndCapitalLeaseObligationsIncludingCurrentMaturities",
]
DEBT_NONCURRENT = [
    "LongTermDebtNoncurrent",
    "LongTermDebtAndCapitalLeaseObligations",
    "LongTermNotesPayable",
    "LongTermNotesAndLoans",
    "UnsecuredLongTermDebt",
    "SeniorLongTermNotes",
]
DEBT_CURRENT = [
    "LongTermDebtCurrent",
    "DebtCurrent",
    "LongTermDebtAndCapitalLeaseObligationsCurrent",
    "NotesPayableCurrent",
]
DEBT = DEBT_TOTAL + DEBT_NONCURRENT + DEBT_CURRENT
CONCEPTS = {
    "us-gaap": DEBT
    + [
        "ShortTermBorrowings",
        "OperatingIncomeLoss",
        "DepreciationDepletionAndAmortization",
        "DepreciationAndAmortization",
        "InterestExpense",
        "InterestExpenseNonoperating",
        "NetCashProvidedByUsedInOperatingActivities",
        "PaymentsToAcquirePropertyPlantAndEquipment",
        "Assets",
        "StockholdersEquity",
        "CashAndCashEquivalentsAtCarryingValue",
        "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents",
        "LongTermDebtMaturitiesRepaymentsOfPrincipalInNextTwelveMonths",
        "LongTermDebtMaturitiesRepaymentsOfPrincipalInYearTwo",
    ],
    "dei": ["EntityCommonStockSharesOutstanding"],
}
# Issuers whose reported debt never reaches this level cannot rank in the top 500 by debt;
# dropping them keeps the table small. universe.build counts months where the cut could bind.
MIN_EVER_DEBT = 1e8
KEY = ["cik", "concept", "unit", "period_start", "period_end"]


def company_rows(doc: dict) -> list[tuple]:
    cik = int(doc.get("cik", 0))
    rows = []
    for taxonomy, concepts in CONCEPTS.items():
        facts = doc.get("facts", {}).get(taxonomy, {})
        for concept in concepts:
            for unit, items in facts.get(concept, {}).get("units", {}).items():
                for x in items:
                    if x.get("form") in PERIODIC_FORMS:
                        rows.append(
                            (
                                cik,
                                concept,
                                unit,
                                x.get("start"),
                                x["end"],
                                x["val"],
                                x["accn"],
                                x["form"],
                                x.get("fy"),
                                x.get("fp"),
                                x["filed"],
                            )
                        )
    return rows


def _has_debt(rows: list[tuple]) -> bool:
    return any(r[1] in DEBT and r[2] == "USD" and r[5] >= MIN_EVER_DEBT for r in rows)


def normalize(rows: list[tuple]) -> pd.DataFrame:
    cols = [
        "cik",
        "concept",
        "unit",
        "period_start",
        "period_end",
        "value",
        "accn",
        "form",
        "fy",
        "fp",
        "filed",
    ]
    df = pd.DataFrame(rows, columns=cols)
    for c in ("period_start", "period_end", "filed"):
        df[c] = pd.to_datetime(df[c])
    df["value"] = df["value"].astype(float)
    # A fact filed before its own period ended is a tagging error (e.g. a future maturity date);
    # dropped before first_reported is assigned.
    early = df["filed"] < df["period_end"]
    df = df[~early]
    df = df.drop_duplicates(KEY + ["accn"]).sort_values(KEY + ["filed", "accn"])
    df["first_reported"] = ~df.duplicated(KEY, keep="first")
    end_of_day = df["filed"] + pd.Timedelta(hours=23, minutes=59, seconds=59)
    df[AVAILABLE_AT] = pd.DatetimeIndex(end_of_day).tz_localize(ET).tz_convert("UTC")
    for c in ("concept", "unit", "form", "fp"):
        df[c] = df[c].astype("category")
    df["fy"] = df["fy"].astype("Int64")
    df = df.reset_index(drop=True)
    df.attrs["dropped_early"] = int(early.sum())
    return df


def from_zip(path: Path) -> tuple[pd.DataFrame, dict]:
    """All candidate issuers' facts from the bulk archive, plus counts for the fetch log."""
    rows, n_files, n_kept = [], 0, 0
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            n_files += 1
            company = company_rows(json.loads(z.read(name)))
            if _has_debt(company):
                n_kept += 1
                rows.extend(company)
    df = normalize(rows)
    stats = {
        "companies": n_files,
        "candidates": n_kept,
        "rows": len(df),
        "dropped_early": df.attrs["dropped_early"],
    }
    return df, stats
