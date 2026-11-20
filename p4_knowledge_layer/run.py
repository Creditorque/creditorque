"""p4 reproduce command: ``uv run python -m p4_knowledge_layer.run --step {pilot,full}``.

pilot: the five pilot issuers of ADR-0013, their latest 10-K and 10-Q known at the selection
date, section split, one extraction call per section, quote verification, facts appended.

full: the replay event and control by the ADR-0013 rule, then every 10-K, 10-Q and
credit-relevant 8-K of all 30 issuers accepted in the 24 months before the event (design 05 §5),
extracted in batches of 10 issuers. ``--dry-run`` lists documents and calls without any LLM call.

sample, precision: the agent-labelled precision sample (ADR-0014). replay: entity resolution,
the standard thesis and alert rules over the stored facts, event against control and the other
28 issuers (ADR-0015); no LLM call. replay_v2, replay_v3: the same with ADR-0017's dating rule
and ADR-0018's directed amendments. direction_pilot, direction: one LLM call per covenant
amendment on a masked excerpt (ADR-0018). confound: the pilot-issuer check of the replay; no LLM
call.

Reports go to ``reports/p4/<step>/summary.{json,md}`` (counts only; quotes stay in ``data/p4``).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import time

import pandas as pd

from common import llm
from common.env import ROOT, load_env
from common.fetch.edgar import (
    company_names,
    filing_document,
    filing_exhibits,
    filing_index,
    sec_fetcher,
)
from common.store import data_root
from p2_research_validation.ledger import Ledger
from p4_knowledge_layer import (
    alerts,
    confound,
    direction,
    extract,
    issuers,
    mask,
    precision,
    replay,
    resolve,
    sections,
    store,
    strongmask,
    theses,
)
from p4_knowledge_layer.prompts import identify_issuer as ID
from p4_knowledge_layer.prompts import section_facts as P

PILOT_AS_OF = pd.Timestamp("2019-06-30 23:59:59", tz="America/New_York").tz_convert("UTC")
FORMS = ("10-K", "10-Q")
WINDOW = pd.DateOffset(months=24)
# 8-K items that can change a credit picture: agreements (1.01, 1.02), bankruptcy (1.03), new or
# accelerated obligations (2.03, 2.04), impairments (2.06), delisting (3.01), holders' rights
# (3.03), restatements (4.02), other events (8.01: note offerings, tenders). Results (2.02) and
# Reg FD (7.01) are left out: their item text is a pointer to a long press release.
EIGHT_K_ITEMS = ("1.01", "1.02", "1.03", "2.03", "2.04", "2.06", "3.01", "3.03", "4.02", "8.01")
BATCH = 10  # issuers per batch (design 05 §5 rollout)
MAX_FAILED_SHARE = 0.2  # a batch with more failed calls than this stops the run


def load_document(f, r) -> dict:
    """One filing's text: primary document, plus Exhibit 13 for a 10-K (MD&A incorporated by
    reference) or Exhibit 99.1 for an 8-K (the press release the items point to). Appended text
    keeps offsets within one document id."""
    cik = int(r["cik"])
    path = filing_document(f, cik, r["accn"], r["primary_doc"])
    text = sections.html_to_text(path.read_text(errors="ignore"))
    extra = {"10-K": "EX-13", "8-K": "EX-99.1"}.get(r["form"])
    ex = filing_exhibits(f, cik, r["accn"]).get(extra) if extra else None
    if ex:
        text += "\n" + sections.html_to_text(
            filing_document(f, cik, r["accn"], ex).read_text(errors="ignore")
        )
    return {
        "cik": cik, "accn": r["accn"], "form": r["form"], "filed": str(r["filed"].date()),
        "report_date": r["report_date"], "available_at": r["available_at"],
        "text": text, "exhibit": ex or None,
    }  # fmt: skip


def documents_known_at(f, cik: int, t: pd.Timestamp) -> list[dict]:
    """Latest 10-K and latest 10-Q with ``available_at <= t``, with their text."""
    idx = filing_index(f, cik, since=str((t - pd.DateOffset(years=2)).date()))
    idx = idx[idx["available_at"] <= t]
    return [load_document(f, idx[idx["form"] == form].iloc[-1])
            for form in FORMS if (idx["form"] == form).any()]  # fmt: skip


def jobs_for(docs: list[dict]) -> tuple[list[dict], list[dict]]:
    """Section split and one job per section; plus a per-document log row."""
    jobs, log = [], []
    for d in docs:
        found, missing = sections.split(d["text"], d["form"])
        jobs += extract.section_jobs(d, found)
        log.append({
            # A flag, not the file name: exhibit names can contain the ticker.
            "cik": d["cik"], "accn": d["accn"], "form": d["form"], "chars": len(d["text"]),
            "exhibit": bool(d["exhibit"]), "found": [s.name for s in found], "missing": missing,
        })  # fmt: skip
    return jobs, log


def write_facts(items: list[dict], prefix: str, facts: str, rebuild: bool) -> int:
    """Items to ``data/p4/<prefix>_items.parquet``; facts appended to the store ``facts``."""
    pd.DataFrame(items).to_parquet(data_root() / "p4" / f"{prefix}_items.parquet", index=False)
    if rebuild:
        store.facts_path(facts).unlink(missing_ok=True)
    return store.append_facts(extract.items_to_facts(items), facts) if items else 0


def pilot(retry_failed: bool = False) -> dict:
    load_env()
    f = sec_fetcher()
    chosen = issuers.pilot(issuers.load_issuers())
    docs = [d for cik in chosen["cik"] for d in documents_known_at(f, int(cik), PILOT_AS_OF)]
    jobs, docs_log = jobs_for(docs)
    f.log(step="p4-pilot")
    t0 = time.monotonic()
    items, calls = extract.run_jobs(jobs, retry_failed=retry_failed)
    (data_root() / "p4").mkdir(parents=True, exist_ok=True)
    # Pilot facts are rebuilt on every pilot run (a template change replaces them all);
    # the append-only store of record is "facts", written by the full run.
    added = write_facts(items, "pilot", "pilot_facts", rebuild=True)
    s = summarise(chosen, docs_log, calls, items, time.monotonic() - t0, added)
    return {"step": "pilot", "as_of": str(PILOT_AS_OF), **s}


def replay_setup(f, chosen: pd.DataFrame) -> tuple[dict | None, pd.Timestamp, pd.DataFrame]:
    """Replay event and control (ADR-0013), the replay date, and the filings in the window."""
    lo, hi = (pd.Timestamp(d) for d in issuers.EVENT_WINDOW)
    since = str((lo - WINDOW).date())
    idx = pd.concat([filing_index(f, int(c), since=since) for c in chosen["cik"]])
    event = issuers.replay_event(chosen, idx)
    # No event under the rule: the window ends where the event window ends.
    t = event["available_at"] if event else pd.Timestamp(f"{hi.date()} 23:59:59", tz="UTC")
    w = idx[(idx["available_at"] < t) & (idx["available_at"] >= t - WINDOW)]
    is_8k = (w["form"] == "8-K") & w["items"].fillna("").str.split(",").apply(
        lambda xs: any(x.strip() in EIGHT_K_ITEMS for x in xs)
    )
    w = w[w["form"].isin(FORMS) | is_8k].sort_values(["cik", "available_at", "accn"])
    return event, t, w.reset_index(drop=True)


def full(retry_failed: bool = False, dry_run: bool = False) -> dict:
    load_env()
    f = sec_fetcher()
    chosen = issuers.load_issuers()
    event, t, window = replay_setup(f, chosen)
    head = {
        "step": "full", "as_of": str(t), "window_months": WINDOW.months,
        "event": None if event is None else {**event, "filed": str(event["filed"].date())},
        "documents_by_form": window["form"].value_counts().to_dict(),
    }  # fmt: skip
    (data_root() / "p4").mkdir(parents=True, exist_ok=True)
    all_items, all_calls, docs_log, wall, stopped = [], [], [], 0.0, None
    ciks = list(chosen["cik"])
    for b in range(0, len(ciks), BATCH):
        part = window[window["cik"].isin(ciks[b : b + BATCH])]
        jobs, log = jobs_for([load_document(f, r) for _, r in part.iterrows()])
        docs_log += log
        if dry_run:
            all_calls += [{"cik": j["doc"]["cik"], "form": j["doc"]["form"]} for j in jobs]
            continue
        t0 = time.monotonic()
        items, calls = extract.run_jobs(jobs, retry_failed=retry_failed)
        wall += time.monotonic() - t0
        all_items += items
        all_calls += calls
        failed = sum(not c["ok"] for c in calls)
        print(f"batch {b // BATCH + 1}: {len(calls)} calls, {failed} failed, "
              f"{len(items)} items, {wall:.0f}s so far", flush=True)  # fmt: skip
        if calls and failed / len(calls) > MAX_FAILED_SHARE:
            stopped = f"batch {b // BATCH + 1}: {failed}/{len(calls)} calls failed"
            break
    f.log(step="p4-full")
    if dry_run:
        c = pd.DataFrame(all_calls)
        return {**head, "dry_run": True, "calls_planned": len(c),
                "calls_by_form": c["form"].value_counts().to_dict() if len(c) else {},
                "documents": docs_log}  # fmt: skip
    added = write_facts(all_items, "full", "facts", rebuild=False)
    s = summarise(chosen, docs_log, all_calls, all_items, wall, added)
    return {**head, "stopped": stopped, **s}


def window_texts(f, window: pd.DataFrame, accns) -> dict[str, str]:
    """Text of the window filings whose accession number is in ``accns``."""
    rows = window[window["accn"].isin(set(accns))]
    return {r["accn"]: load_document(f, r)["text"] for _, r in rows.iterrows()}


def issuer_masker(f, cik: int, texts: list[str]) -> mask.Masker:
    """The issuer's masker (ADR-0016): EDGAR names and tickers, plus tickers and defined terms
    found in ``texts``."""
    names, ticks = company_names(f, cik)
    m = mask.build(names, texts)
    m.symbols |= set(ticks)
    return m


def label_sample() -> dict:
    """Labelling sheet for the precision sample (design 05 §8, ADR-0014); no LLM call."""
    load_env()
    f = sec_fetcher()
    chosen = issuers.load_issuers()
    items = pd.read_parquet(data_root() / "p4" / "full_items.parquet")
    sample = precision.draw(items, precision.pilot_ciks())
    _, _, window = replay_setup(f, chosen)
    sheet = precision.write_sheet(sample, window_texts(f, window, sample["accn"]))
    precision.sheet_path().with_name("GUIDE.txt").write_text(precision.GUIDE + "\n")
    return {"step": "sample", "rows": len(sheet), "by_kind": sheet["kind"].value_counts().to_dict(),
            "sheet": str(precision.sheet_path())}  # fmt: skip


def precision_report() -> dict:
    sheet = pd.read_csv(precision.sheet_path(), encoding="utf-8-sig")
    a, b = (pd.read_csv(precision.labels_path(w), encoding="utf-8-sig") for w in ("a", "b"))
    agreed, agreement = precision.combine(sheet, a, b)
    table = precision.score(agreed)
    tot = table.set_index("kind").loc["all"]
    k, n = int(tot.correct), int(tot.labelled + tot.unclear)
    out = ROOT / "reports" / "p4" / "precision"
    out.mkdir(parents=True, exist_ok=True)
    s = {"step": "precision", "template": f"{P.TASK} v{P.VERSION}",
         "labellers": "two independent LLM agents (ADR-0014), not people",
         "per_kind": precision.PER_KIND, "seed": precision.SEED,
         "agreement": round(agreement, 3), "table": table.to_dict("records")}  # fmt: skip
    (out / "summary.json").write_text(json.dumps(s, indent=1, default=str) + "\n")
    lines = [
        "# p4 extraction precision (agent-labelled)",
        "",
        f"Template `{s['template']}`. {precision.PER_KIND} kept items per kind, drawn at random "
        f"(seed {precision.SEED}) from the 25 issuers the template was not tuned on. Labelled by "
        "two independent LLM agents with a written guide (ADR-0014), not by people; a row counts "
        "only where both agree, a disagreement is counted as unclear.",
        "",
        f"Labeller agreement: {agreement:.1%} of rows.",
        "",
        # Unclear rows are not scored; if they are wrong more often than the rest, precision is
        # overstated. The floor counts every unclear row as wrong.
        f"Floor (every unclear row counted as wrong): {k} / {n} = {k / n:.3f}.",
        "",
        "| Kind | Labelled | Correct | Precision | Wilson 95 % | Unclear |",
        "|---|---|---|---|---|---|",
    ]
    for r in table.itertuples():
        lines.append(f"| {r.kind} | {r.labelled} | {r.correct} | {r.precision} | "
                     f"{r.wilson_lo:.3f} to {r.wilson_hi:.3f} | {r.unclear} |")  # fmt: skip
    (out / "summary.md").write_text("\n".join(lines) + "\n")
    return s


REPLAY_TRIAL = "p4-replay-standard-unmasked"  # trial 1 of family p4_replay (ADR-0015)
REPLAY_V2_TRIAL = "p4-replay-standard-v2-unmasked"  # trial 3 of family p4_replay (ADR-0017)
REPLAY_V3_TRIAL = "p4-replay-standard-v3-directed"  # trial 4 of family p4_replay (ADR-0018)
STRONG_TRIAL = "p4-replay-standard-v3-strongmask"  # trial 5 of family p4_replay (ADR-0019)
STRONG_LABELS = "amendment_direction_strong"
# Unmasked replays: trial, thesis, alert and report names, the ADR whose E1-E4 apply, and the
# hypothesis logged at registration. v2 changes one rule (ADR-0017) and keeps E1-E4 as written.
REPLAYS = {
    "replay": dict(trial=REPLAY_TRIAL, thesis="standard", alerts="alerts", items=None,
                   adr="ADR-0015", title="p4 replay: standard thesis and alerts (ADR-0015)",
                   hypothesis="standard thesis alerts separate the event issuer from its "
                   "control and peers (ADR-0015 E1-E4)"),
    "replay_v2": dict(trial=REPLAY_V2_TRIAL, thesis="standard_v2", alerts="alerts_v2",
                      items="full_items", adr="ADR-0017",
                      title="p4 replay v2: undated periodic-report events do not fire "
                      "(ADR-0017)",
                      hypothesis="standard thesis v2 (periodic-report events need a stated "
                      "date) alerts separate the event issuer from its control and peers "
                      "(ADR-0015 E1-E4, restated in ADR-0017)"),
    "replay_v3": dict(trial=REPLAY_V3_TRIAL, thesis="standard_v3", alerts="alerts_v3",
                      items="full_items", adr="ADR-0018",
                      title="p4 replay v3: only covenant amendments showing distress fire "
                      "(ADR-0018)",
                      hypothesis="standard thesis v3 (v2 plus directed covenant amendments) "
                      "alerts separate the event issuer from its control and peers (ADR-0015 "
                      "E1-E4, restated in ADR-0018)"),
    "replay_v3_strong": dict(trial=STRONG_TRIAL, thesis="standard_v3", alerts="alerts_v3_strong",
                             items="full_items", labels=STRONG_LABELS, adr="ADR-0019",
                             title="p4 replay v3, direction labels on strongly masked excerpts "
                             "(ADR-0019)",
                             hypothesis="thesis v3 alerts still separate the event issuer when "
                             "every direction label is made on a strongly masked excerpt the "
                             "probe cannot attribute to the event issuer (ADR-0019; E1-E4 of "
                             "ADR-0015)"),
}  # fmt: skip


def masked_excerpts(f, rows: pd.DataFrame, window: pd.DataFrame, texts: dict[str, str]):
    """ADR-0018's masked excerpt of each row, and the issuers' maskers. Each masker is built from
    all the issuer's window filings, as in the masked step, so an excerpt masks the same way
    whichever rows are asked for (and its cached label is reused)."""
    w = window[window["cik"].isin(set(rows["cik"]))]
    maskers = {int(c): issuer_masker(f, int(c), [texts[x] for x in g["accn"]])
               for c, g in w.groupby("cik")}  # fmt: skip
    ex = [direction.excerpt(texts[r["accn"]], int(r["char_start"]), int(r["char_end"]),
                            maskers[int(r["cik"])]) for r in rows.to_dict("records")]  # fmt: skip
    return ex, maskers


def direction_labels(pilot: bool, retry_failed: bool = False) -> dict:
    """Direction labels of the covenant amendments (ADR-0018). ``pilot``: ``direction.PILOT_N``
    items from the 28 other issuers, written to ``amendment_direction_pilot`` for review; else
    every amendment, written to ``amendment_direction``. Counts only are returned."""
    load_env()
    f = sec_fetcher()
    a = direction.amendments(pd.read_parquet(data_root() / "p4" / "full_items.parquet"))
    event, _ = replay.event_and_issuers()
    rows = direction.pilot_rows(a, [event["cik"], event["control_cik"]]) if pilot else a
    _, _, window = replay_setup(f, issuers.load_issuers())
    window = window[window["cik"].isin(set(rows["cik"]))]
    ex, _ = masked_excerpts(f, rows, window, window_texts(f, window, window["accn"]))
    lab = direction.classify(rows, ex, retry_failed=retry_failed)
    lab["excerpt"] = ex  # stays in data/ for review; never in reports
    p = direction.labels_path("amendment_direction_pilot" if pilot else "amendment_direction")
    lab.to_parquet(p, index=False)
    return {"step": "direction_pilot" if pilot else "direction", "items": len(lab),
            "issuers": int(lab["cik"].nunique()), "calls_made": int((~lab["cached"]).sum()),
            "labels": lab["direction"].value_counts().to_dict(), "written": str(p)}  # fmt: skip


def probe_path():
    return data_root() / "p4" / "strongmask_probe.json"


def strong_setup(f):
    """Covenant amendments, the window, every window filing's text and the generic words of the
    30 issuers (ADR-0019); the words' hash ties the probe to the labels."""
    a = direction.amendments(pd.read_parquet(data_root() / "p4" / "full_items.parquet"))
    _, _, window = replay_setup(f, issuers.load_issuers())
    texts = window_texts(f, window, window["accn"])
    gen = strongmask.generic_words({int(c): [texts[x] for x in g["accn"]]
                                    for c, g in window.groupby("cik")})  # fmt: skip
    digest = hashlib.sha256("\n".join(sorted(gen)).encode()).hexdigest()
    return a, window, texts, gen, digest


def strongmask_probe(retry_failed: bool = False) -> dict:
    """ADR-0019 step 1: the identification probe on each of the event issuer's excerpts, masked
    as in ADR-0018 (the positive control) and then at each level of the fixed ladder, stopping
    at the first level where the probe names the issuer in none. Counts only."""
    load_env()
    f = sec_fetcher()
    a, window, texts, gen, digest = strong_setup(f)
    event, _ = replay.event_and_issuers()
    cik = int(event["cik"])
    rows = a[a["cik"] == cik]
    std, maskers = masked_excerpts(f, rows, window, texts)
    docs = window[window["cik"] == cik].to_dict("records")

    def probe(exs: list[str]) -> dict:
        res = [identify(cik, x, maskers[cik], docs, retry_failed) for x in exs]
        if not all(r["ok"] for r in res):
            raise RuntimeError("a probe call failed: rerun --step strongmask_probe --retry-failed")
        return {"excerpts": len(res), "named": sum(r["named_issuer"] for r in res),
                "named_high_confidence": sum(r["named_issuer"] and r["confidence"] == "high"
                                             for r in res),
                "real_year_guessed": sum(r["real_year_guessed"] for r in res)}  # fmt: skip

    out = {"step": "strongmask_probe", "cik": cik, "min_issuers": strongmask.MIN_ISSUERS,
           "generic_words": len(gen), "generic_sha256": digest,
           "standard": probe(std), "levels": {}, "level": None}  # fmt: skip
    for lvl in strongmask.LEVELS:
        ex = [strongmask.strong(x, gen, lvl) for x in std]
        if any(strongmask.residual(x, gen) for x in ex):
            raise ValueError("rare capitalised word left in a strongly masked excerpt")
        out["levels"][lvl] = probe(ex)
        if out["levels"][lvl]["named"] == 0:
            out["level"] = lvl
            break
    probe_path().write_text(json.dumps(out, indent=1) + "\n")
    if out["level"] is None:  # the trial cannot run; count it as abandoned (CLAUDE.md rule 2)
        ledger = Ledger()
        if STRONG_TRIAL not in {e["trial_id"] for e in ledger.events()}:
            ledger.register("p4_replay", "p4", REPLAYS["replay_v3_strong"]["hypothesis"],
                            params={"thesis": "standard_v3", "masked": "strong"},
                            trial_id=STRONG_TRIAL)  # fmt: skip
            ledger.abandon(STRONG_TRIAL, "not testable: the probe named the event issuer at "
                           "every masking level (ADR-0019 S1)")  # fmt: skip
    return out


def strong_direction(retry_failed: bool = False) -> dict:
    """ADR-0019 step 2: every covenant amendment relabelled, prompt unchanged, on its excerpt
    masked at the level the probe step chose. Counts only are returned."""
    pr = json.loads(probe_path().read_text())
    if pr["level"] is None:
        raise RuntimeError("no masking level passed the probe (ADR-0019 S1); nothing to label")
    load_env()
    f = sec_fetcher()
    a, window, texts, gen, digest = strong_setup(f)
    if digest != pr["generic_sha256"]:
        raise RuntimeError("generic words differ from those the probe used")
    std, _ = masked_excerpts(f, a, window, texts)
    ex = [strongmask.strong(x, gen, pr["level"]) for x in std]
    if any(strongmask.residual(x, gen) for x in ex):
        raise ValueError("rare capitalised word left in a strongly masked excerpt")
    lab = direction.classify(a, ex, retry_failed=retry_failed)
    lab["excerpt"] = ex  # stays in data/ for review; never in reports
    lab["mask_level"] = pr["level"]
    p = direction.labels_path(STRONG_LABELS)
    lab.to_parquet(p, index=False)
    return {"step": "strong_direction", "level": pr["level"], "items": len(lab),
            "calls_made": int((~lab["cached"]).sum()),
            "labels": lab["direction"].value_counts().to_dict(), "written": str(p)}  # fmt: skip


def strong_lines(s: dict) -> list[str]:
    """ADR-0019's report section: probe counts per masking level and the event issuer's labels
    against ADR-0018's. Counts only."""
    pr, ag = s["strongmask_probe"], s["event_label_agreement"]

    def row(name, r):
        return (f"| {name} | {r['excerpts']} | {r['named']} | {r['named_high_confidence']} | "
                f"{r['real_year_guessed']} |")  # fmt: skip

    return [
        "## Stronger masking (ADR-0019)",
        "",
        "Identification probe on the event issuer's excerpts. Named: the guess contains a word of "
        f"the issuer's names. Level used for every label: {pr['level']}.",
        "",
        "| Masking | Excerpts | Named | Named, high confidence | Real year guessed |",
        "|---|---|---|---|---|",
        row("ADR-0018 (positive control)", pr["standard"]),
        *[row(f"level {k}", r) for k, r in pr["levels"].items()],
        "",
        f"Event issuer, labels on strong against ADR-0018 excerpts: {ag['same']} of "
        f"{ag['items']} the same; "
        + "; ".join(f"{x['from']} to {x['to']} {x['items']}" for x in ag["pairs"])
        + ". ADR-0018 labels: "
        + "; ".join(f"{r['role']} {r['direction']} {r['items']} ({r['issuers']} issuers)"
                    for r in s["direction_labels_adr0018"])
        + ".",
        "",
    ]  # fmt: skip


def replay_report(name: str = "replay") -> dict:
    # Logged to the p2 ledger (CLAUDE.md rule 2): registered before the run, completed once with
    # its verdict; a rerun of the same trial is not a new trial. p2's DSR and PBO need a return
    # series and do not apply to one replayed event; the ledger keeps the trial count.
    cfg = REPLAYS[name]
    trial = cfg["trial"]
    ledger = Ledger()
    # v2 on: the inputs are hashed at registration and checked before completion. v1 registered
    # no hash; its report stays as first written.
    hashed = cfg["items"] is not None
    if trial not in {e["trial_id"] for e in ledger.events()}:
        params = {"thesis": cfg["thesis"], "masked": "strong" if "labels" in cfg else False}
        if hashed:
            params["inputs_sha256"] = replay.load_inputs(thesis_name=cfg["thesis"],
                                                         items_name=cfg["items"])[2]  # fmt: skip
        ledger.register("p4_replay", "p4", cfg["hypothesis"], params=params,
                        trial_id=trial)  # fmt: skip
    labels = cfg.get("labels", "amendment_direction")
    al, s = replay.run(thesis_name=cfg["thesis"], alerts_name=cfg["alerts"],
                       items_name=cfg["items"], labels_name=labels)  # fmt: skip
    if hashed:  # not in v1's report, which stays as first written
        s["falsifier_by_type"] = replay.falsifier_by_type(al)
    if cfg["thesis"] == "standard_v3":  # ADR-0018: label counts and the sensitivity
        s["direction_labels"] = replay.direction_counts(s["event"], labels)
        s["sensitivity_unclear_as_distress"] = replay.unclear_as_distress(
            cfg["thesis"], cfg["items"], labels
        )
    if labels == STRONG_LABELS:  # ADR-0019: the probe, and labels against ADR-0018's
        pr = json.loads(probe_path().read_text())
        s["strongmask_probe"] = {k: pr[k] for k in ("level", "standard", "levels")}
        s["event_label_agreement"] = replay.label_agreement(
            "amendment_direction", STRONG_LABELS, s["event"]["cik"]
        )
        s["direction_labels_adr0018"] = replay.direction_counts(s["event"])
    digest = s.pop("inputs_sha256") if not hashed else s["inputs_sha256"]
    registered = ledger.trial(trial)["params"].get("inputs_sha256")
    if hashed and registered != digest:
        raise RuntimeError(f"{trial}: inputs differ from those registered ({registered})")
    e, ev, ct, ot = s["event"], s["event_issuer"], s["control_issuer"], s["others"]
    rel = list(alerts.RELEVANT)
    n_rel = lambda d: sum(d[r] for r in rel)  # noqa: E731
    first = ev["first_relevant_days_before"]
    # Expectations pre-registered in ADR-0015 before this ran; reported as they come out.
    s["expectations"] = {
        "E1 event issuer alerted >= 90 days before": first is not None and first >= 90,
        "E2 control has fewer relevant alerts": n_rel(ct) < n_rel(ev),
        "E3 at most 13 of 28 others alerted": ot["issuers_with_alert"]["any_relevant"] <= 13,
        "E4 contradiction at >= 1 in 3 issuers": s["issuers_with_contradiction"] >= 10,
    }

    def dash(x):  # 0 days is a real value, None is "no alert"
        return "—" if x is None else x

    def known(cov):
        return "; ".join(f"`{r['premise']}` {r['true'] + r['false']} of "
                         f"{r['true'] + r['false'] + r['unknown']}" for r in cov)  # fmt: skip

    if ledger.trial(trial)["status"] == "register":  # complete once, even after a crash
        failed = [k for k, ok in s["expectations"].items() if not ok]
        ledger.complete(trial, metrics={"expectations": s["expectations"],
                                        "verdict": "failed: " + ", ".join(failed)
                                        if failed else "passed"},
                        inputs_hash=digest if hashed else None)  # fmt: skip
    s["ledger_trial"] = trial
    out = ROOT / "reports" / "p4" / name
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(s, indent=1, default=str) + "\n")
    lines = [
        f"# {cfg['title']}",
        "",
        f"Event (ADR-0013 rule): issuer {e['cik']}, 8-K Item 1.03 filed {e['filed']}; control "
        f"issuer {e['control_cik']}. Facts: those extracted from documents available in the 24 "
        "months before the event; alerts computed at each document date from facts known then.",
        "",
        f"Thesis `{s['thesis']}`, the same for every issuer: "
        + "; ".join(f"`{k}`: `{v}`" for k, v in s["premises"].items())
        + f"; falsifier events: {', '.join(s['falsifiers'])}.",
        "",
        "## Entity resolution",
        "",
        "| Kind | Facts | Entities | Merged | Contradictions |",
        "|---|---|---|---|---|",
        *[
            f"| {r['kind']} | {r['facts']} | {r['entities']} | {r['merged']} | "
            f"{r['contradictions']} |"
            for r in s["entities"]
        ],
        "",
        "## Premise coverage",
        "",
        "Checkpoints (one per document date per issuer) at which each premise could be "
        "evaluated. Unknown: no period in the last 200 days had every metric it needs.",
        "",
        "| Premise | True | False | Unknown | Issuers ever known (of 30) |",
        "|---|---|---|---|---|",
        *[
            f"| {r['premise']} | {r['true']} | {r['false']} | {r['unknown']} | "
            f"{r['issuers_ever_known']} |"
            for r in s["premise_coverage"]
        ],
        "",
        f"Known at, of all checkpoints: event issuer {known(s['premise_coverage_event'])}; "
        f"control {known(s['premise_coverage_control'])}.",
        "",
        "## Alerts",
        "",
        "| Issuer | " + " | ".join(alerts.RULES) + " | First relevant alert, days before event |",
        "|---|" + "---|" * (len(alerts.RULES) + 1),
        *[
            f"| {name} {d['cik']} | "
            + " | ".join(str(d[r]) for r in alerts.RULES)
            + f" | {dash(d['first_relevant_days_before'])} |"
            for name, d in (("event", ev), ("control", ct))
        ],
        f"| other {ot['n']} issuers (total) | "
        + " | ".join(str(ot["alerts"][r]) for r in alerts.RULES)
        + " | — |",
        "",
        "Other issuers with at least one alert: "
        + ", ".join(f"{k} {v} of {ot['n']}" for k, v in ot["issuers_with_alert"].items())
        + ".",
        "",
        *(
            [
                "Falsifier alerts by event type: "
                + "; ".join(
                    f"{r['role']} {r['type']} {r['alerts']} ({r['issuers']} issuers)"
                    for r in s["falsifier_by_type"]
                )
                + ".",
                "",
            ]
            if "falsifier_by_type" in s
            else []
        ),  # fmt: skip
        *(
            [
                "Covenant-amendment direction labels (ADR-0018): "
                + "; ".join(
                    f"{r['role']} {r['direction']} {r['items']} ({r['issuers']} issuers)"
                    for r in s["direction_labels"]
                )
                + ". Sensitivity, unclear counted as distress (does not change the verdict): "
                f"{s['sensitivity_unclear_as_distress']['others_with_relevant_alert']} of "
                f"{s['sensitivity_unclear_as_distress']['of']} other issuers alerted.",
                "",
            ]
            if "direction_labels" in s
            else []
        ),  # fmt: skip
        *(strong_lines(s) if "strongmask_probe" in s else []),
        f"## Pre-registered expectations ({cfg['adr']})",
        "",
        "| Expectation | Met |",
        "|---|---|",
        *[f"| {k} | {'yes' if v else 'no'} |" for k, v in s["expectations"].items()],
        "",
        "## Timeline, event and control",
        "",
        "| Date | Days before | Issuer | Rule | Key | Detail |",
        "|---|---|---|---|---|---|",
        *[
            f"| {r['fired_at']} | {r['days_before_event']} | {r['role']} | {r['rule']} | "
            f"{r['key']} | {r['detail']} |"
            for r in s["timeline"]
        ],
    ]
    (out / "summary.md").write_text("\n".join(lines) + "\n")
    return s


MASKED_TRIAL = "p4-replay-standard-masked"  # trial 2 of family p4_replay (ADR-0016)


def masked_extract(dry_run: bool = False) -> dict:
    """Re-extract the event and control issuers' window documents with names, tickers and years
    masked (ADR-0016); the other 28 issuers keep their unmasked facts."""
    load_env()
    f = sec_fetcher()
    chosen = issuers.load_issuers()
    event, t, window = replay_setup(f, chosen)
    ciks = [event["cik"], event["control_cik"]]
    all_jobs, masking, real, probe_text = [], [], {}, {}
    for cik in ciks:
        docs = [load_document(f, r) for _, r in window[window["cik"] == cik].iterrows()]
        m = issuer_masker(f, cik, [d["text"] for d in docs])
        masked = []
        for d in docs:
            real[d["accn"]] = d["report_date"]
            md = {**d, "text": m(d["text"]),
                  "report_date": mask.shift_years(str(d["report_date"])),
                  "filed": mask.shift_years(d["filed"])}  # fmt: skip
            assert m.residual(md["text"]) == 0, f"{cik} {d['accn']}: identifier left after masking"
            masked.append(md)
        jobs, _ = jobs_for(masked)
        all_jobs += jobs
        probe_text[cik] = (max((j["section"].text for j in jobs), key=len), m, docs)
        # Counts only: the masked words themselves would name the issuer in a tracked report.
        masking.append({"cik": cik, "role": replay.role(cik, event), "documents": len(docs),
                        "calls": len(jobs), "name_words": len(m.words),
                        "tickers": len(m.symbols), "defined_terms": len(m.defined)})  # fmt: skip
    head = {"step": "masked", "year_shift": mask.YEAR_SHIFT, "masking": masking}
    if dry_run:
        return {**head, "dry_run": True, "calls_planned": len(all_jobs)}
    t0 = time.monotonic()
    items, calls = extract.run_jobs(all_jobs)
    for it in items:
        it.update(mask.unshift_item(it))
        it["report_date"] = real[it["accn"]]
    added = write_facts(items, "masked", "masked_facts", rebuild=True)
    for row in masking:
        row["probe"] = identify(row["cik"], *probe_text[row["cik"]])
    c = pd.DataFrame(calls)
    return {**head, "calls": len(c), "calls_failed": int((~c["ok"]).sum()),
            "calls_from_cache": int(c["cached"].sum()), "cost_usd_list_price":
            round(float(c["cost_usd"].fillna(0).sum()), 2),
            "wall_seconds": round(time.monotonic() - t0), "facts_added": added}  # fmt: skip


def masked_report(x: dict) -> dict:
    """Replay with the event and control issuers' facts from the masked extraction and the other
    28 issuers' facts unchanged; expectations M1-M4 of ADR-0016, logged as a ledger trial."""
    unmasked = json.loads((ROOT / "reports" / "p4" / "replay" / "summary.json").read_text())
    ciks = [r["cik"] for r in x["masking"]]
    f = store.read_facts("facts")
    keep = f[~f["subject"].str.split(":").str[0].astype(int).isin(ciks)]
    both = pd.concat([keep, store.read_facts("masked_facts")], ignore_index=True)
    store.facts_path("masked_replay").unlink(missing_ok=True)
    store.append_facts(both, "masked_replay")
    _, s = replay.run("masked_replay", alerts_name="alerts_masked")
    s.pop("inputs_sha256")  # ADR-0016 registered no inputs hash
    rel = list(alerts.RELEVANT)
    n_rel = lambda d: sum(d[r] for r in rel)  # noqa: E731
    ev, ct = s["event_issuer"], s["control_issuer"]
    first = ev["first_relevant_days_before"]
    probes = [r.get("probe", {}) for r in x["masking"]]
    # Expectations pre-registered in ADR-0016 before this ran; reported as they come out.
    s["expectations"] = {
        "M1 event issuer alerted >= 90 days before (masked)": first is not None and first >= 90,
        "M2 control has fewer relevant alerts (masked)": n_rel(ct) < n_rel(ev),
        "M3 event issuer keeps >= half its unmasked relevant alerts":
            2 * n_rel(ev) >= n_rel(unmasked["event_issuer"]),
        "M4 probe names neither issuer": all(p.get("ok") and not p["named_issuer"]
                                             for p in probes),
    }  # fmt: skip
    s["masking"], s["extraction"] = x["masking"], {k: v for k, v in x.items() if k != "masking"}
    s["unmasked"] = {"event_issuer": unmasked["event_issuer"],
                     "control_issuer": unmasked["control_issuer"]}  # fmt: skip
    failed = [k for k, v in s["expectations"].items() if not v]
    s["verdict"] = "failed: " + ", ".join(failed) if failed else "passed"
    ledger = Ledger()
    if ledger.trial(MASKED_TRIAL)["status"] == "register":  # complete once
        ledger.complete(MASKED_TRIAL, metrics={"expectations": s["expectations"],
                                               "verdict": s["verdict"]})  # fmt: skip
    s["ledger_trial"] = MASKED_TRIAL
    out = ROOT / "reports" / "p4" / "replay_masked"
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(s, indent=1, default=str) + "\n")

    def row(label, d):
        days = d["first_relevant_days_before"]
        return (f"| {label} | {n_rel(d)} | {d['falsifier']} | {d['premise_breach']} | "
                f"{d['commitment_at_risk']} | {d['contradiction']} | "
                f"{'—' if days is None else days} |")  # fmt: skip

    lines = [
        "# p4 replay with masked inputs (ADR-0016)",
        "",
        f"Event issuer {ev['cik']} and control {ct['cik']} re-extracted from their window "
        f"documents with names, tickers and subsidiary abbreviations replaced and every year "
        f"shifted by {x['year_shift']}; extracted dates shifted back. The other 28 issuers keep "
        "their unmasked facts, so E3 and E4 are not retested. Same thesis, rules and checkpoints "
        "as the unmasked replay ([report](../replay/summary.md)).",
        "",
        "## Masking and extraction",
        "",
        "| Issuer | Role | Documents | Calls | Name words | Tickers | Abbreviations | "
        "Probe named issuer | Probe confidence | Probe guessed real year |",
        "|---|---|---|---|---|---|---|---|---|---|",
        *[
            f"| {r['cik']} | {r['role']} | {r['documents']} | {r['calls']} | {r['name_words']} | "
            f"{r['tickers']} | {r['defined_terms']} | {r.get('probe', {}).get('named_issuer')} | "
            f"{r.get('probe', {}).get('confidence')} | "
            f"{r.get('probe', {}).get('real_year_guessed')} |"
            for r in x["masking"]
        ],
        "",
        f"Calls {x['calls']}, failed {x['calls_failed']}, list-price cost "
        f"${x['cost_usd_list_price']}, facts {x['facts_added']}.",
        "",
        "## Alerts, unmasked against masked",
        "",
        "| Issuer | Relevant | Falsifier | Premise breach | Commitment at risk | "
        "Contradiction | First relevant, days before event |",
        "|---|---|---|---|---|---|---|",
        row("event, unmasked", unmasked["event_issuer"]),
        row("event, masked", ev),
        row("control, unmasked", unmasked["control_issuer"]),
        row("control, masked", ct),
        "",
        "## Expectations (ADR-0016, written before the run)",
        "",
        *[f"- {k}: **{'yes' if v else 'no'}**" for k, v in s["expectations"].items()],
        "",
        f"Ledger trial `{MASKED_TRIAL}`: {s['verdict']}.",
        "",
        "## Timeline, event and control (masked)",
        "",
        "| Role | CIK | Fired | Days before event | Rule | Detail |",
        "|---|---|---|---|---|---|",
        *[
            f"| {r['role']} | {r['cik']} | {r['fired_at']} | {r['days_before_event']} | "
            f"{r['rule']} | {r['detail']} |"
            for r in s["timeline"]
        ],
    ]
    (out / "summary.md").write_text("\n".join(lines) + "\n")
    return s


def identify(cik: int, text: str, m: mask.Masker, docs: list[dict],
             retry_failed: bool = False) -> dict:  # fmt: skip
    """Identification probe on the longest masked section (ADR-0016). Only whether the guess
    names the issuer is reported; the guessed name stays in the LLM cache under ``data/``."""
    r = llm.call(ID.TASK, ID.VERSION, ID.SYSTEM, ID.TEMPLATE.format(text=text), ID.SCHEMA,
                 f"{cik}#probe", retry_failed=retry_failed)  # fmt: skip
    if not r.ok:
        return {"ok": False}
    guess = r.output["company"].lower()
    years = {pd.Timestamp(d["report_date"]).year for d in docs if d["report_date"]}
    return {"ok": True, "named_issuer": any(w.lower() in guess for w in m.words),
            "confidence": r.output["confidence"],
            "real_year_guessed": r.output["fiscal_year"] in years}  # fmt: skip


def confound_report() -> dict:
    """Pilot-issuer confound check of the replay (``confound`` module); no LLM call."""
    load_env()
    f = sec_fetcher()
    chosen = issuers.load_issuers()
    event, t, window = replay_setup(f, chosen)
    facts = resolve.resolve(store.read_facts("facts"))
    pil = set(issuers.pilot(chosen)["cik"].astype(int))
    texts: dict[int, list[str]] = {}
    for _, r in window.iterrows():
        d = load_document(f, r)
        texts.setdefault(int(r["cik"]), []).extend(
            s.text for s in sections.split(d["text"], d["form"])[0]
        )
    # An amendment can fire as a falsifier if dated up to max_age_days before a checkpoint.
    lo = t.tz_convert(None) - WINDOW - pd.Timedelta(days=theses.load().max_age_days)
    table = confound.scan(texts, facts, lo, t.tz_convert(None))
    al = pd.read_parquet(replay.alerts_path())
    rel = al[al["rule"] == "falsifier"].groupby("cik").size()
    table["falsifier_alerts"] = table["cik"].map(rel).fillna(0).astype(int)
    table["role"] = table["cik"].map(lambda c: replay.role(c, event))
    table["pilot"] = table["cik"].isin(pil)
    tuned = store.read_facts("pilot_facts")["doc_id"].unique()
    ev_al = al[(al["cik"] == event["cik"]) & al["rule"].isin(alerts.RELEVANT)]
    from_tuned = int(ev_al["doc_ids"].map(lambda ds: any(d in tuned for d in ds)).sum())
    s = {"step": "confound", "event_cik": event["cik"], "control_cik": event["control_cik"],
         "amendment_dates_from": str(lo.date()), "yield": confound.yield_by_group(
             facts, pil).to_dict("records"),
         "event_relevant_alerts": len(ev_al), "event_alerts_from_tuning_documents": from_tuned,
         "issuers": table.sort_values(["role", "cik"]).to_dict("records")}  # fmt: skip
    out = ROOT / "reports" / "p4" / "confound"
    out.mkdir(parents=True, exist_ok=True)
    (out / "summary.json").write_text(json.dumps(s, indent=1, default=str) + "\n")
    cols = ["cik", "role", "pilot", "amend_sentences", "amend_sentences_in_window",
            "covenant_amendment_facts", "falsifier_alerts"]  # fmt: skip
    lines = [
        "# p4 replay: pilot-issuer confound check",
        "",
        "The extraction prompt was tuned on the five pilot issuers, which include the event "
        "issuer but not the control. Checks, no LLM call (Design 05 §7.1):",
        "",
        f"- Event-issuer relevant alerts from the documents the prompt was tuned on: "
        f"{from_tuned} of {len(ev_al)}.",
        "- Yield, median per issuer:",
        "",
        "| group | issuers | facts | documents | facts per document |",
        "|---|---|---|---|---|",
        *[
            f"| {r['group']} | {r['issuers']} | {r['facts']} | {r['docs']} | {r['facts_per_doc']} |"
            for r in s["yield"]
        ],
        "",
        "- Recall proxy for `covenant_amendment`: sentences in the extracted sections that "
        "mention an amendment or waiver of a credit agreement, facility, indenture or covenant "
        f"(each distinct sentence once), and those stating a date from {s['amendment_dates_from']}"
        " on (early enough to fire in the window). A keyword proxy: it bounds a miss, it does "
        "not measure recall.",
        "",
        "| " + " | ".join(cols) + " |",
        "|" + "---|" * len(cols),
        *["| " + " | ".join(str(r[c]) for c in cols) + " |" for r in s["issuers"]],
    ]
    (out / "summary.md").write_text("\n".join(lines) + "\n")
    return s


def summarise(chosen, docs_log, calls, items, wall, added) -> dict:
    c = pd.DataFrame(calls)
    by_kind = pd.Series([i["kind"] for i in items]).value_counts().to_dict() if items else {}
    wanted = sum(len(d["found"]) + len(d["missing"]) for d in docs_log)
    return {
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
        "sections_truncated": int(c["truncated"].sum()) if len(c) else 0,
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
    out = ROOT / "reports" / "p4" / s["step"]
    out.mkdir(parents=True, exist_ok=True)
    keep = {k: v for k, v in s.items() if k != "per_call"}
    keep["per_call"] = [{k: v for k, v in r.items() if k not in ("cached", "error")}
                        for r in s["per_call"]]  # fmt: skip
    (out / "summary.json").write_text(json.dumps(keep, indent=1, default=str) + "\n")
    ret = s["items_returned"] or 1
    title = {"pilot": "extraction pilot", "full": "extraction, 30 issuers"}[s["step"]]
    lines = [
        f"# p4 {title}",
        "",
        f"Template `{s['template']}`, model {', '.join(s['model'])}; documents known at "
        f"{pd.Timestamp(s['as_of']).tz_convert('America/New_York').date()} (ADR-0013).",
        "",
    ]
    if s.get("event"):
        e = s["event"]
        lines += [f"Replay event (ADR-0013 rule): issuer {e['cik']}, 8-K Item 1.03 filed "
                  f"{e['filed']}; control issuer {e['control_cik']}. Documents: the "
                  f"{s['window_months']} months before it.", ""]  # fmt: skip
    if s.get("stopped"):
        lines += [f"**Run stopped:** {s['stopped']}.", ""]
    lines += [
        "| Measure | Value |",
        "|---|---|",
        f"| Issuers | {len(s['issuers'])} |",
        f"| Documents | {len(s['documents'])} |",
        f"| Sections found / looked for | {s['sections_found']} / {s['sections_wanted']} |",
        f"| Sections cut at the length cap | {s['sections_truncated']} |",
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
    ]
    if s["step"] == "pilot":
        lines += ["| Issuer (CIK) | Form | Sections found | Missing |", "|---|---|---|---|"]
        for d in s["documents"]:
            lines.append(f"| {d['cik']} | {d['form']} | {', '.join(d['found']) or '—'} | "
                         f"{', '.join(d['missing']) or '—'} |")  # fmt: skip
    else:
        docs = pd.DataFrame(s["documents"])
        docs["n_found"] = docs["found"].str.len()
        docs["n_wanted"] = docs["n_found"] + docs["missing"].str.len()
        g = docs.groupby("form").agg(documents=("accn", "size"), found=("n_found", "sum"),
                                     wanted=("n_wanted", "sum"))  # fmt: skip
        lines += ["| Form | Documents | Sections found / looked for |", "|---|---|---|"]
        lines += [f"| {k} | {r.documents} | {r.found} / {r.wanted} |" for k, r in g.iterrows()]
    (out / "summary.md").write_text("\n".join(lines) + "\n")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--step", default="pilot",
        choices=["pilot", "full", "sample", "precision", "replay", "replay_v2", "replay_v3",
                 "direction_pilot", "direction", "strongmask_probe", "strong_direction",
                 "replay_v3_strong", "confound", "masked"],
        help="sample: labelling sheet; precision: score the two label files; replay: alerts; "
        "replay_v2: replay with ADR-0017's dating rule; direction_pilot, direction: "
        "covenant-amendment direction labels (ADR-0018); replay_v3: replay with directed "
        "amendments; strongmask_probe, strong_direction, replay_v3_strong: the "
        "stronger-masking check of v3 (ADR-0019); confound: pilot-issuer check of the "
        "replay; masked: masked re-extraction and replay",
    )  # fmt: skip
    ap.add_argument(
        "--retry-failed", action="store_true",
        help="re-send calls cached as failed (e.g. after a rate limit or timeout)",
    )  # fmt: skip
    ap.add_argument(
        "--dry-run", action="store_true", help="full, masked: list documents and calls only"
    )
    args = ap.parse_args()
    simple = {"sample": label_sample, "precision": precision_report, "replay": replay_report,
              "replay_v2": lambda: replay_report("replay_v2"),
              "replay_v3": lambda: replay_report("replay_v3"),
              "direction_pilot": lambda: direction_labels(True, args.retry_failed),
              "direction": lambda: direction_labels(False, args.retry_failed),
              "strongmask_probe": lambda: strongmask_probe(args.retry_failed),
              "strong_direction": lambda: strong_direction(args.retry_failed),
              "replay_v3_strong": lambda: replay_report("replay_v3_strong"),
              "confound": confound_report}  # fmt: skip
    if args.step in simple:
        s = simple[args.step]()
        print(json.dumps(s, indent=1, default=str))
        return
    if args.step == "masked":
        if not args.dry_run:
            ledger = Ledger()
            if MASKED_TRIAL not in {e["trial_id"] for e in ledger.events()}:
                ledger.register("p4_replay", "p4", "the replay's event and control alerts survive "
                                "masked inputs (ADR-0016 M1-M4)",
                                params={"thesis": "standard", "masked": True,
                                        "year_shift": mask.YEAR_SHIFT},
                                trial_id=MASKED_TRIAL)  # fmt: skip
        x = masked_extract(dry_run=args.dry_run)
        s = x if args.dry_run else masked_report(x)
        print(json.dumps({k: v for k, v in s.items() if k != "timeline"}, indent=1, default=str))
        return
    if args.step == "pilot":
        s = pilot(retry_failed=args.retry_failed)
    else:
        s = full(retry_failed=args.retry_failed, dry_run=args.dry_run)
    if not s.get("dry_run"):
        write_report(s)
    print(json.dumps({k: v for k, v in s.items() if k not in ("per_call", "documents")},
                     indent=1, default=str))  # fmt: skip


if __name__ == "__main__":
    main()
