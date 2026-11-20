"""Point-in-time replay of the ADR-0013 event (Design 05 §7, ADR-0015).

Every issuer's alerts are computed at each date one of its documents became available, from the
facts known at that date, up to the event's availability time. The event issuer is compared
with the control issuer and with the other 28 issuers (the false-alarm base rate). The facts
come from the full extraction, which read only documents available before the event; the
assertions below check that no fact or alert is dated at or after it.
"""

from __future__ import annotations

import dataclasses
import hashlib
import json
from pathlib import Path

import pandas as pd

from common.store import data_root
from p4_knowledge_layer import alerts, direction, extract, resolve, store, theses

FULL = Path(__file__).parents[1] / "reports" / "p4" / "full" / "summary.json"


def alerts_path(name: str = "alerts"):
    return data_root() / "p4" / "replay" / f"{name}.parquet"


def event_and_issuers() -> tuple[dict, list[int]]:
    """The event and issuers recorded by the full step (``--step full``)."""
    s = json.loads(FULL.read_text())
    return s["event"], [int(x["cik"]) for x in s["issuers"]]


def role(cik: int, event: dict) -> str:
    return {event["cik"]: "event", event["control_cik"]: "control"}.get(cik, "other")


SPAN = direction.SPAN  # the source span: unique per event item


def date_provenance(facts: pd.DataFrame, items: pd.DataFrame) -> pd.DataFrame:
    """Attach ``form`` and ``date_stated`` (the event's date was stated in the text, not the
    report-date fallback of ``extract.items_to_facts``) to the facts (ADR-0017). The store
    keeps neither; they come from the extracted items, joined on the source span, which is
    unique per event item. Non-event rows get ``date_stated`` True (the rule reads events only).
    """
    ev = items[items["kind"] == "events"]
    ev = ev.assign(doc_id=ev["accn"], predicate="event:" + ev["type"],
                   date_stated=ev["date"].map(extract._date).notna())  # fmt: skip
    if ev.duplicated(SPAN).any():
        raise ValueError("event items: source span not unique")
    forms = items.drop_duplicates("accn").set_index("accn")["form"]
    out = facts.merge(ev[SPAN + ["date_stated"]], on=SPAN, how="left")
    is_event = out["predicate"].str.startswith("event:")
    if out.loc[is_event, "date_stated"].isna().any():
        raise ValueError("an event fact has no matching extracted item")
    out["date_stated"] = out["date_stated"].fillna(True).astype(bool)
    out["form"] = out["doc_id"].map(forms)
    return out


def load_inputs(
    facts_name: str = "facts",
    thesis_name: str = "standard",
    items_name: str | None = None,
    labels_name: str = "amendment_direction",
) -> tuple[pd.DataFrame, theses.Thesis, str]:
    """Resolved facts, thesis and a hash of everything the alerts depend on: fact ids, the
    event provenance, the direction labels (ADR-0018), the thesis file, the alert parameters
    and the event (ADR-0017). ``labels_name``: the direction labels file (ADR-0019 adds a
    strongly masked one)."""
    th = theses.load(thesis_name)
    raw = store.read_facts(facts_name)
    if th.require_stated_date_in:
        items = pd.read_parquet(data_root() / "p4" / f"{items_name}.parquet")
        raw = date_provenance(raw, items)
    if th.require_direction:
        raw = direction.attach(raw, pd.read_parquet(direction.labels_path(labels_name)))
    event, _ = event_and_issuers()
    cols = [c for c in ("fact_id", "form", "date_stated", "direction") if c in raw.columns]
    blob = json.dumps({
        "facts": sorted(map(list, raw[cols].astype(str).itertuples(index=False))),
        "thesis": (theses.HERE / f"{thesis_name}.toml").read_text(),
        "params": [alerts.HORIZON_DAYS, alerts.GAP, list(alerts.CEILING), resolve.TOL],
        "event": event,
    }, sort_keys=True)  # fmt: skip
    return resolve.resolve(raw), th, hashlib.sha256(blob.encode()).hexdigest()


def run(
    facts_name: str = "facts",
    thesis_name: str = "standard",
    alerts_name: str = "alerts",
    items_name: str | None = None,
    labels_name: str = "amendment_direction",
) -> tuple[pd.DataFrame, dict]:
    event, ciks = event_and_issuers()
    t = pd.Timestamp(event["available_at"])
    facts, th, digest = load_inputs(facts_name, thesis_name, items_name, labels_name)
    assert (facts["recorded_at"] < t).all(), "a fact was recorded at or after the event"
    log: list = []
    al = pd.concat([alerts.run_issuer(facts, c, th, t, log) for c in ciks], ignore_index=True)
    al["fired_at"] = pd.to_datetime(al["fired_at"], utc=True)
    assert (al["fired_at"] < t).all()
    al["role"] = al["cik"].map(lambda c: role(c, event))
    al["days_before_event"] = (t - al["fired_at"]).dt.days
    p = alerts_path(alerts_name)
    p.parent.mkdir(parents=True, exist_ok=True)
    al.to_parquet(p, index=False)
    return al, {**summarise(al, facts, event, ciks, th, log), "inputs_sha256": digest}


def premise_coverage(log: list) -> list[dict]:
    """Per premise: checkpoints at which it was true, false or unknown, and issuers ever known.
    Unknown means no recent period had every metric the premise needs."""
    d = pd.DataFrame(log, columns=["cik", "t", "premise", "ok"])
    d["state"] = d["ok"].map({True: "true", False: "false"}).fillna("unknown")
    out = []
    for p, g in d.groupby("premise"):
        n = g["state"].value_counts()
        known = int(g.loc[g["state"] != "unknown", "cik"].nunique())
        states = {k: int(n.get(k, 0)) for k in ("true", "false", "unknown")}
        out.append({"premise": p, **states, "issuers_ever_known": known})
    return out


def falsifier_by_type(al: pd.DataFrame) -> list[dict]:
    """Falsifier alerts per role and event type: alerts and issuers (added with ADR-0017)."""
    f = al[al["rule"] == "falsifier"]
    f = f.assign(type=f["detail"].str.split(" dated").str[0])
    g = f.groupby(["role", "type"]).agg(alerts=("key", "size"), issuers=("cik", "nunique"))
    return g.reset_index().to_dict("records")


def summarise(al: pd.DataFrame, facts: pd.DataFrame, event: dict, ciks, th, log) -> dict:
    counts = al.pivot_table(index="cik", columns="rule", values="key", aggfunc="size")
    counts = counts.reindex(index=ciks, columns=list(alerts.RULES)).fillna(0).astype(int)
    rel = al[al["rule"].isin(alerts.RELEVANT)]
    first = rel.groupby("cik")["days_before_event"].max()  # earliest alert = most days before

    def issuer(c):
        days = int(first[c]) if c in first else None
        return {"cik": c, **counts.loc[c].to_dict(), "first_relevant_days_before": days}

    others = [c for c in ciks if role(c, event) == "other"]
    with_rel = {r: int((counts.loc[others, r] > 0).sum()) for r in alerts.RELEVANT}
    with_rel["any_relevant"] = int(sum(c in first for c in others))
    return {
        "step": "replay",
        "event": event,
        "thesis": th.name,
        "premises": {p["id"]: p["test"] for p in th.premises},
        "falsifiers": th.falsifiers,
        "entities": resolve.summary(facts).to_dict("records"),
        "event_issuer": issuer(event["cik"]),
        "control_issuer": issuer(event["control_cik"]),
        "premise_coverage": premise_coverage(log),
        "premise_coverage_event": premise_coverage([x for x in log if x[0] == event["cik"]]),
        "premise_coverage_control": premise_coverage(
            [x for x in log if x[0] == event["control_cik"]]
        ),
        "issuers_with_contradiction": int((counts["contradiction"] > 0).sum()),
        "others": {
            "n": len(others),
            "issuers_with_alert": with_rel,
            "alerts": counts.loc[others].sum().to_dict(),
        },  # fmt: skip
        "timeline": [
            {
                k: (str(r[k].date()) if k == "fired_at" else r[k])
                for k in ("role", "cik", "fired_at", "days_before_event", "rule", "key", "detail")
            }
            for r in al[al["role"] != "other"].sort_values("fired_at").to_dict("records")
        ],  # fmt: skip
    }


def direction_counts(event: dict, labels_name: str = "amendment_direction") -> list[dict]:
    """Direction labels per role (ADR-0018): counts only, no text."""
    lab = pd.read_parquet(direction.labels_path(labels_name))
    lab = lab.assign(role=lab["cik"].map(lambda c: role(int(c), event)))
    g = lab.groupby(["role", "direction"]).agg(items=("cik", "size"), issuers=("cik", "nunique"))
    return g.reset_index().to_dict("records")


def unclear_as_distress(
    thesis_name: str, items_name: str, labels_name: str = "amendment_direction"
) -> dict:
    """ADR-0018's pre-registered sensitivity: E3's count when ``unclear`` amendments also count
    as falsifiers. Reported beside the verdict; it does not change it."""
    event, ciks = event_and_issuers()
    t = pd.Timestamp(event["available_at"])
    facts, th, _ = load_inputs(thesis_name=thesis_name, items_name=items_name,
                               labels_name=labels_name)  # fmt: skip
    wide = {k: [*v, "unclear"] for k, v in th.require_direction.items()}
    th = dataclasses.replace(th, require_direction=wide)
    others = [c for c in ciks if role(c, event) == "other"]
    n = sum(bool(alerts.run_issuer(facts, c, th, t)["rule"].isin(alerts.RELEVANT).any())
            for c in others)  # fmt: skip
    return {"others_with_relevant_alert": int(n), "of": len(others)}


def label_agreement(a_name: str, b_name: str, cik: int) -> dict:
    """Items of one issuer labelled the same in two label files (ADR-0019): counts only."""
    a, b = (pd.read_parquet(direction.labels_path(n)) for n in (a_name, b_name))
    m = a[a["cik"] == cik].merge(b, on=SPAN, suffixes=("_a", "_b"))
    pairs = m.groupby(["direction_a", "direction_b"]).size()
    rows = [{"from": i, "to": j, "items": int(n)} for (i, j), n in pairs.items()]
    return {"items": len(m), "same": int((m["direction_a"] == m["direction_b"]).sum()),
            "pairs": rows}  # fmt: skip
