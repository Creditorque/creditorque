"""Outcomes (stage 5): resolve outcomes when due, keep the traces, track realized Brier and the
book's active return.

Design 08 §4. Learn acts twice per turn: ``resolve`` first, before Know, and ``record`` last.
A decision or score made at t resolves at the turn its label window (t, t + 4 quarters]
closes. Each resolved decision becomes a ``Trace`` appended to the PIT store at that turn
(field ``trace``, available then), before any stage reads the store at that time, so that
turn's Know already sees it and no read at t ever changes later in the turn.

Each resolved score is appended the same way (field ``score_outcome``): its loss difference
against the reference, which Know gathers into a record per spec.

Active return (ADR-0035): the book held since the last turn is settled on the returns of the
quarter ending at t. Weights are the benchmark 1/N plus the active weights, rescaled to sum
to 1 (fully invested); the active return is the book's return minus the equal-weight return,
and each turn's trading costs are charged when the trades are recorded.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from .contracts import Decision, Score, Trace
from .kernel import label_end
from .know import OUTCOME_FIELD, TRACE_FIELD
from .pit import AVAILABLE_AT
from .store import PITStore


def _downgrades(view: pd.DataFrame) -> dict[str, pd.Series]:
    dg = view[view["field"] == "downgrade"]
    return {i: g[AVAILABLE_AT] for i, g in dg.groupby("issuer")}


def active_return(book: dict[str, float], returns: pd.Series) -> float:
    """Return of the fully invested book over one quarter, minus the equal-weight return.
    ``returns`` is indexed by issuer; a name with no active weight holds the benchmark 1/N."""
    if returns.empty:
        return 0.0
    w = 1 / len(returns) + returns.index.map(lambda i: book.get(i, 0.0)).to_numpy(float)
    r = returns.to_numpy(float)
    return float(w @ r / w.sum() - r.mean())


def _hit(dg: dict[str, pd.Series], issuer: str, t0: pd.Timestamp) -> int:
    """1 if ``issuer`` was downgraded in (t0, t0 + 4 quarters], else 0."""
    times = dg.get(issuer)
    return 0 if times is None else int(((times > t0) & (times <= label_end(t0))).any())


@dataclass
class Learn:
    pending: list[Decision] = field(default_factory=list)
    pending_scores: list[Score] = field(default_factory=list)
    traces: list[Trace] = field(default_factory=list)
    brier: dict[str, list[float]] = field(default_factory=dict)  # spec id -> squared errors
    book: dict[str, float] = field(default_factory=dict)  # issuer -> active weight held
    gross: list[float] = field(default_factory=list)  # per turn: active return before costs
    costs: float = 0.0  # trading costs of every recorded decision

    def record(self, decisions: list[Decision], scores: list[Score]) -> None:
        """Queue this turn's decisions and scores (last step of the turn)."""
        self.pending += decisions
        self.pending_scores += scores
        self.book.update({d.issuer: d.size for d in decisions})
        self.costs += sum(d.cost for d in decisions)

    def resolve(self, store: PITStore, t: pd.Timestamp) -> list[Trace]:
        """Resolve what is due at t (first step of the turn): traces into the store, Brier."""
        view = store.as_of(t)
        ret = view[(view["field"] == "return") & (view["period_end"] == t)]
        self.gross.append(active_return(self.book, ret.set_index("issuer")["value"]))
        dg = _downgrades(view)
        due = [d for d in self.pending if label_end(d.as_of) <= t]
        self.pending = [d for d in self.pending if label_end(d.as_of) > t]
        new = [Trace(d.id, _hit(dg, d.issuer, d.as_of), t) for d in due]
        if new:
            store.append(
                pd.DataFrame(
                    {
                        "issuer": [d.issuer for d in due],
                        "field": TRACE_FIELD,
                        "period_end": [tr.realized_at for tr in new],
                        "value": [float(tr.outcome) for tr in new],
                        AVAILABLE_AT: [tr.realized_at for tr in new],
                        "source_id": [f"{TRACE_FIELD}:{tr.decision_id}" for tr in new],
                    }
                ),
                at=t,
            )
        self.traces += new
        due_s = [s for s in self.pending_scores if label_end(s.as_of) <= t]
        self.pending_scores = [s for s in self.pending_scores if label_end(s.as_of) > t]
        ys = [_hit(dg, s.issuer, s.as_of) for s in due_s]
        for s, y in zip(due_s, ys, strict=True):
            self.brier.setdefault(s.spec_id, []).append((s.p - y) ** 2)
        if due_s:  # one record per resolved score: its loss difference, known from t
            store.append(
                pd.DataFrame(
                    {
                        "issuer": [s.issuer for s in due_s],
                        "field": OUTCOME_FIELD,
                        "period_end": [s.as_of for s in due_s],
                        "value": [
                            (s.ref - y) ** 2 - (s.p - y) ** 2
                            for s, y in zip(due_s, ys, strict=True)
                        ],
                        AVAILABLE_AT: t,
                        "source_id": [
                            f"{OUTCOME_FIELD}:{s.spec_id}:{s.as_of.date()}:{s.issuer}"
                            for s in due_s
                        ],
                    }
                ),
                at=t,
            )
        return new

    def active_return_net(self) -> float:
        """Sum over turns of the gross active return minus the trading costs (not compounded)."""
        return sum(self.gross) - self.costs

    def realized_brier(self) -> dict[str, float]:
        return {k: round(sum(v) / len(v), 5) for k, v in self.brier.items()}
