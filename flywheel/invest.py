"""Systematic Credit (stage 4) in seven named parts (Design 08 §4, ADR-0042).

1. Universe (``universe``): the issuers known at t; the benchmark holds each at 1/N.
2. Alpha model (``alpha``): a score's edge is its probability minus its own reference, the
   rate of someone with no signal (ADR-0039); an issuer's edge is its largest.
3. Risk model (``position_limit``, ``theme_limit``): no active weight beyond [-1/N, 0], and
   the active weights of the issuers linked to one theme sum to at most ``THEME_CAP`` in size.
   Issuers of one theme share one cause, so a wrong call on the theme is wrong on all of them
   at once; the issuers linked to no theme share none and have no group cap.
4. Cost model (``cost``): ``COST`` on each of a trade's two legs. The book stays fully
   invested (ADR-0035): what an underweight frees is spread over the other names.
5. Portfolio construction (``construct``): underweight an issuer fully (active weight -1/N)
   when its edge is above ``ENTER_EDGE``, restore it to benchmark when every edge is below
   ``EXIT_EDGE`` (or no source scores it), and hold in between. The risk model then scales a
   held weight with the rest of its theme, so inside a scaled theme a hold can still trade.
6. Execution (``turnover_limit``): total traded weight per turn at most ``MAX_TURNOVER``,
   every trade scaled by one factor.
7. Attribution: an underweight names its ``sources``, the specs and skills whose edge opened
   it; Outcomes (``learn``) keeps one account per source from them.

The parts are numbered as in Design 08 and run each turn in the order 1, 2, 5, 3, 6, 4, 7.
The limits are pure functions. Every trade moves the book from the
weights it holds toward a target inside the theme cap, by one factor of at most 1, and the
themes' members do not change after the first turn, so the cap holds after execution too.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .contracts import Context, Decision, Score

MAX_TURNOVER = 0.05  # traded weight per turn: 10 full underweights at N = 200 (convention)
COST = 0.0010  # 10 bp per unit of traded weight, on each of a trade's two legs (convention)
LOSS = 0.08  # assumed return lost in the quarter of a downgrade
# One theme's active weights sum to at most half a turn's turnover in size: a theme bet that
# proves wrong can be closed in one turn with half the turn's trading left for the rest of the
# book. The half is a convention; with 10 issuers a theme at N = 200 it allows the weight of
# 5 full underweights. Revisit if themes differ in size or an issuer's loss is not fixed.
THEME_CAP = MAX_TURNOVER / 2
# Leaving the benchmark and coming back is two trades of two legs each: 4 * COST per unit of
# weight. The weight an underweight frees goes to the other names, so it saves LOSS times the
# name's probability in excess of theirs. The names' average is not a constant: every score
# carries it as ``ref``, measured on the rows its fit used. So an underweight held over the
# score's horizon pays only when the edge p - ref exceeds 4 * COST / LOSS.
ENTER_EDGE = 4 * COST / LOSS  # 0.05
# Holding an underweight costs nothing; it loses only when the name is safer than average.
EXIT_EDGE = 0.0


def universe(contexts: dict[str, Context], held: pd.Index) -> tuple[list[str], int]:
    """The names the book may hold weight in at t, and N: the issuers known at t."""
    return sorted(set(contexts) | set(held)), len(contexts)


def alpha(scores: list[Score]) -> tuple[dict[str, float], dict[str, list[Score]]]:
    """Each scored issuer's edge (its largest ``p - ref``), and its scores."""
    by_issuer: dict[str, list[Score]] = {}
    for s in scores:
        by_issuer.setdefault(s.issuer, []).append(s)
    return {i: max(s.p - s.ref for s in ss) for i, ss in by_issuer.items()}, by_issuer


def construct(current: pd.Series, edge: dict[str, float], n: int) -> pd.Series:
    """The target active weights before any limit: enter, exit, or hold what the book has."""
    target = current.copy()
    target[[i for i in current.index if edge.get(i, -np.inf) > ENTER_EDGE]] = -1 / n
    target[[i for i in current.index if edge.get(i, -np.inf) < EXIT_EDGE]] = 0.0
    return target


def position_limit(target: pd.Series, n: int) -> tuple[pd.Series, str]:
    """Clip active weights to [-1/N, 0]: the book never shorts below zero holding and takes no
    overweights in v0."""
    clipped = target.clip(-1 / n, 0.0)
    return clipped, "clipped" if not np.allclose(clipped, target) else "pass"


def theme_weight(active: pd.Series | dict[str, float], members: tuple[str, ...]) -> float:
    """The size of the sum of one theme's active weights (the book holds none above zero)."""
    return abs(float(sum(active.get(i, 0.0) for i in members)))


def theme_limit(
    target: pd.Series, themes: dict[str, tuple[str, ...]], cap: float = THEME_CAP
) -> tuple[pd.Series, str]:
    """Scale each theme's active weights by one factor so their sum is at most ``cap`` in
    size. Applied after ``position_limit``, so every weight is at most zero and a theme's
    size is the size of its sum. Scaling only shrinks weights, so a theme scaled earlier stays
    within the cap when an issuer it shares with a later theme is scaled again. A weight
    trimmed this way is a restore with no reasons: ``rail_checks`` names the theme."""
    out, scaled = target.copy(), []
    for theme in sorted(themes):
        mine = [i for i in themes[theme] if i in out.index]
        total = theme_weight(out, tuple(mine))
        if total > cap:
            out[mine] *= cap / total
            scaled.append(f"{theme} {cap / total:.3f}")
    return out, "scaled " + ", ".join(scaled) if scaled else "pass"


def turnover_limit(trades: pd.Series, cap: float = MAX_TURNOVER) -> tuple[pd.Series, str]:
    """Scale all trades by one factor so their total absolute size is at most ``cap``."""
    total = float(trades.abs().sum())
    if total <= cap:
        return trades, "pass"
    k = cap / total
    return trades * k, f"scaled {k:.3f}"


def cost(dw: float) -> float:
    """The cost of one trade: the trade and its funding leg."""
    return 2 * COST * abs(dw)


@dataclass
class Invest:
    active: pd.Series = field(default_factory=lambda: pd.Series(dtype=float))
    checks: dict[str, str] = field(default_factory=dict)  # the last turn's limits, as applied
    traded: float = 0.0  # the last turn's turnover: the sum of the sizes of its trades

    def run(
        self,
        t: pd.Timestamp,
        scores: list[Score],
        contexts: dict[str, Context],
        themes: dict[str, tuple[str, ...]] | None = None,
    ) -> list[Decision]:
        """``contexts`` is the universe known at t; ``themes`` maps each theme known at t to
        the issuers linked to it (none: no theme cap)."""
        names, n = universe(contexts, self.active.index)
        edge, by_issuer = alpha(scores)
        current = self.active.reindex(names, fill_value=0.0)
        target, pos_check = position_limit(construct(current, edge, n), n)
        target, theme_check = theme_limit(target, themes or {})
        trades, turn_check = turnover_limit(target - current)
        trades = trades[trades.abs() > 1e-12]
        self.active = current.add(trades, fill_value=0.0)
        self.traded = float(trades.abs().sum())
        self.checks = {"position_limit": pos_check, "theme_limit": theme_check,
                       "turnover_limit": turn_check}  # fmt: skip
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
                    rail_checks=self.checks,
                    cost=cost(float(dw)),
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
