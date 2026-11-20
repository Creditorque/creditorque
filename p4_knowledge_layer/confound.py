"""Check of the pilot-issuer confound in the replay (Design 05 §7.1); no LLM call.

The extraction prompt was tuned on the pilot five, which include the event issuer, but not the
control. If that made extraction better on the event issuer, E2 (control has fewer alerts) could
come from extraction quality instead of the issuer. Two checks:

1. Yield: facts per document of pilot and non-pilot issuers.
2. Recall proxy for the falsifier that fired: per issuer, sentences in the extracted sections that
   mention an amendment or waiver of a credit agreement, facility, indenture or covenant, and how
   many of them state a date inside the replay window. An issuer with in-window amendment
   sentences but no extracted ``covenant_amendment`` fact is a likely extraction miss.

A keyword proxy over-counts (a sentence can retell an old amendment) and under-counts (an
amendment described without these words), and it splits at every full stop, so a figure like
"1.5" can cut a sentence and drop its date (the dated count is biased low). It bounds a miss,
it does not measure recall.
"""

from __future__ import annotations

import calendar
import re

import pandas as pd

_K = r"(?:credit agreement|credit facility|revolving|term loan|indenture|covenant)s?"
_A = r"(?:amend\w*|waiver)"
AMEND = re.compile(
    rf"[^.]{{0,300}}\b{_A}\b[^.]{{0,300}}\b{_K}\b[^.]{{0,300}}\."
    rf"|[^.]{{0,300}}\b{_K}\b[^.]{{0,300}}\b{_A}\b[^.]{{0,300}}\.",
    re.I,
)
_MONTHS = "|".join(calendar.month_name[1:])
DATE = re.compile(rf"\b(?:{_MONTHS}) \d{{1,2}}, (?:19|20)\d\d\b")


def amendment_sentences(text: str) -> list[str]:
    return [" ".join(m.group(0).split()) for m in AMEND.finditer(text)]


def dated_between(sentence: str, lo: pd.Timestamp, hi: pd.Timestamp) -> bool:
    """True if the sentence states a calendar date in [lo, hi)."""
    return any(lo <= pd.Timestamp(d) < hi for d in DATE.findall(sentence))


def scan(sections_by_issuer: dict[int, list[str]], facts: pd.DataFrame, lo, hi) -> pd.DataFrame:
    """Per issuer: amendment sentences (all, and dated in [lo, hi)) in the extracted sections,
    against extracted ``covenant_amendment`` facts. ``facts`` is resolved (has ``issuer``)."""
    ca = facts[facts["predicate"] == "event:covenant_amendment"]
    rows = []
    for cik, texts in sections_by_issuer.items():
        sents = {s for t in texts for s in amendment_sentences(t)}  # a retold sentence once
        rows.append({
            "cik": cik,
            "amend_sentences": len(sents),
            "amend_sentences_in_window": sum(dated_between(s, lo, hi) for s in sents),
            "covenant_amendment_facts": int((ca["issuer"] == cik).sum()),
        })  # fmt: skip
    return pd.DataFrame(rows)


def yield_by_group(facts: pd.DataFrame, pilot_ciks) -> pd.DataFrame:
    """Median facts, documents and facts per document, pilot against non-pilot issuers."""
    g = facts.groupby("issuer").agg(facts=("fact_id", "size"), docs=("doc_id", "nunique"))
    g["facts_per_doc"] = g["facts"] / g["docs"]
    g["group"] = ["pilot" if c in set(pilot_ciks) else "other" for c in g.index]
    out = g.groupby("group").agg(issuers=("facts", "size"), facts=("facts", "median"),
                                 docs=("docs", "median"),
                                 facts_per_doc=("facts_per_doc", "median"))  # fmt: skip
    return out.round(2).reset_index()
