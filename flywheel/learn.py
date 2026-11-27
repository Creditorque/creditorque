"""Outcomes (stage 5): resolve outcomes when due, keep the traces, track realized Brier and the
book's active return.

Design 08 §4. Learn acts twice per turn: ``resolve`` first, before Know, and ``record`` last.
A decision or score made at t resolves at the turn its label window (t, t + 4 quarters]
closes. Each resolved decision becomes a ``Trace`` appended to the PIT store at that turn
(field ``trace``, available then), before any stage reads the store at that time, so that
turn's Know already sees it and no read at t ever changes later in the turn.

Each resolved score is appended the same way (field ``score_outcome``): its loss difference
against the reference, which Know gathers into a record per spec. So is each insight of a PM
skill and each PM view (ADR-0038): downgraded within the horizon or not, which gives every
skill a hit rate and every view a grade, whether or not anything was traded on them. A view
or insight is graded at the first turn at or after the end of its label window.

Active return (ADR-0035): the book held since the last turn is settled on the returns of the
quarter ending at t. Weights are the benchmark 1/N plus the active weights, rescaled to sum
to 1 (fully invested); the active return is the book's return minus the equal-weight return,
and each turn's trading costs are charged when the trades are recorded.

Attribution (ADR-0039): every active weight belongs to the sources (specs and skills) that
opened it. With R the book's return, the active return is exactly the sum over names of
active weight x (name's return - R), so each source's account takes that term for the weight
it owns, and the accounts sum to the book in every turn. A restore shrinks the owners'
shares in proportion and charges them its cost in the same proportion.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .contracts import Decision, Insight, Score, Trace, View
from .kernel import label_end
from .know import INSIGHT_FIELD, OUTCOME_FIELD, TRACE_FIELD, VIEW_FIELD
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


PER_YEAR = 4  # the loop turns once a quarter


def scorecard(turns: list[dict]) -> dict:
    """The book in the units a benchmark-relative PM is judged in, from the turn log alone.
    Each turn gives one quarterly active return after costs: ``active_return`` (the book held
    over the quarter that ended) minus ``cost`` (the trades made at the turn).

    - ``active_return``: its mean, times 4 (a year; not compounded, as everywhere here).
    - ``tracking_error``: its sample standard deviation, times sqrt(4).
    - ``information_ratio``: the first over the second; None when the book never moved.
    - ``max_drawdown``: the largest fall of the cumulative sum from its highest value so far
      (the sum starts at zero), as a positive number.
    - ``turnover``: traded weight per year, one way (a full underweight of one name is 1/N).
    - ``cost_share``: costs over the active return before costs; None unless that is positive.
    """
    net = np.array([r["active_return"] - r["cost"] for r in turns], float)
    if net.size < 2:
        raise ValueError("a scorecard needs at least two turns")
    path = np.concatenate([[0.0], np.cumsum(net)])
    te = float(net.std(ddof=1)) * PER_YEAR**0.5
    gross, costs = sum(r["active_return"] for r in turns), sum(r["cost"] for r in turns)
    out = {
        "active_return": float(net.mean()) * PER_YEAR,
        "tracking_error": te,
        "information_ratio": float(net.mean()) * PER_YEAR / te if te > 1e-12 else None,
        "max_drawdown": float((np.maximum.accumulate(path) - path).max()),
        "turnover": float(np.mean([r["turnover"] for r in turns])) * PER_YEAR,
        "cost_share": costs / gross if gross > 1e-12 else None,
    }
    return {k: None if v is None else round(v, 6) for k, v in out.items()}


# An underweight that names no source, or the cost of a trade in a name nobody owns: kept in
# an account of its own so the accounts still sum to the book (none in a run).
UNATTRIBUTED = "unattributed"


def contributions(owners: dict[str, dict[str, float]], returns: pd.Series) -> dict[str, float]:
    """Each source's part of the book's active return over one quarter: the active weight it
    owns in each name times that name's return in excess of the book's return. The parts sum
    to ``active_return`` of the same book."""
    if returns.empty:
        return {}
    a = returns.index.map(lambda i: sum(owners.get(i, {}).values())).to_numpy(float)
    r = returns.to_numpy(float)
    w = 1 / len(r) + a
    excess = dict(zip(returns.index, (r - w @ r / w.sum()).tolist(), strict=True))
    out: dict[str, float] = {}
    for issuer, shares in owners.items():
        if issuer in excess:
            for source, weight in shares.items():
                out[source] = out.get(source, 0.0) + weight * excess[issuer]
    return out


def _hit(dg: dict[str, pd.Series], issuer: str, t0: pd.Timestamp) -> int:
    """1 if ``issuer`` was downgraded in (t0, t0 + 4 quarters], else 0."""
    times = dg.get(issuer)
    return 0 if times is None else int(((times > t0) & (times <= label_end(t0))).any())


@dataclass
class Learn:
    pending: list[Decision] = field(default_factory=list)
    pending_scores: list[Score] = field(default_factory=list)
    pending_insights: list[Insight] = field(default_factory=list)
    pending_views: list[View] = field(default_factory=list)
    seen_views: set[str] = field(default_factory=set)
    traces: list[Trace] = field(default_factory=list)
    brier: dict[str, list[float]] = field(default_factory=dict)  # spec id -> squared errors
    book: dict[str, float] = field(default_factory=dict)  # issuer -> active weight held
    gross: list[float] = field(default_factory=list)  # per turn: active return before costs
    costs: float = 0.0  # trading costs of every recorded decision
    # Attribution: issuer -> source -> the active weight that source owns (sums to ``book``),
    # and source -> its account; ``gap`` is the largest difference, over turns, between the
    # sources' parts and the book's active return (``attribution_gap`` adds the accounts).
    owners: dict[str, dict[str, float]] = field(default_factory=dict)
    accounts: dict[str, dict[str, float]] = field(default_factory=dict)
    gap: float = 0.0

    def record(
        self,
        decisions: list[Decision],
        scores: list[Score],
        insights: list[Insight] = (),
        views: list[View] = (),
    ) -> None:
        """Queue this turn's decisions, scores and insights, and any view not seen before
        (last step of the turn)."""
        self.pending += decisions
        self.pending_scores += scores
        self.pending_insights += insights
        self.pending_views += [v for v in views if v.view_id not in self.seen_views]
        self.seen_views |= {v.view_id for v in views}
        for d in decisions:
            self._own(d)
        self.costs += sum(d.cost for d in decisions)

    def _account(self, source: str) -> dict[str, float]:
        return self.accounts.setdefault(source, {"gross": 0.0, "cost": 0.0})

    def _own(self, d: Decision) -> None:
        """Move the book and the ownership of one name's active weight by one trade and
        charge its cost: an underweight is shared equally by its sources; a restore shrinks
        every owner's share in proportion and charges them in the same proportion."""
        if d.size > 0:
            raise ValueError(f"{d.id}: the book takes no overweight, so nothing can own one")
        shares = self.owners.setdefault(d.issuer, {})
        old = self.book.get(d.issuer, 0.0)
        if d.size < old:  # more underweight
            sources = d.sources or (UNATTRIBUTED,)
            for s in sources:
                shares[s] = shares.get(s, 0.0) + (d.size - old) / len(sources)
                self._account(s)["cost"] += d.cost / len(sources)
        elif old < 0:
            for s, w in shares.items():
                self._account(s)["cost"] += d.cost * w / old
                shares[s] = w * d.size / old
        else:  # a trade in a name the book does not hold: nobody's position, but a cost
            self._account(UNATTRIBUTED)["cost"] += d.cost
        self.owners[d.issuer] = {s: w for s, w in shares.items() if abs(w) > 1e-15}
        self.book[d.issuer] = d.size

    def resolve(self, store: PITStore, t: pd.Timestamp) -> list[Trace]:
        """Resolve what is due at t (first step of the turn): traces into the store, Brier."""
        view = store.as_of(t)
        ret = view[(view["field"] == "return") & (view["period_end"] == t)]
        returns = ret.set_index("issuer")["value"]
        self.gross.append(active_return(self.book, returns))
        parts = contributions(self.owners, returns)
        for source, x in parts.items():
            self._account(source)["gross"] += x
        miss = float(abs(sum(parts.values()) - self.gross[-1]))
        self.gap = miss if math.isnan(miss) else max(self.gap, miss)  # a NaN is kept, not lost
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
        for kind, queue, name in (
            (
                INSIGHT_FIELD,
                self.pending_insights,
                lambda i: f"{i.skill_id}:{i.as_of.date()}:{i.issuer}",
            ),
            (VIEW_FIELD, self.pending_views, lambda v: v.view_id),
        ):
            due_x = [x for x in queue if label_end(x.as_of) <= t]
            queue[:] = [x for x in queue if label_end(x.as_of) > t]
            if due_x:
                store.append(
                    pd.DataFrame(
                        {
                            "issuer": [x.issuer for x in due_x],
                            "field": kind,
                            "period_end": [x.as_of for x in due_x],
                            "value": [float(_hit(dg, x.issuer, x.as_of)) for x in due_x],
                            AVAILABLE_AT: t,
                            "source_id": [f"{kind}:{name(x)}" for x in due_x],
                        }
                    ),
                    at=t,
                )
        return new

    def active_return_net(self) -> float:
        """Sum over turns of the gross active return minus the trading costs (not compounded)."""
        return sum(self.gross) - self.costs

    def attribution_gap(self) -> float:
        """How far the accounts are from the book: the largest of the per-turn gap between the
        sources' parts and the book's active return, the gap between the accounts' returns and
        the book's over the run, and the same for costs. Infinite if any of them is not a
        number, so a broken account cannot pass as a small gap."""
        acc = self.accounts.values()
        gaps = [
            self.gap,
            abs(sum(a["gross"] for a in acc) - sum(self.gross)),
            abs(sum(a["cost"] for a in acc) - self.costs),
        ]
        return math.inf if any(math.isnan(g) for g in gaps) else float(max(gaps))

    def attribution(self) -> dict[str, dict[str, float]]:
        """Per source: active return before costs, costs, and after costs, over the run."""
        return {
            s: {"gross": a["gross"], "cost": a["cost"], "net": a["gross"] - a["cost"]}
            for s, a in sorted(self.accounts.items())
        }

    def realized_brier(self) -> dict[str, float]:
        return {k: round(sum(v) / len(v), 5) for k, v in self.brier.items()}
