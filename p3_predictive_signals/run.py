"""p3 reproduce command: ``uv run python -m p3_predictive_signals.run --step candidates``.

candidates: EDGAR full-text search for the ADR-0021 phrases, candidate 8-Ks of universe
issuers, one notice document per filing downloaded (ADR-0022), the rule and the pre-filter
applied; reports how many filings would need an LLM call. No LLM call.
docstats: size of the downloaded candidate documents, overall and by route (cache only).

Data go to ``data/p3/``; reports to ``reports/p3/<step>/summary.json`` (counts only).
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from common.env import ROOT, load_env
from common.fetch.edgar import filing_document, sec_fetcher
from common.fetch.http import FetchError
from common.store import data_root, read_table
from p3_predictive_signals import labels as L


def p3_dir():
    d = data_root() / "p3"
    d.mkdir(parents=True, exist_ok=True)
    return d


def write_report(step: str, out: dict) -> None:
    d = ROOT / "reports" / "p3" / step
    d.mkdir(parents=True, exist_ok=True)
    (d / "summary.json").write_text(json.dumps(out, indent=1, default=str) + "\n")


def candidates_step() -> dict:
    load_env()
    f = sec_fetcher()
    ciks = set(read_table("universe")["cik"].astype(int))
    hits = []
    for phrase in L.PHRASES:
        for start, end in L.quarters(L.START, f.started.tz_localize(None)):
            hits += L.search_quarter(f, phrase, start, end)
    h = pd.DataFrame(hits)
    h.to_parquet(p3_dir() / "search_hits.parquet")
    c = L.candidates(h, ciks)

    def text(i: int) -> str | None:
        r = c.iloc[i]
        try:
            return L.filing_text(f, int(r["cik"]), r["accn"], r["docs"])
        except FetchError:
            return None

    with ThreadPoolExecutor(4) as ex:
        texts = list(ex.map(text, range(len(c))))
    c["fetched"] = [t is not None for t in texts]
    pairs = zip(texts, c["items"], strict=True)
    c["rule"] = [t is not None and L.rule(t, it) for t, it in pairs]
    c["to_llm"] = [t is not None and not r and L.prefilter(t)
                   for t, r in zip(texts, c["rule"], strict=True)]  # fmt: skip
    c.to_parquet(p3_dir() / "candidates.parquet")
    ok = c[c["fetched"]]
    out = {
        "step": "candidates", "phrases": len(L.PHRASES), "search_from": L.START,
        "hits": len(h), "hits_8k": int((h["form"] == "8-K").sum()),
        "filings_any_cik": int(h["accn"].nunique()),
        "candidates": len(c), "candidate_filings": int(c["accn"].nunique()),
        "issuers": int(c["cik"].nunique()), "fetch_failed": int((~c["fetched"]).sum()),
        "rule_events": int(ok["rule"].sum()),
        "filtered_out": int((~ok["rule"] & ~ok["to_llm"]).sum()),
        "llm_calls_needed": int(ok.loc[ok["to_llm"], "accn"].nunique()),
        "requests": f.requests,
    }  # fmt: skip
    write_report("candidates", out)
    return out


def group(c: pd.DataFrame) -> pd.Series:
    """ADR-0022 route of each candidate: rule, filtered, or the LLM (split by kind)."""
    new_issue = c["items"].map(lambda s: any(i in s.split(",") for i in L.NEW_ISSUE_ITEMS))
    tender = c["phrases"].map(lambda p: list(p) == ["tender offer"])
    llm = pd.Series("llm:other", index=c.index)
    llm[tender] = "llm:tender-only"
    llm[new_issue] = "llm:new-issue"
    return llm.where(c["to_llm"], "filtered").where(~c["rule"], "rule")


def docstats_step() -> dict:
    """Size of the downloaded candidate documents (one per filing), overall and by route.
    Reads the download cache only; run after ``candidates``."""
    load_env()
    f = sec_fetcher()
    c = pd.read_parquet(p3_dir() / "candidates.parquet")
    c = c[c["fetched"]].drop_duplicates("accn").reset_index(drop=True)

    def size(i: int) -> tuple[int, int, int]:
        r = c.iloc[i]
        path = filing_document(f, int(r["cik"]), r["accn"], r["docs"][0])
        t = L.filing_text(f, int(r["cik"]), r["accn"], r["docs"])
        return path.stat().st_size, len(t), len(t.split())

    with ThreadPoolExecutor(8) as ex:
        c[["raw_bytes", "text_chars", "words"]] = list(ex.map(size, range(len(c))))
    c["group"] = group(c)
    q = [0.0, 0.1, 0.5, 0.9, 0.99, 1.0]
    cols = ["raw_bytes", "text_chars", "words"]
    out = {
        "step": "docstats", "documents": len(c),
        "quantiles": {k: dict(zip(["min", "p10", "p50", "p90", "p99", "max"],
                                  c[k].quantile(q).round().astype(int).tolist(), strict=True))
                      for k in cols},
        "mean": {k: int(round(c[k].mean())) for k in cols},
        "total": {k: int(c[k].sum()) for k in cols},
        "by_group": {g: {"documents": len(d), "words_p50": int(d["words"].median()),
                         "words_p90": int(round(d["words"].quantile(0.9))),
                         "words_total": int(d["words"].sum()),
                         "text_chars_total": int(d["text_chars"].sum())}
                     for g, d in c.groupby("group")},
    }  # fmt: skip
    write_report("docstats", out)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--step", default="candidates", choices=["candidates", "docstats"])
    args = ap.parse_args()
    out = {"candidates": candidates_step, "docstats": docstats_step}[args.step]()
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
