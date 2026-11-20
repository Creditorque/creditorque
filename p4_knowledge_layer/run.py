"""p4 reproduce command: ``uv run python -m p4_knowledge_layer.run --step pilot``.

pilot: the five pilot issuers of ADR-0013, their latest 10-K and 10-Q known at the selection
date, section split, one extraction call per section, quote verification, facts appended.
Writes ``reports/p4/pilot/summary.{json,md}`` (counts only; quotes stay in ``data/p4``).
"""

from __future__ import annotations

import argparse
import json
import time

import pandas as pd

from common.env import ROOT, load_env
from common.fetch.edgar import filing_document, filing_exhibits, filing_index, sec_fetcher
from common.store import data_root
from p4_knowledge_layer import extract, issuers, sections, store
from p4_knowledge_layer.prompts import section_facts as P

PILOT_AS_OF = pd.Timestamp("2019-06-30 23:59:59", tz="America/New_York").tz_convert("UTC")
FORMS = ("10-K", "10-Q")


def documents_known_at(f, cik: int, t: pd.Timestamp) -> list[dict]:
    """Latest 10-K and latest 10-Q with ``available_at <= t``, with their text."""
    idx = filing_index(f, cik, since=str((t - pd.DateOffset(years=2)).date()))
    idx = idx[idx["available_at"] <= t]
    docs = []
    for form in FORMS:
        rows = idx[idx["form"] == form]
        if rows.empty:
            continue
        r = rows.iloc[-1]
        path = filing_document(f, cik, r["accn"], r["primary_doc"])
        text = sections.html_to_text(path.read_text(errors="ignore"))
        # Some 10-Ks incorporate MD&A and the financial statements from the annual report,
        # filed as Exhibit 13; its text is appended so offsets stay within one document id.
        ex13 = filing_exhibits(f, cik, r["accn"]).get("EX-13") if form == "10-K" else None
        if ex13:
            ex = filing_document(f, cik, r["accn"], ex13)
            text += "\n" + sections.html_to_text(ex.read_text(errors="ignore"))
        docs.append({
            "cik": cik, "accn": r["accn"], "form": form, "filed": str(r["filed"].date()),
            "report_date": r["report_date"], "available_at": r["available_at"],
            "text": text, "exhibit_13": bool(ex13),
        })  # fmt: skip
    return docs


def pilot(retry_failed: bool = False) -> dict:
    load_env()
    f = sec_fetcher()
    chosen = issuers.pilot(issuers.load_issuers())
    jobs, docs_log = [], []
    for cik in chosen["cik"]:
        for d in documents_known_at(f, int(cik), PILOT_AS_OF):
            found, missing = sections.split(d["text"], d["form"])
            jobs += extract.section_jobs(d, found)
            docs_log.append({
                "cik": int(cik), "accn": d["accn"], "form": d["form"], "chars": len(d["text"]),
                "exhibit_13": d["exhibit_13"], "found": [s.name for s in found],
                "missing": missing,
            })  # fmt: skip
    f.log(step="p4-pilot")
    t0 = time.monotonic()
    items, calls = extract.run_jobs(jobs, retry_failed=retry_failed)
    wall = time.monotonic() - t0
    out = data_root() / "p4"
    out.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(items).to_parquet(out / "pilot_items.parquet", index=False)
    # Pilot facts are rebuilt on every pilot run (a template change replaces them all);
    # the append-only store of record is "facts", written by the full run.
    store.facts_path("pilot_facts").unlink(missing_ok=True)
    added = store.append_facts(extract.items_to_facts(items), "pilot_facts") if items else 0
    return summarise(chosen, docs_log, calls, items, wall, added)


def summarise(chosen, docs_log, calls, items, wall, added) -> dict:
    c = pd.DataFrame(calls)
    by_kind = pd.Series([i["kind"] for i in items]).value_counts().to_dict() if items else {}
    wanted = sum(len(d["found"]) + len(d["missing"]) for d in docs_log)
    return {
        "as_of": str(PILOT_AS_OF),
        "template": f"{P.TASK} v{P.VERSION}",
        "model": sorted(set(c["model"].dropna())) if len(c) else [],
        # Issuers by CIK and sector only: tracked reports carry no organisation names.
        "issuers": [{"cik": int(r.cik), "sector": r.sector} for r in chosen.itertuples()],
        "documents": docs_log,
        "sections_found": sum(len(d["found"]) for d in docs_log),
        "sections_wanted": wanted,
        "calls": len(c),
        "calls_failed": int((~c["ok"]).sum()) if len(c) else 0,
        "calls_from_cache": int(c["cached"].sum()) if len(c) else 0,
        # Latency and cost as recorded when each call was made (cache hits keep their record).
        "seconds_per_call_median": float(c["seconds"].median()) if len(c) else None,
        "wall_seconds_this_run": round(wall, 1),
        "cost_usd_list_price": round(float(c["cost_usd"].fillna(0).sum()), 2) if len(c) else 0,
        "items_returned": int(c["returned"].sum()) if len(c) else 0,
        "items_kept": int(c["kept"].sum()) if len(c) else 0,
        "items_dropped_quote_not_found": int(c["dropped"].sum()) if len(c) else 0,
        "items_value_not_in_quote": int(c["value_not_in_quote"].sum()) if len(c) else 0,
        "items_by_kind": by_kind,
        "facts_added": added,
        "per_call": calls,
    }


def write_report(s: dict) -> None:
    out = ROOT / "reports" / "p4" / "pilot"
    out.mkdir(parents=True, exist_ok=True)
    keep = {k: v for k, v in s.items() if k != "per_call"}
    keep["per_call"] = [{k: v for k, v in r.items() if k not in ("cached", "error")}
                        for r in s["per_call"]]  # fmt: skip
    (out / "summary.json").write_text(json.dumps(keep, indent=1, default=str) + "\n")
    ret = s["items_returned"] or 1
    lines = [
        "# p4 extraction pilot",
        "",
        f"Template `{s['template']}`, model {', '.join(s['model'])}; documents known at "
        f"{s['as_of'][:10]} (ADR-0013).",
        "",
        "| Measure | Value |",
        "|---|---|",
        f"| Issuers | {len(s['issuers'])} |",
        f"| Documents | {len(s['documents'])} |",
        f"| Sections found / looked for | {s['sections_found']} / {s['sections_wanted']} |",
        f"| LLM calls (failed) | {s['calls']} ({s['calls_failed']}) |",
        f"| Median seconds per call | {s['seconds_per_call_median']} |",
        f"| Cost at list price, USD | {s['cost_usd_list_price']} |",
        f"| Items returned | {s['items_returned']} |",
        f"| Items dropped, quote not found | {s['items_dropped_quote_not_found']} "
        f"({s['items_dropped_quote_not_found'] / ret:.1%}) |",
        f"| Items kept whose value is not in the quote (flagged) | "
        f"{s['items_value_not_in_quote']} |",
        f"| Items kept, by kind | {s['items_by_kind']} |",
        "",
        "| Issuer (CIK) | Form | Sections found | Missing |",
        "|---|---|---|---|",
    ]
    for d in s["documents"]:
        lines.append(f"| {d['cik']} | {d['form']} | {', '.join(d['found']) or '—'} | "
                     f"{', '.join(d['missing']) or '—'} |")  # fmt: skip
    (out / "summary.md").write_text("\n".join(lines) + "\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--step", choices=["pilot"], default="pilot")  # full run: next step of M5
    ap.add_argument(
        "--retry-failed", action="store_true",
        help="re-send calls cached as failed (e.g. after a rate limit or timeout)",
    )  # fmt: skip
    args = ap.parse_args()
    s = pilot(retry_failed=args.retry_failed)
    write_report(s)
    print(json.dumps({k: v for k, v in s.items() if k not in ("per_call", "documents")},
                     indent=1, default=str))  # fmt: skip


if __name__ == "__main__":
    main()
