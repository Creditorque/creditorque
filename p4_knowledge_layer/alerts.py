"""Alert rules (Design 05 §6, ADR-0015), run at every date a new document of an issuer becomes
available, on the facts known at that date only.

Rules, each firing once per thing it is about:

- ``premise_breach``: a thesis premise evaluates false where at the previous checkpoint it was
  true or unknown.
- ``falsifier``: a thesis falsifier event is recorded for the first time, dated at most
  ``max_age_days`` before the checkpoint; with ``require_stated_date_in`` (ADR-0017), an event
  from those forms needs a date stated in the text (``form`` and ``date_stated`` columns);
  with ``require_direction`` (ADR-0018), an event of those types needs one of the listed
  direction labels (``direction`` column, ``direction.attach``).
- ``commitment_at_risk``: a ceiling commitment (leverage or debt target) is due within
  ``HORIZON_DAYS`` and the latest figure is more than ``GAP`` above the target.
- ``contradiction``: one metric entity (issuer, metric, period) gets values more than
  ``resolve.TOL`` apart.

``fired_at`` is the checkpoint, the ``available_at`` of the document that made the rule fire.
"""

from __future__ import annotations

import pandas as pd

from p4_knowledge_layer import resolve, store, theses

HORIZON_DAYS = 183  # two quarters (Design 05 §6)
GAP = 0.10  # Design 05 §6: off target by more than 10 %
CEILING = ("net_leverage", "gross_leverage", "total_debt", "net_debt")  # a target is a maximum
RULES = ("premise_breach", "falsifier", "commitment_at_risk", "contradiction")
RELEVANT = ("premise_breach", "falsifier", "commitment_at_risk")  # contradiction is data quality


def _alert(cik, rule, key, t, detail, fact_ids, docs):
    return {"cik": cik, "rule": rule, "key": key, "fired_at": t, "detail": detail,
            "fact_ids": list(fact_ids), "doc_ids": sorted(set(docs))}  # fmt: skip


def _fmt(vals: dict) -> str:
    return ", ".join(f"{k} {v:,.2f}" for k, v in vals.items())


def _commitments(known, metrics, t, seen, cik, docs):
    c = known[(known["kind"] == "commitments") & known["unit"].isin(CEILING)]
    c = c[c["value"].notna() & c["valid_to"].notna()]
    out = []
    for r in c.sort_values("recorded_at").to_dict("records"):
        days = (r["valid_to"] - t.tz_convert(None)).days
        if r["entity_id"] in seen or not 0 <= days <= HORIZON_DAYS:
            continue
        m = metrics[metrics["predicate"] == r["unit"]].sort_values("period")
        if m.empty:
            continue
        last = m.iloc[-1]
        if last["value"] > r["value"] * (1 + GAP):
            seen.add(r["entity_id"])
            detail = (f"{r['unit']} {last['value']:,.2f} at {last['period'].date()} vs target "
                      f"{r['value']:,.2f} by {r['valid_to'].date()}")  # fmt: skip
            ids = [r["fact_id"], last["fact_id"]]
            out.append(_alert(cik, "commitment_at_risk", r["entity_id"], t, detail, ids,
                              [docs[i] for i in ids]))  # fmt: skip
    return out


def run_issuer(
    facts: pd.DataFrame, cik: int, thesis: theses.Thesis, until, log: list | None = None
) -> pd.DataFrame:
    """Alerts for one issuer from its resolved facts, at each checkpoint before ``until``.
    ``log``, if given, receives (cik, checkpoint, premise id, status) for every evaluation."""
    until = store._utc(until)
    f = facts[(facts["issuer"] == cik) & (facts["recorded_at"] < until)]
    docs = dict(zip(f["fact_id"], f["doc_id"], strict=True))
    status = {p["id"]: None for p in thesis.premises}
    seen: set[str] = set()
    out = []
    for t in sorted(f["recorded_at"].unique()):
        known = store.facts_known_at(f, t)
        assert (known["recorded_at"] <= t).all()  # point in time (Design 05 §10)
        metrics = resolve.metric_entities(known)
        for p in thesis.premises:
            ok, period, vals, ids = theses.premise_at(p["test"], metrics, t, thesis.max_age_days)
            if ok is False and status[p["id"]] is not False:
                detail = f"{p['test']} false at {period.date()}: {_fmt(vals)}"
                out.append(_alert(cik, "premise_breach", p["id"], t, detail, ids,
                                  [docs[i] for i in ids]))  # fmt: skip
            status[p["id"]] = ok
            if log is not None:
                log.append((cik, t, p["id"], ok))
        ev = known[known["predicate"].isin([f"event:{e}" for e in thesis.falsifiers])]
        # A filing also recounts old history; only an event dated within the staleness limit
        # is news.
        ev = ev[ev["valid_from"] >= t.tz_convert(None) - pd.Timedelta(days=thesis.max_age_days)]
        if thesis.require_stated_date_in:  # ADR-0017: no stated date in a periodic report
            ev = ev[~(ev["form"].isin(thesis.require_stated_date_in) & ~ev["date_stated"])]
        for typ, keep in thesis.require_direction.items():  # ADR-0018: directed falsifiers
            ev = ev[(ev["predicate"] != f"event:{typ}") | ev["direction"].isin(keep)]
        for r in ev.sort_values(["recorded_at", "fact_id"]).to_dict("records"):
            if r["entity_id"] in seen:  # one event found in two sections fires once
                continue
            seen.add(r["entity_id"])
            detail = f"{r['predicate'][6:]} dated {r['valid_from'].date()}"
            out.append(_alert(cik, "falsifier", r["entity_id"], t, detail, [r["fact_id"]],
                              [r["doc_id"]]))  # fmt: skip
        out += _commitments(known, metrics, t, seen, cik, docs)
        bad = metrics[metrics["contradiction"] & ~metrics["entity_id"].isin(seen)]
        for r in bad.to_dict("records"):
            seen.add(r["entity_id"])
            g = known[known["entity_id"] == r["entity_id"]]
            detail = (f"{r['predicate']} at {r['period'].date()}: values {r['lo']:,.2f} to "
                      f"{r['hi']:,.2f} in {r['n_docs']} document(s)")  # fmt: skip
            out.append(_alert(cik, "contradiction", r["entity_id"], t, detail, g["fact_id"],
                              g["doc_id"]))  # fmt: skip
    cols = ["cik", "rule", "key", "fired_at", "detail", "fact_ids", "doc_ids"]
    return pd.DataFrame(out, columns=cols)
