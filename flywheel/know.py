"""Knowledge Engine (stage 1): what is known about each issuer at t (Design 08 §4).

v0 joins the financial facts known at t with the traces of this issuer's decisions resolved
by t. Facts keep the last HORIZON_Q + 1 known quarters per field, enough for every spec.
``spec_records`` is the other thing known at t: how each spec's live scores turned out.

Since ADR-0038 the engine also digests the PM's notes (``digest``) into skills, links and
views, and keeps a knowledge layer (``layer``): issuers, macro themes and market events,
linked by ``exposed_to`` records (issuer, theme); an event record names the theme it hits.
``reach`` follows the links from an event to the issuers it reaches. ``insights`` runs the
skills on the layer: one insight per firing, with the path of records that made it fire.
Every node, link and note is read through the same point-in-time cut as a fact.
"""

from __future__ import annotations

import json
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .contracts import Context, Insight, Question, Score, Skill, SpecRecord, Trace, View
from .kernel import HORIZON_Q, feature_at, labels, panel_dates
from .pit import AVAILABLE_AT
from .pm import NOTE
from .store import PITStore
from .world import EVENT, EXPOSED_TO, FINANCIAL_FIELDS

TRACE_FIELD = "trace"  # Learn stores traces in the PIT store under this field
# ... and one loss difference per resolved score under this one: ``period_end`` is the score's
# decision date, ``source_id`` is "score_outcome:<spec id>:<decision date>:<issuer>".
OUTCOME_FIELD = "score_outcome"
# ... and one outcome (1 = downgraded within the horizon) per resolved insight and per resolved
# view: "insight_outcome:<skill id>:<date>:<issuer>" and "view_outcome:<view id>".
INSIGHT_FIELD, VIEW_FIELD = "insight_outcome", "view_outcome"


def spec_records(store: PITStore, t: pd.Timestamp) -> dict[str, SpecRecord]:
    """Per spec, the live record known at t: the mean loss difference of each complete block
    of HORIZON_Q resolved decision dates, oldest first. One block is one label horizon, the
    judge's unit of evidence; dates that do not fill a block yet are left out."""
    view = store.as_of(t)
    view = view[view["field"] == OUTCOME_FIELD]
    out = {}
    for spec, g in view.groupby(view["source_id"].str.split(":").str[1].to_numpy()):
        dates = np.sort(g["period_end"].unique())
        block = np.searchsorted(dates, g["period_end"].to_numpy()) // HORIZON_Q
        means = g["value"].astype(float).groupby(block).mean()
        out[spec] = SpecRecord(spec, tuple(means.iloc[: len(dates) // HORIZON_Q]))
    return out


def contexts(store: PITStore, t: pd.Timestamp) -> dict[str, Context]:
    view = store.as_of(t)
    fin = view[view["field"].isin(FINANCIAL_FIELDS)].sort_values("period_end")
    fin = fin.groupby(["issuer", "field"]).tail(HORIZON_Q + 1)
    facts: dict[str, dict] = {}
    for (issuer, field), g in fin.groupby(["issuer", "field"], sort=False):
        rows = zip(g["period_end"], g["value"], g["source_id"], strict=True)
        facts.setdefault(issuer, {})[field] = [(p, float(v), s) for p, v, s in rows]
    tr = view[view["field"] == TRACE_FIELD]
    precedents: dict[str, list[Trace]] = {}
    for issuer, did, outcome, at in zip(
        tr["issuer"], tr["source_id"], tr["value"], tr["period_end"], strict=True
    ):
        trace = Trace(did.removeprefix(f"{TRACE_FIELD}:"), int(outcome), at)
        precedents.setdefault(issuer, []).append(trace)
    issuers = sorted(set(facts) | set(precedents))
    return {i: Context(t, i, facts.get(i, {}), precedents.get(i, [])) for i in issuers}


# --- PM notes, the knowledge layer and the playbook (ADR-0038) ---------------------------


@dataclass(frozen=True)
class Layer:
    """The knowledge layer known at one moment. ``links``: one row per ``exposed_to`` link
    (issuer, theme, source_id, available_at), published by the world or provided by the PM.
    ``events``: one row per market event (theme, day, source_id); an event ``hits`` its theme."""

    links: pd.DataFrame
    events: pd.DataFrame


def digest(view: pd.DataFrame) -> tuple[list[Skill], pd.DataFrame, list[View]]:
    """The PM's notes in ``view`` as typed records: the playbook (skills), the links the PM
    provided (columns as ``Layer.links``) and the views. Each keeps its note as its source."""
    skills, links, views = [], [], []
    rows = view[view["field"] == NOTE].sort_values("source_id")
    for text, at, sid in zip(rows["value"], rows[AVAILABLE_AT], rows["source_id"], strict=True):
        n = json.loads(text)
        if n["kind"] == "skill":
            cond = tuple(n["condition"]) if n["condition"] else None
            skills.append(Skill(n["id"], tuple(n["themes"]), n["within_q"], cond, n["action"], sid))
        elif n["kind"] == "link":
            links.append((n["issuer"], n["theme"], sid, at))
        elif n["kind"] == "view":
            views.append(View(n["id"], n["issuer"], at, n["stance"], n["reason"]))
        elif n["kind"] != "question":  # read by ``questions``
            raise ValueError(f"note {sid} has an unknown kind {n['kind']!r}")
    cols = ["issuer", "theme", "source_id", AVAILABLE_AT]
    return skills, pd.DataFrame(links, columns=cols), views


def questions(view: pd.DataFrame) -> list[Question]:
    """The PM's questions in ``view`` (ADR-0041): each a rule to test and the team the PM
    picked for it, with the note as its source."""
    out = []
    rows = view[view["field"] == NOTE].sort_values("source_id")
    for text, sid in zip(rows["value"], rows["source_id"], strict=True):
        n = json.loads(text)
        if n["kind"] == "question":
            cond = tuple(n["condition"]) if n["condition"] else None
            out.append(
                Question(n["id"], tuple(n["themes"]), n["within_q"], cond, tuple(n["team"]),
                         n["text"], sid)
            )  # fmt: skip
    return out


def layer(view: pd.DataFrame) -> Layer:
    """Nodes and links in ``view``: published exposures plus the PM's links, and events."""
    ex = view[view["field"] == EXPOSED_TO]
    published = pd.DataFrame(
        {
            "issuer": ex["issuer"].to_numpy(),
            "theme": ex["source_id"].str.split(":").str[2].to_numpy(),  # "link:<issuer>:<theme>"
            "source_id": ex["source_id"].to_numpy(),
            AVAILABLE_AT: ex[AVAILABLE_AT].to_numpy(),
        }
    )
    links = pd.concat([published, digest(view)[1]], ignore_index=True)
    ev = view[view["field"] == EVENT]
    events = pd.DataFrame(
        {
            "theme": ev["issuer"].to_numpy(),
            "day": ev[AVAILABLE_AT].to_numpy(),
            "source_id": ev["source_id"].to_numpy(),
        }
    )
    return Layer(links, events)


def themes(lay: Layer) -> dict[str, tuple[str, ...]]:
    """Each theme of the layer and the issuers linked to it, published or provided by the PM:
    what the risk model of Systematic Credit groups by (ADR-0042)."""
    return {th: tuple(sorted(set(g))) for th, g in lay.links.groupby("theme")["issuer"]}


def reach(lay: Layer, event_id: str, t: pd.Timestamp) -> list[tuple[str, tuple[str, str]]]:
    """The issuers an event reaches as known at t, each with its path: (event, link)."""
    ev = lay.events[(lay.events["source_id"] == event_id) & (lay.events["day"] <= t)]
    if ev.empty:
        return []
    hit = lay.links[(lay.links["theme"] == ev["theme"].iloc[0]) & (lay.links[AVAILABLE_AT] <= t)]
    return [(i, (event_id, sid)) for i, sid in zip(hit["issuer"], hit["source_id"], strict=True)]


def _fired(lay: Layer, skill: Skill, d: pd.Timestamp, rising: dict | None) -> dict[str, tuple]:
    """issuer -> evidence path, for each issuer ``skill`` fires on at decision date ``d``:
    the latest event within the window on a theme the issuer is linked to, then the facts of
    the condition. ``rising``: issuer -> fact ids, for issuers whose condition holds at d."""
    since = d - pd.offsets.QuarterEnd(skill.within_q)
    ev = lay.events[
        lay.events["theme"].isin(skill.themes)
        & (lay.events["day"] > since)
        & (lay.events["day"] <= d)
    ].sort_values("day")
    out: dict[str, tuple] = {}
    for event_id in ev["source_id"]:
        for issuer, path in reach(lay, event_id, d):
            if rising is None:
                out[issuer] = path
            elif issuer in rising:
                out[issuer] = (*path, *rising[issuer])
    return out


def _rising(view: pd.DataFrame, skill: Skill, dates: pd.DatetimeIndex) -> dict | None:
    """Per decision date, issuer -> fact ids where the skill's condition holds (feature above
    zero as known that day); None when the skill has no condition."""
    if skill.condition is None:
        return None
    f = feature_at(view, *skill.condition, dates)
    f = f[f["x"] > 0]
    return {
        d: dict(zip(g["issuer"], g["fact_ids"], strict=True)) for d, g in f.groupby("decision_at")
    }


def insights(store: PITStore, t: pd.Timestamp, skills: list[Skill]) -> list[Insight]:
    """Every firing at t of the skills known at t, with the path that made each one fire."""
    view = store.as_of(t)
    lay, out = layer(view), []
    for sk in skills:
        cond = _rising(view, sk, pd.DatetimeIndex([t]))
        rising = None if cond is None else cond.get(t, {})
        for issuer, path in sorted(_fired(lay, sk, t, rising).items()):
            out.append(Insight(issuer, t, sk.skill_id, sk.action, path))
    return out


def skill_rows(
    store: PITStore, skill: Skill, t: pd.Timestamp, calendar: pd.DatetimeIndex
) -> pd.DataFrame:
    """The skill's history as known at t, for the Studio to test: one labelled row per decision
    date whose label window closed by t and per issuer linked that day to one of the skill's
    themes; ``x`` is 1 where the skill fired. ``feature_available_at`` is the latest
    availability on the path (the link, for a row that did not fire)."""
    view = store.as_of(t)
    lay, dates = layer(view), panel_dates(calendar, t)
    cond = _rising(view, skill, dates)
    avail = dict(zip(view["source_id"], view[AVAILABLE_AT], strict=True))
    rows = []
    for d in dates:
        linked = lay.links[lay.links["theme"].isin(skill.themes) & (lay.links[AVAILABLE_AT] <= d)]
        linked = linked.drop_duplicates("issuer")  # one row per issuer, whatever its links
        fired = _fired(lay, skill, d, None if cond is None else cond.get(d, {}))
        for issuer, link_id in zip(linked["issuer"], linked["source_id"], strict=True):
            path = fired.get(issuer, (link_id,))
            rows.append((d, issuer, float(issuer in fired), max(avail[s] for s in path)))
    cols = ["decision_at", "issuer", "x", "feature_available_at"]
    return labels(view, pd.DataFrame(rows, columns=cols))


def measured_rates(rows: pd.DataFrame) -> tuple[float, float]:
    """(downgrade rate where the skill fired, rate of the same issuers where it did not) in
    labelled rows; a side with no rows takes the rate of all rows."""
    y, on = rows["label"].to_numpy(float), rows["x"].to_numpy() > 0
    base = float(y.mean()) if len(y) else 0.0
    return (
        float(y[on].mean()) if on.any() else base,
        float(y[~on].mean()) if (~on).any() else base,
    )


def insight_scores(
    store: PITStore, t: pd.Timestamp, skill: Skill, fired: list[Insight], calendar: pd.DatetimeIndex
) -> list[Score]:
    """An approved skill's insights at t as scores for Systematic Credit: each insight counts
    as the downgrade rate measured, on every row resolved by t, where the skill fired; the
    reference is the rate of the same issuers where it did not."""
    if not fired:
        return []
    p, ref = measured_rates(skill_rows(store, skill, t, calendar))
    return [Score(i.issuer, t, "downgrade", p, ref, skill.skill_id, i.path) for i in fired]


def skill_records(store: PITStore, t: pd.Timestamp) -> dict[str, dict]:
    """Per skill, how its insights resolved by t turned out: how many, and how many were
    followed by a downgrade within the horizon. Every skill's insights count, approved or not."""
    view = store.as_of(t)
    view = view[view["field"] == INSIGHT_FIELD]
    by = view["value"].astype(float).groupby(view["source_id"].str.split(":").str[1].to_numpy())
    return {k: {"insights": int(g.size), "hits": int(g.sum())} for k, g in by}


def view_records(store: PITStore, t: pd.Timestamp) -> dict[str, int]:
    """Per view resolved by t: 1 if its issuer was downgraded within the horizon, else 0."""
    view = store.as_of(t)
    view = view[view["field"] == VIEW_FIELD]
    return {
        s.removeprefix(f"{VIEW_FIELD}:"): int(v)
        for s, v in zip(view["source_id"], view["value"], strict=True)
    }
