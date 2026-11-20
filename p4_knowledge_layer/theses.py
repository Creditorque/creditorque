"""Theses as TOML files and premise evaluation (Design 05 §6, ADR-0015).

A premise test is one comparison between sums of metric names and numbers, e.g.
``cash + revolver_availability >= debt_maturing_next_12m``. It is parsed with ``ast`` and only
names, numbers, ``+``, ``-`` and one comparison are allowed: a thesis file is data, not code.
"""

from __future__ import annotations

import ast
import operator
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

HERE = Path(__file__).parent / "theses"
OPS = {ast.GtE: operator.ge, ast.Gt: operator.gt, ast.LtE: operator.le, ast.Lt: operator.lt}


@dataclass
class Thesis:
    name: str
    direction: str
    premises: list[dict]
    falsifiers: list[str]
    max_age_days: int
    # Forms whose events count as falsifiers only with a date stated in the text (ADR-0017): in
    # a 10-Q or 10-K the fallback date is the period end, which makes an old event look new.
    require_stated_date_in: tuple[str, ...] = ()
    # Event types that count as falsifiers only with one of these direction labels (ADR-0018),
    # e.g. a covenant amendment only when the text shows the issuer needed relief.
    require_direction: dict[str, list[str]] = field(default_factory=dict)


def load(name: str = "standard") -> Thesis:
    d = tomllib.loads((HERE / f"{name}.toml").read_text())
    for p in d["premises"]:
        parse(p["test"])  # fail on load, not halfway through a replay
    f = d.get("falsifiers", {})
    return Thesis(d["name"], d["direction"], d["premises"], f.get("events", []),
                  d["max_age_days"], tuple(f.get("require_stated_date_in", ())),
                  dict(f.get("require_direction", {})))  # fmt: skip


def parse(test: str) -> ast.Compare:
    node = ast.parse(test, mode="eval").body
    if not (isinstance(node, ast.Compare) and len(node.ops) == 1 and type(node.ops[0]) in OPS):
        raise ValueError(f"premise must be one comparison: {test!r}")
    for n in ast.walk(node):
        ok = (ast.Compare, ast.BinOp, ast.Add, ast.Sub, ast.Name, ast.Load, ast.Constant,
              *OPS)  # fmt: skip
        if not isinstance(n, ok) or (isinstance(n, ast.Constant) and not _num(n.value)):
            raise ValueError(f"not allowed in a premise: {ast.dump(n)}")
    return node


def _num(x) -> bool:
    return isinstance(x, int | float) and not isinstance(x, bool)


def names(test: str) -> list[str]:
    return sorted({n.id for n in ast.walk(parse(test)) if isinstance(n, ast.Name)})


def _eval(n, v: dict):
    if isinstance(n, ast.Name):
        return v[n.id]
    if isinstance(n, ast.Constant):
        return n.value
    a, b = _eval(n.left, v), _eval(n.right, v)
    return a + b if isinstance(n.op, ast.Add) else a - b


def evaluate(test: str, values: dict[str, float]) -> bool | None:
    """True or False, or None if a name in the test has no value."""
    node = parse(test)
    if any(k not in values for k in names(test)):
        return None
    return bool(
        OPS[type(node.ops[0])](_eval(node.left, values), _eval(node.comparators[0], values))
    )


def premise_at(test: str, metrics: pd.DataFrame, t: pd.Timestamp, max_age_days: int):
    """Evaluate on one issuer's metric entities known at ``t`` (``resolve.metric_entities``):
    the latest period at which every name in the test has a value and that is at most
    ``max_age_days`` before ``t``. Figures from different periods are never mixed.
    Returns (status or None, period or None, {name: value}, [fact_id])."""
    need = names(test)
    m = metrics[metrics["predicate"].isin(need)]
    t = t.tz_convert(None) if t.tzinfo else t  # periods are naive dates
    oldest = t - pd.Timedelta(days=max_age_days)
    m = m[m["period"] >= oldest]
    for period, g in sorted(m.groupby("period"), key=lambda x: x[0], reverse=True):
        if set(need) <= set(g["predicate"]):
            g = g.set_index("predicate")
            vals = {k: float(g.loc[k, "value"]) for k in need}
            return evaluate(test, vals), period, vals, [g.loc[k, "fact_id"] for k in need]
    return None, None, {}, []
