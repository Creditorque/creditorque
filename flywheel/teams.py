"""The Studio's agent catalogue, its teams and the hypotheses they work on (ADR-0041).

All of it is data. An agent is a catalogue entry: what it does, what it reads, what it hands
on. A team is an ordered list of entries, so it can be checked before it runs (``check``). A
hypothesis is a statement, a prediction that can fail and the test that decides it. The code
behind each entry is a method of ``flywheel.explore.Explore``; every agent is scripted.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from . import signals as forge
from .contracts import Hypothesis, Skill
from .kernel import TARGET
from .world import EXPOSED_TO

SIGNAL, EVENT = "signal", "event"  # the two kinds of hypothesis
PREDICTION = "walk-forward forecasts beat the rate of the training rows (Brier score)"
TEST = "sign-flip over yearly blocks and a t-test by issuer, then Benjamini-Hochberg per team"
WITHIN_Q = 4  # an event hypothesis looks one label horizon back: a convention, not searched


@dataclass(frozen=True)
class Agent:
    name: str
    does: str
    reads: str
    returns: str


CATALOGUE = {
    a.name: a
    for a in (
        Agent("idea", "proposes one signal hypothesis per recipe of the Signal Forge",
              "the Forge's list of recipes", "signal hypotheses"),
        Agent("event-reader", "proposes one event hypothesis per theme with published exposures",
              "exposure records public by t", "event hypotheses"),
        Agent("knowledge-retriever", "collects the labelled history of each event hypothesis",
              "the knowledge layer and downgrades known at t", "labelled rows per hypothesis"),
        Agent("signal-builder", "has the Forge make the history of each signal hypothesis",
              "records known at t, through the Forge", "labelled rows and a forecast per recipe"),
        Agent("analyst", "forecasts each event hypothesis from the rates measured in its past",
              "the Knowledge Retriever's rows", "a walk-forward forecast per hypothesis"),
        Agent("evaluator", "registers every hypothesis as a trial, closes the family, judges it",
              "the forecasts; the ledger", "a verdict per hypothesis"),
        Agent("reporter", "writes one line per hypothesis", "the verdicts", "the team's report"),
    )
}  # fmt: skip

TEAMS = {
    "signal-search": ("idea", "signal-builder", "evaluator", "reporter"),
    "event-impact-study": ("event-reader", "knowledge-retriever", "analyst", "evaluator",
                           "reporter"),
    "skill-audit": ("knowledge-retriever", "analyst", "evaluator", "reporter"),
}  # fmt: skip
PICKED = "picked"  # the name under which a team the PM picked is logged
# Agents that propose hypotheses of their own. A team picked for a question holds none: it
# answers what was asked, so nothing it approves is a spec or a rule that could trade.
PROPOSERS = ("idea", "event-reader")


def check(team: tuple[str, ...]) -> None:
    """Refuse a team that cannot give a verdict: an entry not in the catalogue, an entry
    twice, no Evaluator, no Reporter, or a Reporter that would write before the Evaluator."""
    unknown = [a for a in team if a not in CATALOGUE]
    if unknown:
        raise ValueError(f"not in the catalogue: {unknown}")
    if len(set(team)) != len(team):
        raise ValueError(f"an agent is listed twice: {list(team)}")
    if "evaluator" not in team or "reporter" not in team:
        raise ValueError("a team needs the evaluator and the reporter")
    if team.index("evaluator") > team.index("reporter"):
        raise ValueError("the evaluator must come before the reporter")


def signal_hypothesis(recipe: dict) -> Hypothesis:
    return Hypothesis(
        forge.recipe_id(recipe), SIGNAL,
        f"{recipe['transform']} of {recipe['field']} predicts {TARGET}",
        PREDICTION, TEST, dict(recipe), "idea",
    )  # fmt: skip


def event_hypothesis(
    hid: str, themes: tuple[str, ...], within_q: int, condition, source: str
) -> Hypothesis:
    return Hypothesis(
        hid, EVENT, f"where {hid} fires, {TARGET} is more frequent", PREDICTION, TEST,
        {"themes": list(themes), "within_q": within_q,
         "condition": list(condition) if condition else None, "source": source},
        source,
    )  # fmt: skip


def of_skill(sk: Skill) -> Hypothesis:
    """A PM's skill as the hypothesis the Studio tests."""
    return event_hypothesis(sk.skill_id, sk.themes, sk.within_q, sk.condition, sk.source_id)


def rule(h: Hypothesis) -> Skill:
    """An event hypothesis as a rule the Knowledge Engine can run."""
    p = h.params
    cond = tuple(p["condition"]) if p["condition"] else None
    return Skill(h.id, tuple(p["themes"]), p["within_q"], cond, "underweight", h.source)


def event_reader(view: pd.DataFrame) -> list[Hypothesis]:
    """One hypothesis per theme whose exposures are published in ``view``: after an event on
    the theme, its exposed issuers are downgraded more often within a year. The reader does
    not read the PM's notes, so a theme whose links only the PM knows gives no hypothesis."""
    ex = view.loc[view["field"] == EXPOSED_TO, "source_id"]
    themes = sorted(set(ex.str.split(":").str[2]))  # "link:<issuer>:<theme>"
    return [
        event_hypothesis(f"event-{th}", (th,), WITHIN_Q, None, "agent:event-reader")
        for th in themes
    ]
