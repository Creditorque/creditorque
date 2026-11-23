"""The scripted PM (L0, ADR-0038): dated notes a portfolio manager would provide.

A note is a filled template, stored as one record whose value is the note's JSON text. The PM
knows no outcome the world has not published: skills are rules of thumb stated before the first
turn, links are the exposures to ``Truth.pm_theme`` (which the world does not publish), views
are stances on single names taken from figures public on the day of the view, and a question
is a hypothesis with the team picked to test it (ADR-0041). Some of
what the PM says is true and some is not; the Knowledge Engine files it and the Studio tests it.
"""

from __future__ import annotations

import json

import pandas as pd

from .kernel import feature_at
from .pit import AVAILABLE_AT, as_of
from .world import World

NOTE = "pm_note"  # the record kind; ``issuer`` holds the note's subject ("" for a skill)
# The quarter index at which the scripted PM states its views: four turns into a run that
# starts at quarter 68, so each view is graded inside the run, a year after it was stated.
VIEW_Q = 72


def _skills(world: World) -> list[dict]:
    t = world.truth
    decoys = [th for th in t.themes if th not in t.real_themes]
    real, decoy = " or ".join(t.real_themes), " or ".join(decoys)
    skills = [
        {"kind": "skill", "id": "skill-shock", "themes": list(t.real_themes), "within_q": 4,
         "condition": None, "action": "underweight",
         "text": f"After a shock on {real}, review exposed issuers for a year."},
        {"kind": "skill", "id": "skill-shock-decoy", "themes": decoys, "within_q": 4,
         "condition": None, "action": "underweight",
         "text": f"After a shock on {decoy}, review exposed issuers for a year."},
        {"kind": "skill", "id": "skill-shock-leverage", "themes": list(t.real_themes),
         "within_q": 4, "condition": [t.factor, "change"], "action": "underweight",
         "text": "After such a shock, review the exposed issuers whose leverage is rising."},
    ]  # fmt: skip
    return [s for s in skills if s["themes"]]  # a rule that names no theme is not a rule


def _questions(world: World) -> list[dict]:
    """One question, with the team picked for it: does a shock on the theme whose links only
    the PM knows matter on its own? No standing team tests it: the Event Reader cannot see the
    links, and the playbook's rule names two themes together."""
    t = world.truth
    if t.pm_theme not in t.themes:
        return []
    return [
        {"kind": "question", "id": f"question-{t.pm_theme}", "themes": [t.pm_theme],
         "within_q": 4, "condition": None,
         "team": ["knowledge-retriever", "analyst", "evaluator", "reporter"],
         "text": f"On its own, is a shock on {t.pm_theme} followed by more downgrades among "
                 "the issuers I link to it?"}
    ]  # fmt: skip


def _views(world: World) -> list[tuple[pd.Timestamp, dict]]:
    """Three stances at quarter ``VIEW_Q``, from figures public that day: the two issuers
    whose leverage rose most over a year (the real cause) and the one whose first decoy field
    rose most (a reason that sounds the same and means nothing)."""
    if len(world.quarter_ends) <= VIEW_Q:
        return []
    day, t = world.quarter_ends[VIEW_Q], world.truth
    known = as_of(world.records, day)
    out, taken = [], set()
    for field, n in ((t.factor, 2), (t.noise_fields[0], 1)):
        x = feature_at(known, field, "change", pd.DatetimeIndex([day]))
        x = x[~x["issuer"].isin(taken)].nlargest(n, "x")  # one view per name
        taken |= set(x["issuer"])
        for issuer, v in zip(x["issuer"], x["x"], strict=True):
            out.append((day, {"kind": "view", "id": f"view-{issuer}", "issuer": issuer,
                              "stance": "underweight",
                              "reason": f"{field} rose {v:.2f} over four quarters"}))  # fmt: skip
    return out


def notes(world: World) -> pd.DataFrame:
    """The PM's notes as store records, in ``world.records``' columns."""
    before = world.quarter_ends[0] - pd.offsets.QuarterEnd(1)  # with the published exposures
    dated = [(before, n) for n in _skills(world)]
    dated += [
        (before, {"kind": "link", "id": f"link-pm-{i}", "issuer": i, "theme": th,
                  "text": f"{i} depends on {th}."})
        for i, th in world.exposure.items()
        if th == world.truth.pm_theme
    ]  # fmt: skip
    dated += [(before, q) for q in _questions(world)]
    dated += _views(world)
    return pd.DataFrame(
        {
            "issuer": [n.get("issuer", "") for _, n in dated],
            "field": NOTE,
            "period_end": [d for d, _ in dated],
            "value": [json.dumps(n, sort_keys=True) for _, n in dated],
            AVAILABLE_AT: [d for d, _ in dated],
            "source_id": [f"note:{n['id']}" for _, n in dated],
        }
    )
