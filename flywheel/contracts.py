"""The arcs between stages (Design 08 §3; stage order since ADR-0037: Knowledge Engine,
Signal Forge, Autonomous Agent Studio, Systematic Credit, Outcomes). Each contract belongs to
the stage that produces it; a field change bumps that stage's version (``prototype-stage``
skill)."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Trace:
    """Outcomes -> Knowledge Engine: how one decision turned out. ``outcome`` is 1 if the
    issuer was downgraded within the horizon after the decision, else 0; known at
    ``realized_at``."""

    decision_id: str
    outcome: int
    realized_at: pd.Timestamp


@dataclass(frozen=True)
class Context:
    """Knowledge Engine -> Studio: what is known about one issuer at ``as_of``. ``facts`` maps
    a financial field to its known values, oldest first, as (period_end, value, source_id);
    ``precedents`` are the traces of this issuer's decisions resolved by ``as_of``."""

    as_of: pd.Timestamp
    issuer: str
    facts: dict[str, list[tuple[pd.Timestamp, float, str]]]
    precedents: list[Trace]


@dataclass(frozen=True)
class SpecRecord:
    """Knowledge Engine -> Studio: how one spec's live scores turned out by ``as_of``.
    ``blocks`` holds, oldest first, the mean loss difference (reference squared error minus
    score squared error, positive when the scores beat the reference) of each complete block
    of one label horizon of decision dates whose scores have all resolved."""

    spec_id: str
    blocks: tuple[float, ...]


@dataclass(frozen=True)
class PassedSpec:
    """Studio -> Systematic Credit, by way of the Forge's score: a recipe the Evaluator
    passed. The feature formula is (``field``, ``transform``); ``verdict_id`` is the ledger
    trial that judged it."""

    spec_id: str
    field: str
    transform: str  # "level" or "change" (over horizon_q quarters)
    target: str
    horizon_q: int
    verdict_id: str

    @property
    def recipe(self) -> dict:
        """The Signal Forge recipe this spec approved."""
        return {"field": self.field, "transform": self.transform, "target": self.target,
                "horizon_q": self.horizon_q}  # fmt: skip


@dataclass(frozen=True)
class Score:
    """Signal Forge -> Systematic Credit: probability of ``event`` within the spec's horizon
    after ``as_of``; ``ref`` is the event rate in the rows the fit used, the forecast of
    someone with no signal; ``fact_ids`` are the source ids of the facts the feature was
    computed from."""

    issuer: str
    as_of: pd.Timestamp
    event: str
    p: float
    ref: float
    spec_id: str
    fact_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class Decision:
    """Systematic Credit -> Outcomes: one trade. ``size`` is the issuer's active weight after
    the trade (0 = benchmark, -1/N = fully underweight); ``cost`` is the trading cost of both
    legs as a fraction of NAV; ``reasons`` are the spec ids and fact source ids behind it (for
    a restore: the specs now below the exit level, or none where a limit named in
    ``rail_checks`` trimmed the weight); ``sources`` are the specs and skills whose
    edge opened an underweight, which share the position's account (empty for a restore)."""

    id: str
    as_of: pd.Timestamp
    issuer: str
    action: str  # "underweight" or "restore"
    size: float
    reasons: tuple[str, ...]
    rail_checks: dict[str, str]
    cost: float
    sources: tuple[str, ...] = ()


@dataclass(frozen=True)
class Skill:
    """PM -> Knowledge Engine, digested from a note: a rule held as data. It fires on an issuer
    at t when an event on one of ``themes`` became public within ``within_q`` quarters before t,
    the issuer is linked to that theme, and ``condition`` holds: None, or (field, transform):
    that feature of the issuer, as known at t, is above zero. ``source_id`` is the note."""

    skill_id: str
    themes: tuple[str, ...]
    within_q: int
    condition: tuple[str, str] | None
    action: str  # the suggested action: "underweight"
    source_id: str


@dataclass(frozen=True)
class Insight:
    """Knowledge Engine -> PM, and -> Systematic Credit once its skill is approved: one firing
    of a skill. ``path`` is the evidence: the source ids of the event, the link and any fact
    the condition used, every one public by ``as_of``."""

    issuer: str
    as_of: pd.Timestamp
    skill_id: str
    action: str
    path: tuple[str, ...]


@dataclass(frozen=True)
class View:
    """PM -> Knowledge Engine, digested from a note: a stance on one issuer with its reason,
    provided at ``as_of``. Recorded and graded by Outcomes; never traded."""

    view_id: str
    issuer: str
    as_of: pd.Timestamp
    stance: str  # "underweight"
    reason: str


@dataclass(frozen=True)
class Hypothesis:
    """Agent or PM -> Studio: the unit of work (ADR-0041). ``kind`` is "signal" (``params`` is
    a recipe of the Forge) or "event" (``params`` holds a rule: themes, within_q, condition).
    ``statement`` is the claim, ``prediction`` what must be seen if it is true, ``test`` how
    the Evaluator decides; ``source`` is the agent or the note that proposed it."""

    id: str
    kind: str
    statement: str
    prediction: str
    test: str
    params: dict
    source: str


@dataclass(frozen=True)
class Question:
    """PM -> Knowledge Engine -> Studio, digested from a note: a rule to test as an event
    hypothesis (fields as ``Skill``) and the team picked to test it. The answer is reported to
    the PM and never traded."""

    question_id: str
    themes: tuple[str, ...]
    within_q: int
    condition: tuple[str, str] | None
    team: tuple[str, ...]
    text: str
    source_id: str
