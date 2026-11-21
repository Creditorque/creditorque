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
from common.pit import assert_no_look_ahead
from common.store import data_root, read_table
from p2_research_validation.evaluate import evaluate_signal
from p2_research_validation.ledger import Ledger
from p2_research_validation.report import write_report as write_validation
from p3_predictive_signals import diagnostics as D
from p3_predictive_signals import evaluate as E
from p3_predictive_signals import features as F
from p3_predictive_signals import figures as G
from p3_predictive_signals import importance as I
from p3_predictive_signals import labels as L
from p3_predictive_signals import models as M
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


def features_step() -> dict:
    """Structured feature panel on the label rows (ADR-0024); coverage per feature."""
    lab = pd.read_parquet(p3_dir() / "labels.parquet")
    index = pd.read_parquet(data_root() / "p3_candidate_index.parquet")
    tables = [read_table(t) for t in ("xbrl_facts", "macro_series", "prices", "security_master")]
    ev = pd.read_parquet(p3_dir() / "events.parquet")
    p = F.panel(lab, *tables, index, ev)
    p.to_parquet(p3_dir() / "features.parquet")
    out = {
        "step": "features", "rows": len(p), "decisions": int(p["decision_at"].nunique()),
        "coverage": p[F.STORED].notna().mean().round(3).to_dict(),
        "median": p[F.STORED].median().round(4).to_dict(),
        "latest_feature_lag_days": round(float(
            (p["decision_at"] - p["feature_available_at"]).dt.total_seconds().median() / 86400), 1),
    }  # fmt: skip
    write_report("features", out)
    return out


FAMILY = "p3_events_v1"
HYPOTHESIS = ("{model} on structured features predicts a redemption, call or tender announced by "
              "8-K within 182 days better than the naive history reference (ADR-0024)")  # fmt: skip


def _register(ledger: Ledger, d: pd.DataFrame) -> dict[str, str]:
    """Register both trials and close the family. A trial that is registered but not complete
    means an earlier run stopped partway: a rerun would be a quiet retry, so it is refused and
    the trial must be abandoned and a new family registered (ADR-0024, ADR-0025)."""
    known = {e["trial_id"] for e in ledger.events()}
    for kind in M.MODELS:
        tid = f"{FAMILY}.{kind}"
        if tid in known and ledger.trial(tid)["status"] != "complete":
            raise RuntimeError(f"{tid} is {ledger.trial(tid)['status']!r}: abandon it, new family")
    span = (str(d["decision_at"].min().date()), str(d["decision_at"].max().date()))
    ids = {}
    for kind in M.MODELS:
        tid = ids[kind] = f"{FAMILY}.{kind}"
        if tid not in known:
            params = {
                "model": kind, "features": F.FEATURES, "min_train": E.MIN_TRAIN,
                "test_block": E.TEST_BLOCK, "horizon_days": 182, "inner_decisions":
                M.INNER_DECISIONS, "calibration": "platt",
                **({"C_grid": list(M.C_GRID), "winsor": list(M.WINSOR)} if kind == "logit"
                   else {"max_trees": M.MAX_TREES, **M.GBM}),
            }  # fmt: skip
            ledger.register(FAMILY, "p3_predictive_signals", HYPOTHESIS.format(model=kind),
                            params=params, data_range=span, seed=M.SEED, trial_id=tid)  # fmt: skip
    if not ledger.family_closed(FAMILY):
        ledger.close_family(FAMILY)
    return ids


def model_step() -> dict:
    """Walk-forward logit and GBM, judged by p2 against the naive history (ADR-0024, M1–M5)."""
    lab = pd.read_parquet(p3_dir() / "labels.parquet")
    feats = pd.read_parquet(p3_dir() / "features.parquet")
    d = E.frame(lab, feats)
    assert_no_look_ahead(d, col="feature_available_at")
    # The run shape ADR-0024 fixed, checked before anything is registered.
    tests = d["decision_at"].drop_duplicates().sort_values().iloc[E.MIN_TRAIN :]
    if len(d) != len(feats) or d["feature_available_at"].isna().any():
        raise ValueError("labels and features.parquet do not match: rerun --step features")
    if len(tests) != 41 or str(tests.iloc[0].date()) != "2016-05-15":
        raise ValueError(f"unexpected test span: {len(tests)} decisions from {tests.iloc[0]}")
    ledger = Ledger()
    ids = _register(ledger, d)
    pred, splits, info = E.walk_forward(d)
    pred.to_parquet(p3_dir() / "predictions.parquet")
    evs = {}
    for _pass in (1, 2):  # pass 1 completes both trials; pass 2 judges with the full family
        for kind in M.MODELS:
            evs[kind] = evaluate_signal(E.signal_result(d, pred, splits, kind), ids[kind], ledger)
    for ev in evs.values():
        write_validation(ev, ROOT / "reports" / "p3" / "validation")
    sk = {k: E.skill(pred, k) for k in M.MODELS}
    m1 = E.skill(pred, "ref", "overall")
    out = {
        "step": "model", "family": FAMILY, "test_rows": len(pred),
        "test_decisions": int(pred["decision_at"].nunique()), "folds": len(splits),
        "event_rate_test": round(float(pred["label"].mean()), 4),
        "brier": {c: E.mean_brier(pred, c) for c in ("overall", "ref", *M.MODELS)},
        "reference_vs_overall": m1,
        "skill_vs_reference": sk,
        "decile_event_rate": {k: E.decile_rates(pred, k) for k in ("ref", *M.MODELS)},
        "p2": {k: {"verdict": ev.verdict.verdict, "reasons": ev.verdict.reasons,
                   **{x: ev.metrics[x] for x in ("bss", "bss_ci", "bss_vs_past_base_rate",
                                                  "bss_vs_past_base_rate_ci", "p_value_bh", "auc")}}
               for k, ev in evs.items()},
        "folds_info": info,
    }  # fmt: skip
    g, lg = out["p2"]["gbm"], sk["gbm"]
    lows = (g["bss_ci"][0], g["bss_vs_past_base_rate_ci"][0])
    passed = g["verdict"] == "PASS" and all(x > 0 for x in lows)
    out["expectations"] = {
        "M1_reference_beats_overall": m1["bss"] > 0,
        "M2_gbm_passes_p2": passed, "M2_point_in_0.02_0.10":
        0.02 <= lg["bss"] <= 0.10,
        "M3_gbm_auc_0.70_0.85": 0.70 <= lg["auc"] <= 0.85, "M3_leak_suspect": lg["auc"] > 0.90,
        "M4_gbm_at_least_logit": lg["bss"] >= sk["logit"]["bss"],
        "M5_same_sign_by_regime": (lg["bss_2016-2021"] > 0) == (lg["bss_2022-2026"] > 0),
    }  # fmt: skip
    write_report("model", out)
    return out


def importance_step() -> dict:
    """Out-of-fold permutation importance of both registered models, and logit coefficient
    stability (descriptive, not a trial; refit models checked against the stored predictions)."""
    lab = pd.read_parquet(p3_dir() / "labels.parquet")
    d = E.frame(lab, pd.read_parquet(p3_dir() / "features.parquet"))
    pred = pd.read_parquet(p3_dir() / "predictions.parquet")
    perm, gap = I.permutation(d, pred)
    if gap > I.TOL:
        raise RuntimeError(f"refit predictions differ from the registered run by {gap:.2e}")
    perm.to_parquet(p3_dir() / "importance.parquet")
    model = json.loads((ROOT / "reports" / "p3" / "model" / "summary.json").read_text())
    out = {
        "step": "importance", "method": "permutation on each fold's test block, Brier rise",
        "repeats": I.REPEATS, "seed": I.SEED, "groups": I.GROUPS,
        "refit_max_abs_gap": gap, "models": I.summarize(perm, pred),
        "logit_coefficients": I.coefficient_stability(model["folds_info"]),
    }  # fmt: skip
    write_report("importance", out)
    lines = ["# p3 permutation importance (out of fold)", "",
             f"{I.REPEATS} permutations per fold and unit, 11 folds; rise in Brier when the unit "
             "is shuffled within a test block. Share = the share of the model's Brier gain over "
             "the naive history that the shuffle erases.", "",
             "Reading it: (1) a share above 1 means the shuffle leaves the model worse than the "
             "naive history; the reference uses past events too, so this cannot say how much of "
             "the gain is history beyond the reference (that needs a retrain without it, a new "
             "trial). (2) Rate features are equal for every issuer at a decision, so a shuffle "
             "within a 4-decision block mixes only 4 values: their importance is understated by "
             "construction. (3) A range crossing 0, or fewer than about 8 of 11 folds above 0, "
             "is not distinguishable from no reliance.", ""]  # fmt: skip
    for kind, m in out["models"].items():
        lines += [f"## {kind}", "", "| Unit | Kind | Brier rise | Range (repeats) | Share of gain "
                  "| AUC change | Folds > 0 |", "|---|---|---|---|---|---|---|"]  # fmt: skip
        for r in m["units"]:
            lo, hi = r["d_brier_range"]
            lines.append(f"| {r['unit']} | {r['kind']} | {r['d_brier']:.5f} | {lo:.5f} to "
                         f"{hi:.5f} | {r['share_of_gain']} | {r['d_auc']:+.4f} | "
                         f"{r['folds_positive']}/{r['folds']} |")  # fmt: skip
        lines.append("")
    (ROOT / "reports" / "p3" / "importance" / "report.md").write_text("\n".join(lines))
    return {k: v for k, v in out.items() if k != "logit_coefficients"}


def diagnostics_step() -> dict:
    """Level vs ranking per test block, calibration with date-block bootstrap intervals,
    bootstrap block-length sensitivity and per-regime intervals (stored predictions only)."""
    pred = pd.read_parquet(p3_dir() / "predictions.parquet")
    d = E.frame(pd.read_parquet(p3_dir() / "labels.parquet"),
                pd.read_parquet(p3_dir() / "features.parquet"))  # fmt: skip
    lvr = D.level_vs_ranking(pred)
    cal = {s: D.reliability_bootstrap(pred, s) for s in ("ref", *D.MODELS)}

    def r4(x):
        return round(float(x), 4)

    out = {
        "step": "diagnostics", "n_boot": D.N_BOOT, "seed": D.SEED,
        "calibration_block_decisions": D.CAL_BLOCK,
        "level_vs_ranking": [{k: (r4(v) if isinstance(v, float) else v) for k, v in r.items()}
                             for r in lvr.to_dict("records")],
        "pooled_skill_vs_mean_matched_reference": {m: r4(v)
                                                   for m, v in D.pooled_matched(pred).items()},
        "folds_auc_above_reference": {m: int((lvr[f"auc_{m}"] > lvr["auc_ref"]).sum())
                                      for m in D.MODELS},
        "calibration": {s: {"largest_gap": r4((c["rate"] - c["pred_mean"]).abs().max()),
                            "deciles_outside": int(c["outside"].sum()),
                            "deciles": [{k: r4(v) for k, v in row.items() if k != "outside"}
                                        for row in c.drop(columns="n").to_dict("records")]}
                        for s, c in cal.items()},
        "bss_by_bootstrap_block": {m: {str(b): [r4(x) for x in v] for b, v in d.items()}
                                   for m, d in D.block_sensitivity(pred).items()},
        "bss_by_regime": {n: {k: ([r4(x) for x in v] if isinstance(v, tuple) else v)
                              for k, v in r.items()}
                          for n, r in D.regime_intervals(pred).items()},
        "precision_at_50pct_recall": {s: r4(D.precision_at_recall(pred, s))
                                      for s in ("ref", *D.MODELS)},
        "bss_lower_by_seed_block2": {m: [r4(x) for x in v]
                                     for m, v in D.seed_sensitivity(pred).items()},
        "reference_noise_free_skill": r4(D.reference_noise(d)),
    }  # fmt: skip
    write_report("diagnostics", out)
    return out


def figures_step() -> dict:
    """Charts of the registered results from stored outputs only (no fit): skill with intervals,
    skill per test block, calibration, event rate by decile, permutation importance."""
    rep = ROOT / "reports" / "p3"
    model = json.loads((rep / "model" / "summary.json").read_text())
    imp = json.loads((rep / "importance" / "summary.json").read_text())
    pred = pd.read_parquet(p3_dir() / "predictions.parquet")
    return {"step": "figures", "files": G.render(pred, model, imp, rep / "figures")}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--step",
        default="candidates",
        choices=[
            "candidates",
            "docstats",
            "reference",
            "compare",
            "classify",
            "audit",
            "labels",
            "features",
            "model",
            "importance",
            "figures",
            "diagnostics",
        ],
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
        "features": features_step,
        "model": model_step,
        "importance": importance_step,
        "figures": figures_step,
        "diagnostics": diagnostics_step,
    }[args.step]()
    print(json.dumps(out, indent=1, default=str))


if __name__ == "__main__":
    main()
