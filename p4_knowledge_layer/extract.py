"""Section extraction through ``common.llm``, quote verification, and items -> facts.

Design 05 §5 steps 3–6. An item whose quote is not found in its section is dropped and counted
(the quote failure rate, L09 §3); nothing is repaired or guessed.
"""

from __future__ import annotations

import hashlib
import re
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from common import llm
from p4_knowledge_layer.prompts import section_facts as P

KINDS = ("metrics", "debt_instruments", "commitments", "events")
MAX_QUOTE_WORDS = 25
_TRANS = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-", "|": " "})


def _norm_map(text: str) -> tuple[str, list[int]]:
    """Normalised text (unified quotes and dashes, table bars dropped, whitespace collapsed,
    lower case) and, for each normalised character, its offset in the original."""
    out, pos, space = [], [], False
    for i, ch in enumerate(text.translate(_TRANS)):
        if ch.isspace():
            if out and not space:
                out.append(" ")
                pos.append(i)
            space = True
            continue
        space = False
        out.append(ch.lower())
        pos.append(i)
    return "".join(out), pos


def find_quote(quote: str, text: str, normed=None) -> tuple[int, int] | None:
    """(start, end) of ``quote`` in ``text`` up to whitespace, case, quote marks and dashes;
    None if absent, empty, or longer than the word limit. No fuzzy matching (L09 §7 q2).
    ``normed`` is ``_norm_map(text)``, passed in when one text is searched many times."""
    q, _ = _norm_map(quote)
    q = q.strip()
    if not q or len(q.split()) > MAX_QUOTE_WORDS:
        return None
    t, pos = normed or _norm_map(text)
    i = t.find(q)
    if i < 0:
        return None
    return pos[i], pos[i + len(q) - 1] + 1


VALUE_FIELD = {"metrics": "value", "debt_instruments": "amount_usd_millions",
               "commitments": "target_value"}  # fmt: skip


def value_in_quote(value, quote: str) -> bool:
    """Does the number appear in the quote, at the stated scale, a factor of 1,000 either way
    (thousands, millions, billions), or in whole dollars ($750,000,000 for 750)? Null values
    pass. A miss means the value was computed,
    taken from outside the quote, or misread; it is flagged and counted, not dropped."""
    if value is None or value != value:
        return True
    q = quote.replace(",", "")
    for x in (value, value * 1000, value / 1000, value * 1_000_000):
        # Only exact renderings: 6.3 must not match the "6" of "6.1".
        forms = {f"{x:.{d}f}" for d in range(4) if abs(round(x, d) - x) < 1e-9 * max(1, abs(x))}
        if any(re.search(rf"(?<![\d.]){re.escape(f)}(?!\.?\d)", q) for f in forms):
            return True
    return False


def verify(output: dict, text: str, offset: int) -> tuple[list[dict], int]:
    """Items with verified quotes (with document offsets), and the number dropped."""
    kept, dropped, normed = [], 0, _norm_map(text)
    for kind in KINDS:
        for item in output.get(kind, []):
            span = find_quote(item.get("quote", ""), text, normed)
            if span is None:
                dropped += 1
                continue
            field = VALUE_FIELD.get(kind)
            in_quote = value_in_quote(item.get(field), item["quote"]) if field else True
            kept.append({"kind": kind, **item, "char_start": offset + span[0],
                         "char_end": offset + span[1], "value_in_quote": in_quote})  # fmt: skip
    return kept, dropped


def section_jobs(doc: dict, sections) -> list[dict]:
    return [
        {
            "doc": doc,
            "section": s,
            "prompt": P.TEMPLATE.format(
                form=doc["form"],
                report_date=doc["report_date"],
                filed=doc["filed"],
                section=s.name.replace("_", " "),
                text=s.text,
            ),  # fmt: skip
        }
        for s in sections
    ]


def run_jobs(
    jobs: list[dict], workers: int = 4, retry_failed: bool = False
) -> tuple[list[dict], list[dict]]:
    """Call the LLM for every job (cache first); return (items, per-call log rows)."""
    cache = llm.load_cache(P.TASK)

    def one(job):
        d, s = job["doc"], job["section"]
        ref = f"{d['cik']}/{d['accn']}#{s.name}"
        r = llm.call(
            P.TASK, P.VERSION, P.SYSTEM, job["prompt"], P.SCHEMA, ref,
            cache=cache, retry_failed=retry_failed,
        )  # fmt: skip
        items, dropped = verify(r.output, s.text, s.start) if r.ok else ([], 0)
        for it in items:
            it.update(cik=d["cik"], accn=d["accn"], form=d["form"], section=s.name,
                      report_date=d["report_date"], available_at=d["available_at"],
                      call_key=r.key, template_version=P.VERSION, model=r.model)  # fmt: skip
        log = {
            "cik": d["cik"], "accn": d["accn"], "form": d["form"], "section": s.name,
            "chars": len(s.text), "truncated": s.truncated, "ok": r.ok, "error": r.error,
            "cached": r.cached, "seconds": r.seconds, "cost_usd": r.cost_usd, "model": r.model,
            "returned": len(items) + dropped, "kept": len(items), "dropped": dropped,
            "value_not_in_quote": sum(not it["value_in_quote"] for it in items),
        }  # fmt: skip
        return items, log

    with ThreadPoolExecutor(workers) as ex:
        results = list(ex.map(one, jobs))
    return [it for items, _ in results for it in items], [log for _, log in results]


def _fact_id(*parts) -> str:
    return hashlib.sha256("|".join(map(str, parts)).encode()).hexdigest()[:16]


def _date(x) -> pd.Timestamp | None:
    try:
        return pd.Timestamp(x) if x else None
    except ValueError:
        return None


def items_to_facts(items: list[dict]) -> pd.DataFrame:
    """Design 05 §4 rows. Valid time: a metric holds at its period end (a one-day interval);
    an instrument, commitment or event from the filing's period date on, open-ended."""
    rows = []
    for it in items:
        cik, report = it["cik"], _date(it["report_date"])
        kind = it["kind"]
        if kind == "metrics":
            subj, pred, obj = str(cik), it["name"], None
            value, unit = it["value"], it["unit"]
            vf = _date(it["period_end"]) or report
            vt = vf + pd.Timedelta(days=1) if vf is not None else None
        elif kind == "debt_instruments":
            subj = f"{cik}:debt:{it['coupon_pct']}:{it['maturity_year']}"
            pred, obj = "outstanding", it["description"]
            value, unit, vf, vt = it["amount_usd_millions"], "USD_millions", report, None
        elif kind == "commitments":
            subj, pred, obj = str(cik), "commits_to", it["statement"]
            value, unit = it["target_value"], it["metric"]
            vf, vt = report, _date(it["deadline"])
        else:
            subj, pred, obj = str(cik), f"event:{it['type']}", it["description"]
            value, unit, vf, vt = None, None, _date(it["date"]) or report, None
        rows.append({
            "fact_id": _fact_id(subj, pred, obj, value, vf, it["accn"], it["char_start"]),
            "subject": subj, "predicate": pred, "object": obj, "value": value, "unit": unit,
            "valid_from": vf, "valid_to": vt, "recorded_at": it["available_at"],
            "doc_id": it["accn"], "char_start": it["char_start"], "char_end": it["char_end"],
            "quote": it["quote"], "extractor": P.TASK, "template_version": it["template_version"],
            "call_id": it["call_key"], "supersedes": None,
        })  # fmt: skip
    df = pd.DataFrame(rows)
    for c in ("valid_from", "valid_to"):
        df[c] = pd.to_datetime(df[c]) if len(df) else df.get(c)
    return df
