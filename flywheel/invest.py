"""Systematic Credit (stage 4): a one-rule Proposer, two rails, costs on every trade (Design 08 §4).

The book holds the benchmark (equal weight 1/N) plus active weights. The Proposer
underweights an issuer fully (active weight -1/N) when any passed spec scores its downgrade
probability above ``ENTER``, restores it to benchmark when every score is below ``EXIT`` (or
no spec scores it), and does not trade it in between. The rails are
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
BASE_RATE = 0.05  # assumed share of issuers downgraded within 4 quarters
LOSS = 0.08  # assumed return lost in the quarter of a downgrade
# Leaving the benchmark and coming back is two trades of two legs each: 4 * COST per unit of
# weight. Avoiding a downgrade saves LOSS per unit. So an underweight held over the score's
# horizon pays only when the probability exceeds the base rate by 4 * COST / LOSS (0.05).
ENTER = BASE_RATE + 4 * COST / LOSS  # 0.10
# Holding an underweight costs nothing; it loses only when the name is safer than average.
EXIT = BASE_RATE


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
        top = {i: max(s.p for s in ss) for i, ss in by_issuer.items()}
        names = sorted(set(contexts) | set(self.active.index))
        current = self.active.reindex(names, fill_value=0.0)
        target = current.copy()  # between EXIT and ENTER: hold what the book has
        target[[i for i in names if top.get(i, 0.0) > ENTER]] = -1 / n
        target[[i for i in names if top.get(i, 0.0) < EXIT]] = 0.0
        target, pos_check = position_limit(target, n)
        trades, turn_check = turnover_limit(target - current)
        trades = trades[trades.abs() > 1e-12]
        self.active = current.add(trades, fill_value=0.0)
        out = []
        for issuer, dw in trades.items():
            out.append(
                Decision(
                    id=f"{t.date()}:{issuer}",
                    as_of=t,
                    issuer=issuer,
                    action="underweight" if dw < 0 else "restore",
                    size=float(self.active[issuer]),
                    reasons=_reasons(by_issuer.get(issuer, []), hot=dw < 0),
                    rail_checks={"position_limit": pos_check, "turnover_limit": turn_check},
                    cost=2 * COST * abs(float(dw)),  # the trade and its funding leg
                )
            )
        return out


def _reasons(scores: list[Score], hot: bool) -> tuple[str, ...]:
    """The specs behind the trade (above ``ENTER`` for an underweight, below ``EXIT`` for a
    restore), each followed by the fact ids its feature used."""
    picked = [s for s in scores if (s.p > ENTER if hot else s.p < EXIT)]
    return tuple(x for s in picked for x in (s.spec_id, *s.fact_ids))
