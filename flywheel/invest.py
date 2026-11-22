"""Systematic Credit (stage 4): a one-rule Proposer, two rails, costs on every trade (Design 08 §4).

The book holds the benchmark (equal weight 1/N) plus active weights. A score's edge is its
probability minus its own reference, the rate of someone with no signal (ADR-0039). The
Proposer underweights an issuer fully (active weight -1/N) when any approved source's edge is
above ``ENTER_EDGE``, restores it to benchmark when every edge is below ``EXIT_EDGE`` (or no
source scores it), and does not trade it in between. An underweight names its ``sources``:
the specs and skills whose edge opened it, which own the position's account. The rails are
pure functions applied in order: position limit (no active weight beyond [-1/N, 0]), then
turnover limit (total traded weight per turn at most ``MAX_TURNOVER``, scaled down
proportionally). The book stays fully invested (ADR-0035): what an underweight frees is spread
over the other names, so each trade has two legs of equal size and costs ``COST`` on both.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .contracts import Context, Decision, Score

MAX_TURNOVER = 0.05  # traded weight per turn: 10 full underweights at N = 200 (convention)
COST = 0.0010  # 10 bp per unit of traded weight, on each of a trade's two legs (convention)
LOSS = 0.08  # assumed return lost in the quarter of a downgrade
# Leaving the benchmark and coming back is two trades of two legs each: 4 * COST per unit of
# weight. The weight an underweight frees goes to the other names, so it saves LOSS times the
# name's probability in excess of theirs. The names' average is not a constant: every score
# carries it as ``ref``, measured on the rows its fit used. So an underweight held over the
# score's horizon pays only when the edge p - ref exceeds 4 * COST / LOSS.
ENTER_EDGE = 4 * COST / LOSS  # 0.05
# Holding an underweight costs nothing; it loses only when the name is safer than average.
EXIT_EDGE = 0.0


def position_limit(target: pd.Series, n: int) -> tuple[pd.Series, str]:
    """Clip active weights to [-1/N, 0]: the book never shorts below zero holding and takes no
    overweights in v0."""
    clipped = target.clip(-1 / n, 0.0)
    return clipped, "clipped" if not np.allclose(clipped, target) else "pass"


def turnover_limit(trades: pd.Series, cap: float = MAX_TURNOVER) -> tuple[pd.Series, str]:
    """Scale all trades by one factor so their total absolute size is at most ``cap``."""
    total = float(trades.abs().sum())
    if total <= cap:
        return trades, "pass"
    k = cap / total
    return trades * k, f"scaled {k:.3f}"


@dataclass
class Invest:
    active: pd.Series = field(default_factory=lambda: pd.Series(dtype=float))

    def run(
        self, t: pd.Timestamp, scores: list[Score], contexts: dict[str, Context]
    ) -> list[Decision]:
        """``contexts`` is the universe known at t: N = len(contexts)."""
        n = len(contexts)
        by_issuer: dict[str, list[Score]] = {}
        for s in scores:
            by_issuer.setdefault(s.issuer, []).append(s)
        top = {i: max(s.p - s.ref for s in ss) for i, ss in by_issuer.items()}
        names = sorted(set(contexts) | set(self.active.index))
        current = self.active.reindex(names, fill_value=0.0)
        target = current.copy()  # between EXIT and ENTER: hold what the book has
        target[[i for i in names if i in top and top[i] > ENTER_EDGE]] = -1 / n
        target[[i for i in names if i not in top or top[i] < EXIT_EDGE]] = 0.0
        target, pos_check = position_limit(target, n)
        trades, turn_check = turnover_limit(target - current)
        trades = trades[trades.abs() > 1e-12]
        self.active = current.add(trades, fill_value=0.0)
        out = []
        for issuer, dw in trades.items():
            mine = by_issuer.get(issuer, [])
            out.append(
                Decision(
                    id=f"{t.date()}:{issuer}",
                    as_of=t,
                    issuer=issuer,
                    action="underweight" if dw < 0 else "restore",
                    size=float(self.active[issuer]),
                    reasons=_reasons(mine, hot=dw < 0),
                    rail_checks={"position_limit": pos_check, "turnover_limit": turn_check},
                    cost=2 * COST * abs(float(dw)),  # the trade and its funding leg
                    sources=tuple(dict.fromkeys(s.spec_id for s in _picked(mine, hot=True)))
                    if dw < 0
                    else (),
                )
            )
        return out


def _picked(scores: list[Score], hot: bool) -> list[Score]:
    """The scores behind a trade: edge above ``ENTER_EDGE`` for an underweight, below
    ``EXIT_EDGE`` for a restore."""
    return [s for s in scores if (s.p - s.ref > ENTER_EDGE if hot else s.p - s.ref < EXIT_EDGE)]


def _reasons(scores: list[Score], hot: bool) -> tuple[str, ...]:
    """The specs and skills behind the trade, each followed by the fact ids its feature used."""
    return tuple(x for s in _picked(scores, hot) for x in (s.spec_id, *s.fact_ids))
