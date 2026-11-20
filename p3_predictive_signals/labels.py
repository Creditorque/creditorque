"""Event labels for p3 (ADR-0021): redemptions, calls and tenders of debt announced by 8-K.

1. ``search``: EDGAR full-text search for each phrase in ``PHRASES``, form 8-K, one query per
   calendar quarter (paged by 100), split into months if a quarter reaches the hit cap. A hit
   names one document of one filing.
2. ``candidates`` (ADR-0022): hits of original 8-Ks whose CIK is ever in the universe, in the
   8-K body or an EX-99 exhibit (a contract exhibit states redemption terms, it does not
   announce one); one document per filing (``pick_doc``), one row per filing and CIK.
3. ``rule``: a redemption-notice phrase with notes, bonds or debentures and no "preferred"
   within ``WINDOW`` characters either side, in an 8-K listing neither Item 1.01 nor 2.03 (a
   new issue describes its own redemption terms in the same words), is an event by rule.
4. ``prefilter`` (ADR-0022): a candidate that is not a rule event goes to the LLM only if a
   search phrase has notes, bonds or debentures within ``WINDOW`` characters; the rest are
   non-events by filter. ``classify``: one LLM call per such filing; an answer whose quote is
   not in the text is dropped and counted.
5. ``build_labels``: issuer-quarter rows, ``decision_at`` 45 days after quarter end at 21:00
   UTC, issuers in the universe at the latest month-end decision on or before it; label 1 if an
   event's ``available_at`` is in ``(decision_at, decision_at + HORIZON]``.
"""

from __future__ import annotations

import json
import re
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote as urlquote

import pandas as pd

from common import llm
from common.fetch.edgar import filing_document
from common.fetch.http import Fetcher
from common.pit import AVAILABLE_AT
from common.text import html_to_text
from p3_predictive_signals.prompts import redemption_event as P

PHRASES = (
    "notice of redemption",
    "redemption notice",
    "notice of full redemption",
    "notice of partial redemption",
    "conditional notice of redemption",
    "called for redemption",
    "redeem all",
    "will redeem",
    "tender offer",
)
STRONG = PHRASES[:1] + PHRASES[2:6]  # the phrases ``NOTICE`` matches
START = "2009-04-01"  # 24 months of event history before the first rows (2011Q1)
FTS = (
    "https://efts.sec.gov/LATEST/search-index?q={q}&forms=8-K"
    "&dateRange=custom&startdt={start}&enddt={end}&from={offset}"
)
PAGE = 100
FTS_CAP = 10_000  # the search returns at most this many hits per query
NEW_ISSUE_ITEMS = ("1.01", "2.03")
WINDOW = 300
NOTICE = re.compile(
    r"notice of (?:full |partial |conditional )?redemption|called for redemption", re.I
)
DEBT = re.compile(r"\b(?:notes|bonds|debentures)\b", re.I)
PREFERRED = re.compile(r"preferred", re.I)
DECISION_LAG = pd.Timedelta(days=45, hours=21)  # after 00:00 UTC of the quarter's last day
HORIZON = pd.Timedelta(days=182)
LLM_CHARS = 6_000  # text sent per call: windows around phrase matches, then the start
MAX_QUOTE_WORDS = 40


def quarters(start: str, end: pd.Timestamp) -> list[tuple[str, str]]:
    """Calendar quarters (first day, last day) from ``start`` through the quarter of ``end``."""
    q = pd.period_range(pd.Timestamp(start), end, freq="Q")
    return [(p.start_time.strftime("%Y-%m-%d"), p.end_time.strftime("%Y-%m-%d")) for p in q]


class CapReached(RuntimeError):
    pass


def search_quarter(f: Fetcher, phrase: str, start: str, end: str) -> list[dict]:
    """All hits of a phrase in one quarter; split into months if the quarter reaches the cap."""
    try:
        return search(f, phrase, start, end)
    except CapReached:
        months = pd.period_range(pd.Timestamp(start), pd.Timestamp(end), freq="M")
        return [h for m in months for h in search(f, phrase, m.start_time.strftime("%Y-%m-%d"),
                                                  m.end_time.strftime("%Y-%m-%d"))]  # fmt: skip


def search(f: Fetcher, phrase: str, start: str, end: str) -> list[dict]:
    """All hits of one quoted phrase in 8-Ks filed between ``start`` and ``end``."""
    q = urlquote(f'"{phrase}"')
    hits, offset, total = [], 0, None
    while total is None or offset < total:
        url = FTS.format(q=q, start=start, end=end, offset=offset)
        key = f"efts/{phrase.replace(' ', '_')}/{start}_{end}_{offset}.json"
        d = json.loads(f.get(url, key).read_text())["hits"]
        total = d["total"]["value"]
        if total >= FTS_CAP:
            raise CapReached(f"{phrase} {start}..{end}: {total} hits reach the search cap")
        page = d["hits"]
        if not page:
            break
        for h in page:
            s = h["_source"]
            hits.append({
                "accn": s["adsh"], "doc": h["_id"].split(":", 1)[1], "form": s["form"],
                "file_type": s.get("file_type"), "filed": s["file_date"],
                "ciks": [int(c) for c in s["ciks"]], "items": ",".join(s.get("items") or []),
                "phrase": phrase,
            })  # fmt: skip
        offset += PAGE
    return hits


def notice_doc(file_type: pd.Series) -> pd.Series:
    """The 8-K body or an EX-99 exhibit (press release, notice); not a contract exhibit."""
    ft = file_type.fillna("")
    return (ft == "8-K") | ft.str.startswith("EX-99")


def pick_doc(h: pd.DataFrame) -> pd.Series:
    """One document per filing: a strong-phrase match first, then most distinct phrases, then an
    EX-99 exhibit over the body, then the name (so the choice is deterministic)."""
    d = h.groupby(["accn", "doc"], as_index=False).agg(
        ph=("phrase", lambda s: set(s)), ft=("file_type", "first")
    )
    d["strong"] = d["ph"].map(lambda p: bool(p & set(STRONG)))
    d["n"] = d["ph"].map(len)
    d["ex99"] = d["ft"].fillna("").str.startswith("EX-99")
    d = d.sort_values(["accn", "strong", "n", "ex99", "doc"],
                      ascending=[True, False, False, False, True])  # fmt: skip
    return d.drop_duplicates("accn").set_index("accn")["doc"]


def candidates(hits: pd.DataFrame, universe_ciks: set[int]) -> pd.DataFrame:
    """One row per (filing, universe CIK): original 8-Ks with a match in a notice document,
    the one chosen document, and the phrases matched in notice documents."""
    h = hits[(hits["form"] == "8-K") & notice_doc(hits["file_type"])]
    h = h.explode("ciks").rename(columns={"ciks": "cik"})
    h = h[h["cik"].isin(universe_ciks)]
    g = h.groupby(["cik", "accn"], as_index=False).agg(
        filed=("filed", "first"), items=("items", "first"),
        phrases=("phrase", lambda s: sorted(set(s))),
    )  # fmt: skip
    g["docs"] = g["accn"].map(pick_doc(h)).map(lambda d: [d])
    g["cik"] = g["cik"].astype(int)
    return g.sort_values(["filed", "accn", "cik"]).reset_index(drop=True)


def filing_text(f: Fetcher, cik: int, accn: str, docs: list[str]) -> str:
    parts = []
    for doc in docs:
        raw = filing_document(f, cik, accn, doc).read_text(errors="ignore")
        parts.append(html_to_text(raw) if doc.lower().endswith((".htm", ".html")) else raw)
    return "\n\n".join(parts)


def rule(text: str, items: str) -> bool:
    """A redemption-notice phrase near notes, bonds or debentures, not near "preferred", in an
    8-K that is not a new issue (``items`` is the comma-separated 8-K item list)."""
    if any(i in items.split(",") for i in NEW_ISSUE_ITEMS):
        return False
    for m in NOTICE.finditer(text):
        w = text[max(0, m.start() - WINDOW) : m.end() + WINDOW]
        if DEBT.search(w) and not PREFERRED.search(w):
            return True
    return False


_PHRASE_RE = re.compile("|".join(re.escape(p) for p in PHRASES), re.I)


def prefilter(text: str) -> bool:
    """A search phrase with notes, bonds or debentures within ``WINDOW`` characters either side:
    only such non-rule candidates are sent to the LLM."""
    for m in _PHRASE_RE.finditer(text):
        if DEBT.search(text[max(0, m.start() - WINDOW) : m.end() + WINDOW]):
            return True
    return False


def llm_spans(text: str, limit: int = LLM_CHARS) -> list[tuple[int, int]]:
    """Character spans of ``text`` sent to a classifier: windows of 1,000 characters around each
    phrase match (merged, in order), cut so the total is at most ``limit``; the start of the text
    if no phrase matches. These offsets are the source span of a label that has no quote."""
    spans: list[list[int]] = []
    for m in _PHRASE_RE.finditer(text):
        a, b = max(0, m.start() - 1_000), min(len(text), m.end() + 1_000)
        if spans and a <= spans[-1][1]:
            spans[-1][1] = max(spans[-1][1], b)
        else:
            spans.append([a, b])
    out, n = [], 0
    for a, b in spans or [[0, min(limit, len(text))]]:
        b = min(b, a + limit - n)
        out.append((a, b))
        n += b - a
        if n >= limit:
            break
    return out


def llm_text(text: str, limit: int = LLM_CHARS) -> str:
    """The excerpt at ``llm_spans``, pieces joined by a line with three dots."""
    return "\n...\n".join(text[a:b] for a, b in llm_spans(text, limit))


def _norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().lower()


def quote_found(quote: str, text: str) -> bool:
    q = _norm(quote)
    return bool(q) and len(q.split()) <= MAX_QUOTE_WORDS and q in _norm(text)


def classify(rows: pd.DataFrame, texts: list[str], workers: int = 4,
             retry_failed: bool = False) -> pd.DataFrame:  # fmt: skip
    """One LLM call per row; ``rows`` holds one row per filing (co-registrant rows of a filing
    share its text and prompt, so the caller labels the filing once and merges the label back).
    Columns added: ok, is_event, event_type, instrument, quote, quote_ok, cached."""
    if rows["accn"].duplicated().any():
        raise ValueError("classify: one row per filing (accn) expected")
    cache = llm.load_cache(P.TASK)

    def one(i: int) -> dict:
        r, t = rows.iloc[i], texts[i]
        res = llm.call(P.TASK, P.VERSION, P.SYSTEM, P.TEMPLATE.format(text=llm_text(t)),
                       P.SCHEMA, input_ref=f"{r['accn']}:{r['cik']}", cache=cache,
                       retry_failed=retry_failed)  # fmt: skip
        o = res.output or {}
        quote_ok = (not o.get("is_event")) or quote_found(o.get("quote", ""), t)
        return {"ok": res.ok, "is_event": bool(o.get("is_event")) and quote_ok,
                "event_type": o.get("event_type"), "instrument": o.get("instrument"),
                "quote": o.get("quote"), "quote_ok": quote_ok, "cached": res.cached}  # fmt: skip

    with ThreadPoolExecutor(workers) as ex:
        out = list(ex.map(one, range(len(rows))))
    return pd.concat([rows.reset_index(drop=True), pd.DataFrame(out)], axis=1)


def events_available_at(filed: pd.Series) -> pd.Series:
    """End of the filing date in US Eastern time, as ``common.fetch.edgar.filing_index``."""
    from common.calendar import ET

    end = pd.to_datetime(filed) + pd.Timedelta(hours=23, minutes=59, seconds=59)
    return pd.Series(pd.DatetimeIndex(end).tz_localize(ET).tz_convert("UTC"), index=filed.index)


def decision_times(first: str, last: pd.Timestamp) -> pd.DatetimeIndex:
    """45 days and 21 hours after each calendar quarter end (UTC), up to ``last``."""
    ends = pd.period_range(pd.Timestamp(first), last, freq="Q").end_time.normalize()
    d = pd.DatetimeIndex(ends + DECISION_LAG).tz_localize("UTC")
    return d[d <= last]


def build_labels(universe: pd.DataFrame, events: pd.DataFrame, first: str,
                 data_end: pd.Timestamp) -> pd.DataFrame:  # fmt: skip
    """Issuer-quarter rows with ``label``; only decisions whose window ends by ``data_end``.

    ``universe`` has ``cik`` and month-end ``decision_at``; ``events`` has ``cik`` and
    ``available_at``. An event exactly at ``decision_at`` is not counted (strictly after).
    """
    dts = decision_times(first, data_end - HORIZON)
    months = universe[["cik", "decision_at"]].drop_duplicates()
    month_dates = pd.DatetimeIndex(sorted(months["decision_at"].unique()))
    rows = []
    for d in dts:
        m = month_dates[month_dates <= d]
        if not len(m):
            continue
        members = months.loc[months["decision_at"] == m[-1], "cik"]
        rows.append(pd.DataFrame({"cik": members.to_numpy(), "decision_at": d,
                                  "universe_month": m[-1]}))  # fmt: skip
    panel = pd.concat(rows, ignore_index=True)
    ev = events[["cik", AVAILABLE_AT]].rename(columns={AVAILABLE_AT: "event_at"})
    j = panel.merge(ev, on="cik", how="left")
    inside = (j["event_at"] > j["decision_at"]) & (j["event_at"] <= j["decision_at"] + HORIZON)
    hit = j[inside].groupby(["cik", "decision_at"]).size().rename("events")
    panel = panel.merge(hit, on=["cik", "decision_at"], how="left")
    panel["events"] = panel["events"].fillna(0).astype(int)
    panel["label"] = (panel["events"] > 0).astype(int)
    panel["label_start"] = panel["decision_at"]
    panel["label_end"] = panel["decision_at"] + HORIZON
    return panel.sort_values(["decision_at", "cik"]).reset_index(drop=True)
