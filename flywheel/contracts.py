"""The five arcs between stages (Design 08 §3). Each contract belongs to the stage that
produces it; a field change bumps that stage's version (``prototype-stage`` skill)."""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Trace:
    """Learn -> Know: how one decision turned out. ``outcome`` is 1 if the issuer was downgraded
    within the horizon after the decision, else 0; known at ``realized_at``."""

    decision_id: str
    outcome: int
    realized_at: pd.Timestamp


@dataclass(frozen=True)
class Context:
    """Know -> Explore: what is known about one issuer at ``as_of``. ``facts`` maps a financial
    field to its known values, oldest first, as (period_end, value, source_id); ``precedents``
    are the traces of this issuer's decisions resolved by ``as_of``."""

    as_of: pd.Timestamp
    issuer: str
    facts: dict[str, list[tuple[pd.Timestamp, float, str]]]
    precedents: list[Trace]


@dataclass(frozen=True)
class SpecRecord:
    """Know -> Signal: how one spec's live scores turned out by ``as_of``. ``blocks`` holds,
    oldest first, the mean loss difference (reference squared error minus score squared error,
    positive when the scores beat the reference) of each complete block of one label horizon
    of decision dates whose scores have all resolved."""

    spec_id: str
    blocks: tuple[float, ...]


@dataclass(frozen=True)
class PassedSpec:
    """Explore -> Signal: a declarative spec the Evaluator passed. The feature formula is
    (``field``, ``transform``); ``verdict_id`` is the ledger trial that judged it."""

    spec_id: str
    field: str
    transform: str  # "level" or "change" (over horizon_q quarters)
    target: str
    horizon_q: int
    verdict_id: str


@dataclass(frozen=True)
class Score:
    """Signal -> Invest: probability of ``event`` within the spec's horizon after ``as_of``;
    ``ref`` is the event rate in the rows the fit used, the forecast of someone with no
    signal; ``fact_ids`` are the source ids of the facts the feature was computed from."""

    issuer: str
    as_of: pd.Timestamp
    event: str
    p: float
    ref: float
    spec_id: str
    fact_ids: tuple[str, ...] = ()


@dataclass(frozen=True)
class Decision:
    """Invest -> Learn: one trade. ``size`` is the issuer's active weight after the trade
    (0 = benchmark, -1/N = fully underweight); ``cost`` is the trading cost of both
    legs as a fraction of NAV; ``reasons`` are the spec ids and fact source ids behind it (for
    a restore: the specs now below the exit level)."""

    id: str
    as_of: pd.Timestamp
    issuer: str
    action: str  # "underweight" or "restore"
    size: float
    reasons: tuple[str, ...]
    rail_checks: dict[str, str]
    cost: float
