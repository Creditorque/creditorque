"""p3 reproduce command: ``uv run python -m p3_predictive_signals.run --step candidates``.

candidates: EDGAR full-text search for the ADR-0021 phrases, candidate 8-Ks of universe
issuers, one notice document per filing downloaded (ADR-0022), the rule and the pre-filter
applied; reports how many filings would need an LLM call. No LLM call.
docstats: size of the downloaded candidate documents, overall and by route (cache only).
reference: 150 LLM-route filings labelled by two agents (ADR-0023); 300 ``claude -p`` calls.
compare: Sonnet and Haiku (Batches API) and Jev (decision endpoint) on the same 150, scored
against the reference; picks the classifier by ADR-0023's rule. Needs both API keys in ``.env``.
classify: Jev on every LLM-route filing (7,100), with the excerpt offsets as source spans.
audit: two agents (Opus, Fable) label 120 filings in five strata (ADR-0021, ADR-0022): the
gate L2 and expectations L1 and L4, Jev's misses, and recall in the debt-prospectus stratum.
About 240 ``claude -p`` calls and the recall stratum's documents from EDGAR.
labels: rule events plus Jev events as one event table, then issuer-quarter labels (ADR-0021)
and the L3 check of the event rate. No network, no LLM call.

Data go to ``data/p3/``; reports to ``reports/p3/<step>/summary.json`` (counts only).
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from common.env import ROOT, load_env
from common.fetch.edgar import filing_document, filing_exhibits, sec_fetcher
from common.fetch.http import FetchError
from common.store import data_root, read_table
from p3_predictive_signals import labels as L
from p3_predictive_signals import reference as R
from p3_predictive_signals.prompts import redemption_event as P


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


def reference_step() -> dict:
    """Two-agent reference labels on a stratified sample of LLM-route filings (ADR-0023)."""
    load_env()
    f = sec_fetcher()
    c = pd.read_parquet(p3_dir() / "candidates.parquet")
    c = c[c["fetched"]].reset_index(drop=True)
    c["group"] = group(c)
    s = R.draw(c)
    texts = [L.filing_text(f, int(r.cik), r.accn, r.docs) for r in s.itertuples()]
    d = p3_dir() / "reference"
    d.mkdir(exist_ok=True)
    s.to_parquet(d / "sample.parquet")
    lab = {}
    for m in R.LABELLERS:
        lab[m] = R.label(s, texts, m)
        lab[m].to_parquet(d / f"labels_{m}.parquet")
    a, b = (lab[m]["label"] for m in R.LABELLERS)
    ref = R.agree(a, b)
    pd.DataFrame({"accn": s["accn"], "group": s["group"], "ref": ref}).to_parquet(d / "ref.parquet")
    out = {
        "step": "reference", "sample": len(s), "by_group": s["group"].value_counts().to_dict(),
        "labellers": {m: lab[m]["label"].value_counts().to_dict()
                      | {"failed": int((~lab[m]["ok"]).sum())} for m in R.LABELLERS},
        "agreement": round(float((a.values == b.values).mean()), 3),
        "reference": ref.value_counts().to_dict(),
        "reference_by_group": pd.crosstab(s["group"], ref).to_dict(orient="index"),
    }  # fmt: skip
    write_report("reference", out)
    return out


def _usage(task: str, keys: set[str]) -> dict:
    """Tokens (and billed cost where the API reports it) of the cached calls with ``keys``."""
    from common.llm import load_cache

    recs = [r for k, r in load_cache(task).items() if k in keys]
    u = [r.get("usage") or {} for r in recs]
    return {
        "calls": len(recs),
        "input_tokens": sum(x.get("input", x.get("input_tokens", 0)) for x in u),
        "output_tokens": sum(x.get("output", x.get("output_tokens", 0)) for x in u),
        "billed_usd": round(sum(x.get("cost") or 0 for x in u), 4) or None,
    }


def compare_step() -> dict:
    """Score each candidate classifier on the reference set and apply ADR-0023's choice rule.
    Also reports, for analysis only: scores by route, why Claude quotes failed the check, and
    tokens. Writes ``summary.json`` and a readable ``report.md`` (counts only)."""
    from common import llm_api

    load_env()
    f = sec_fetcher()
    d = p3_dir() / "reference"
    s, ref = pd.read_parquet(d / "sample.parquet"), pd.read_parquet(d / "ref.parquet")["ref"]
    texts = [L.filing_text(f, int(r.cik), r.accn, r.docs) for r in s.itertuples()]
    items = [
        (f"{r.accn}:{r.cik}", L.llm_text(t)) for r, t in zip(s.itertuples(), texts, strict=True)
    ]
    preds, extra = {}, {}
    for name, model in R.CLAUDE_CANDIDATES.items():
        res = llm_api.batch(P.TASK, P.VERSION, P.SYSTEM,
                            [(ref_, P.TEMPLATE.format(text=x)) for ref_, x in items],
                            P.SCHEMA, model)  # fmt: skip
        said = [bool(r.ok and r.output["is_event"]) for r in res]
        why = [R.quote_reason(r.output.get("quote", ""), t) if y else "not_called"
               for r, y, t in zip(res, said, texts, strict=True)]  # fmt: skip
        preds[name] = [y and w == "ok" for y, w in zip(said, why, strict=True)]
        missed = (ref == "event") & ~pd.Series(preds[name])
        extra[name] = {
            "failed": sum(not r.ok for r in res),
            "said_event_before_quote_check": R.score(ref, pd.Series(said)),
            "quote_check_on_agreed_events": pd.Series(why)[ref == "event"].value_counts().to_dict(),
            "missed_events_by_reason": pd.Series(why)[missed].value_counts().to_dict(),
            "usage": _usage(P.TASK, {r.key for r in res}),
        }  # fmt: skip
    res = llm_api.decide(R.JEV_TASK, R.VERSION, R.JEV_INSTRUCTIONS, R.JEV_CRITERIA, items)
    p_yes = pd.Series([r.output["p_yes"] if r.ok else float("nan") for r in res])
    preds["jev"] = (p_yes >= R.JEV_THRESHOLD).tolist()
    ev = ref == "event"
    extra["jev"] = {
        "failed": sum(not r.ok for r in res),
        "p_yes_on_agreed_events": p_yes[ev].describe().round(3).to_dict(),
        "p_yes_on_agreed_non_events": p_yes[ref == "not_event"].describe().round(3).to_dict(),
        "usage": _usage(R.JEV_TASK, {r.key for r in res}),
    }  # fmt: skip
    scores = {n: R.score(ref, pd.Series(p)) | {"failed": extra[n]["failed"]}
              for n, p in preds.items()}  # fmt: skip
    by_group = {n: {g: R.score(ref[s["group"] == g], pd.Series(p)[s["group"] == g])
                    for g in sorted(s["group"].unique())}
                for n, p in preds.items()}  # fmt: skip
    out = {"step": "compare", "reference": ref.value_counts().to_dict(), "scores": scores,
           "choice": R.choose(scores), "by_group": by_group, "analysis": extra}  # fmt: skip
    write_report("compare", out)
    _compare_md(out)
    return out


def _compare_md(out: dict) -> None:
    """Readable version of the compare report, regenerated from ``out`` (counts only)."""
    sc, an = out["scores"], out["analysis"]

    def pr(x):
        return (f"{x['precision']} [{x['precision_ci'][0]}, {x['precision_ci'][1]}] | "
                f"{x['recall']} [{x['recall_ci'][0]}, {x['recall_ci'][1]}]")  # fmt: skip

    lines = [
        "# p3 classifier comparison (ADR-0023)", "",
        "Generated by `uv run python -m p3_predictive_signals.run --step compare`; do not edit.",
        f"Reference: {out['reference']} (two agents, Opus 5.5 and Fable 5.2; agreed rows only).",
        f"Choice by the pre-registered rule: **{out['choice']}**.", "",
        "## Scores on agreed rows", "",
        "| Classifier | Precision [95 % CI] | Recall [95 % CI] | TP | FP | FN | Failed calls |",
        "|---|---|---|---|---|---|---|",
        *[f"| {n} | {pr(x)} | {x['tp']} | {x['fp']} | {x['fn']} | {x['failed']} |"
          for n, x in sc.items()],
        "", "## By route (precision | recall, scored rows)", "",
        "| Classifier | " + " | ".join(next(iter(out["by_group"].values()))) + " |",
        "|---|" + "---|" * len(next(iter(out["by_group"].values()))),
        *[f"| {n} | " + " | ".join(f"{x['precision']} / {x['recall']} (n={x['scored']})"
                                   for x in g.values()) + " |"
          for n, g in out["by_group"].items()],
        "", "## Analysis: Claude candidates before and after the quote check", "",
        "A label counts only if its quote is found verbatim in the filing and has at most 40",
        "words (ADR-0021). Reasons are a diagnosis; no label was rescored.", "",
        "| Classifier | Recall before check | Recall after | Missed events by reason |",
        "|---|---|---|---|",
        *[f"| {n} | {an[n]['said_event_before_quote_check']['recall']} | {sc[n]['recall']} | "
          f"{an[n]['missed_events_by_reason']} |" for n in R.CLAUDE_CANDIDATES],
        "", "## Jev probabilities", "",
        f"- on agreed events: {an['jev']['p_yes_on_agreed_events']}",
        f"- on agreed non-events: {an['jev']['p_yes_on_agreed_non_events']}",
        "", "## Usage", "",
        "| Classifier | Calls | Input tokens | Output tokens | Billed (USD, if reported) |",
        "|---|---|---|---|---|",
        *[f"| {n} | {a['usage']['calls']} | {a['usage']['input_tokens']:,} | "
          f"{a['usage']['output_tokens']:,} | {a['usage']['billed_usd']} |" for n, a in an.items()],
    ]  # fmt: skip
    (ROOT / "reports" / "p3" / "compare" / "report.md").write_text("\n".join(lines) + "\n")


def classify_step() -> dict:
    """Jev on every LLM-route filing (ADR-0023's choice); one call per filing. The source span of
    each label is the chosen document with the excerpt's character offsets (``llm_spans``)."""
    from common import llm_api

    load_env()
    f = sec_fetcher()
    c = pd.read_parquet(p3_dir() / "candidates.parquet")
    c = c[c["fetched"]].reset_index(drop=True)
    c["group"] = group(c)
    rows = c[c["to_llm"]].drop_duplicates("accn").reset_index(drop=True)

    def excerpt(i: int) -> tuple[str, list]:
        r = rows.iloc[i]
        t = L.filing_text(f, int(r["cik"]), r["accn"], r["docs"])
        sp = L.llm_spans(t)
        return "\n...\n".join(t[a:b] for a, b in sp), sp

    with ThreadPoolExecutor(8) as ex:
        ex_sp = list(ex.map(excerpt, range(len(rows))))
    items = [(f"{r.accn}:{r.cik}", x) for r, (x, _) in zip(rows.itertuples(), ex_sp, strict=True)]
    res = llm_api.decide(R.JEV_TASK, R.VERSION, R.JEV_INSTRUCTIONS, R.JEV_CRITERIA, items)
    rows["ok"] = [r.ok for r in res]
    rows["p_yes"] = [r.output["p_yes"] if r.ok else None for r in res]
    rows["is_event"] = rows["ok"] & (rows["p_yes"].fillna(0) >= R.JEV_THRESHOLD)
    rows["source_doc"] = rows["docs"].map(lambda d: d[0])
    rows["source_spans"] = [json.dumps(sp) for _, sp in ex_sp]
    rows["model"] = [r.model for r in res]
    rows.drop(columns=["phrases"]).to_parquet(p3_dir() / "llm_labels.parquet")
    ok = rows[rows["ok"]]
    bins = pd.cut(ok["p_yes"], [0, 0.1, 0.3, 0.5, 0.7, 0.9, 1.0], include_lowest=True)
    out = {
        "step": "classify", "classifier": R.JEV_TASK, "threshold": R.JEV_THRESHOLD,
        "filings": len(rows), "failed": int((~rows["ok"]).sum()),
        "events": int(rows["is_event"].sum()),
        "event_share": round(float(rows["is_event"].mean()), 3),
        "by_group": {g: {"filings": len(d), "events": int(d["is_event"].sum())}
                     for g, d in rows.groupby("group")},
        "p_yes_bins": {str(k): int(v) for k, v in bins.value_counts().sort_index().items()},
        "usage": _usage(R.JEV_TASK, {r.key for r in res}),
    }  # fmt: skip
    write_report("classify", out)
    return out


def audit_step() -> dict:
    """Agent audit of the final labels; the gate decides whether they may feed a model."""
    load_env()
    f = sec_fetcher()
    c = pd.read_parquet(p3_dir() / "candidates.parquet")
    c = c[c["fetched"]].reset_index(drop=True)
    c["group"] = group(c)
    jev = pd.read_parquet(p3_dir() / "llm_labels.parquet")
    ev = pd.read_parquet(p3_dir() / "events.parquet")
    index = pd.read_parquet(data_root() / "p3_candidate_index.parquet")
    index = index[index["cik"].isin(set(read_table("universe")["cik"].astype(int)))]
    st = R.recall_stratum(index, set(c["accn"]))
    s = R.audit_draw(c, jev, st)

    def docs(r) -> list[str]:
        if r.docs is not None:
            return list(r.docs)
        ex = filing_exhibits(f, int(r.cik), r.accn)
        main = ex.get("8-K") or index.loc[index["accn"] == r.accn, "primary_doc"].iloc[0]
        return [main] + [v for t, v in sorted(ex.items()) if t.startswith("EX-99")]

    s["docs"] = [docs(r) for r in s.itertuples()]
    texts = [L.filing_text(f, int(r.cik), r.accn, r.docs) for r in s.itertuples()]
    limits = [R.RECALL_CHARS if x == "recall" else L.LLM_CHARS for x in s["stratum"]]
    d = p3_dir() / "audit"
    d.mkdir(exist_ok=True)
    s.to_parquet(d / "sample.parquet")
    lab = {}
    for m in R.LABELLERS:
        lab[m] = R.label(s, texts, m, limits=limits)
        lab[m].to_parquet(d / f"labels_{m}.parquet")
    a, b = (lab[m]["label"] for m in R.LABELLERS)
    s["ref"] = R.agree(a, b).to_numpy()
    s[["stratum", "cik", "accn", "ref"]].to_parquet(d / "ref.parquet")
    found = int(st.loc[st["candidate"], "accn"].isin(set(ev["accn"])).sum())
    out = {
        "step": "audit", "sample": len(s), "seed": R.SEED,
        "labellers": {m: lab[m]["label"].value_counts().to_dict()
                      | {"failed": int((~lab[m]["ok"]).sum())} for m in R.LABELLERS},
        "agreement": round(float((a.values == b.values).mean()), 3),
        "recall_stratum_filings": len(st), "recall_excerpt_chars": R.RECALL_CHARS,
        **R.audit_score(s, int((~st["candidate"]).sum()), found),
    }  # fmt: skip
    write_report("audit", out)
    return out


FIRST_QUARTER = "2011-01-01"  # ADR-0021: rows from 2011Q1


def events_table(c: pd.DataFrame, jev: pd.DataFrame) -> pd.DataFrame:
    """One row per (filing, issuer) that is an event: by rule, or by Jev on the LLM route.
    Jev labels one row per filing; its answer applies to every co-registrant of that filing."""
    c = c[c["fetched"]]
    jev_yes = set(jev.loc[jev["is_event"], "accn"])
    ev = c[c["rule"] | (c["to_llm"] & c["accn"].isin(jev_yes))].copy()
    ev["source"] = ev["rule"].map({True: "rule", False: "jev"})
    ev["available_at"] = L.events_available_at(ev["filed"])
    return ev[["cik", "accn", "filed", "source", "available_at"]].reset_index(drop=True)


def _rate(p: pd.DataFrame) -> dict:
    return {
        "rows": len(p),
        "events": int(p["label"].sum()),
        "rate": round(float(p["label"].mean()), 3),
    }


def labels_step() -> dict:
    """Event table and issuer-quarter labels; L3: event rate between 5 % and 40 % (ADR-0021)."""
    c = pd.read_parquet(p3_dir() / "candidates.parquet")
    jev = pd.read_parquet(p3_dir() / "llm_labels.parquet")
    ev = events_table(c, jev)
    ev.to_parquet(p3_dir() / "events.parquet")
    data_end = L.events_available_at(pd.Series([c["filed"].max()])).iloc[0]
    universe = read_table("universe")
    panel = L.build_labels(universe, ev, FIRST_QUARTER, data_end)
    panel.to_parquet(p3_dir() / "labels.parquet")
    rule_only = L.build_labels(universe, ev[ev["source"] == "rule"], FIRST_QUARTER, data_end)
    year = panel["decision_at"].dt.year
    rate = float(panel["label"].mean())
    out = {
        "step": "labels", "data_end": data_end, "horizon_days": L.HORIZON.days,
        "event_rows": len(ev), "event_filings": int(ev["accn"].nunique()),
        "event_issuers": int(ev["cik"].nunique()),
        "events_by_source": {k: int(v) for k, v in ev["source"].value_counts().items()},
        "decisions": int(panel["decision_at"].nunique()),
        "first_decision": panel["decision_at"].min(), "last_decision": panel["decision_at"].max(),
        "issuers": int(panel["cik"].nunique()), **_rate(panel),
        "issuers_ever_labelled": int(panel.groupby("cik")["label"].max().sum()),
        "by_year": {int(y): _rate(d) for y, d in panel.groupby(year)},
        "rule_events_only": _rate(rule_only),
        "L3": {"bounds": [0.05, 0.40], "rate": round(rate, 3), "held": 0.05 <= rate <= 0.40},
    }  # fmt: skip
    write_report("labels", out)
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--step",
        default="candidates",
        choices=["candidates", "docstats", "reference", "compare", "classify", "audit", "labels"],
    )
    args = ap.parse_args()
    out = {
        "candidates": candidates_step,
        "docstats": docstats_step,
        "reference": reference_step,
        "compare": compare_step,
        "classify": classify_step,
        "audit": audit_step,
        "labels": labels_step,
    }[args.step]()
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
