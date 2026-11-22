"""Learn (stage 5): resolve outcomes when due, keep the traces, track realized Brier.

Design 08 §4. Learn acts twice per turn: ``resolve`` first, before Know, and ``record`` last.
A decision or score made at t resolves at the turn its label window (t, t + 4 quarters]
closes. Each resolved decision becomes a ``Trace`` appended to the PIT store at that turn
(field ``trace``, available then), before any stage reads the store at that time, so that
turn's Know already sees it and no read at t ever changes later in the turn.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from common.pit import AVAILABLE_AT

from .contracts import Decision, Score, Trace
from .kernel import label_end
from .know import TRACE_FIELD
from .store import PITStore


def _downgrades(view: pd.DataFrame) -> dict[str, pd.Series]:
    dg = view[view["field"] == "downgrade"]
    return {i: g[AVAILABLE_AT] for i, g in dg.groupby("issuer")}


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

    def record(self, decisions: list[Decision], scores: list[Score]) -> None:
        """Queue this turn's decisions and scores (last step of the turn)."""
        self.pending += decisions
        self.pending_scores += scores

    def resolve(self, store: PITStore, t: pd.Timestamp) -> list[Trace]:
        """Resolve what is due at t (first step of the turn): traces into the store, Brier."""
        dg = _downgrades(store.as_of(t))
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
        for s in due_s:
            y = _hit(dg, s.issuer, s.as_of)
            self.brier.setdefault(s.spec_id, []).append((s.p - y) ** 2)
        return new

    def realized_brier(self) -> dict[str, float]:
        return {k: round(sum(v) / len(v), 5) for k, v in self.brier.items()}
