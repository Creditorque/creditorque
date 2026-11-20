"""p3 reproduce command: ``uv run python -m p3_predictive_signals.run --step candidates``.

candidates: EDGAR full-text search for the ADR-0021 phrases, candidate 8-Ks of universe
issuers, their matched documents downloaded, the rule applied; reports how many candidates
would need an LLM call. No LLM call.

Data go to ``data/p3/``; reports to ``reports/p3/<step>/summary.json`` (counts only).
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from common.env import ROOT, load_env
from common.fetch.edgar import sec_fetcher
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
    c.to_parquet(p3_dir() / "candidates.parquet")
    ok = c[c["fetched"]]
    out = {
        "step": "candidates", "phrases": len(L.PHRASES), "search_from": L.START,
        "hits": len(h), "hits_8k": int((h["form"] == "8-K").sum()),
        "filings_any_cik": int(h["accn"].nunique()),
        "candidates": len(c), "candidate_filings": int(c["accn"].nunique()),
        "issuers": int(c["cik"].nunique()), "fetch_failed": int((~c["fetched"]).sum()),
        "rule_events": int(ok["rule"].sum()),
        "llm_calls_needed": int(ok.loc[~ok["rule"], "accn"].nunique()),
        "requests": f.requests,
    }  # fmt: skip
    write_report("candidates", out)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--step", default="candidates", choices=["candidates"])
    args = ap.parse_args()
    out = {"candidates": candidates_step}[args.step]()
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
