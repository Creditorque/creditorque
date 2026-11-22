"""The p5 factor expression language (ADR-0005, ADR-0031): parsed with ``ast``, never executed.

Grammar: numbers, catalog fields, unary minus, ``+ - * /``, and the calls
``lag(x, k)``, ``delta(x, k)`` (x minus its value k decision months earlier, 1 <= k <= 12),
``rank(x)`` (percentile within the decision date), ``zscore_sector(x)`` (z-score within the
decision date and sector; sectors with fewer than p1's ``MIN_SECTOR`` names that date are pooled
into "Other", as p1 does), ``abs(x)``, ``log1p(x)``. There is no negative lag and no name for
returns, so an expression can only look backwards at point-in-time fields.

Evaluation works on wide frames (decision dates x issuers), so a lag is a shift along the
decision grid; a missing issuer-month stays missing.
"""

from __future__ import annotations

import ast

import numpy as np
import pandas as pd

from p1_systematic_credit.data import MIN_SECTOR

from .catalog import FIELDS

MAX_LAG = 12
UNARY = {"rank", "zscore_sector", "abs", "log1p"}
LAGGED = {"lag", "delta"}
BINOPS = {ast.Add: np.add, ast.Sub: np.subtract, ast.Mult: np.multiply, ast.Div: np.divide}


class ExpressionError(ValueError):
    """The expression is not in the language; the message says why."""


def parse(expr: str) -> ast.expr:
    """The checked syntax tree of ``expr``; ``ExpressionError`` if any part is not allowed."""
    try:
        tree = ast.parse(expr, mode="eval").body
    except SyntaxError as e:
        raise ExpressionError(f"syntax: {e.msg}") from None
    _check(tree)
    return tree


def _check(node: ast.AST) -> None:
    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, int | float):
            raise ExpressionError(f"constant {node.value!r} is not a number")
    elif isinstance(node, ast.Name):
        if node.id not in FIELDS:
            raise ExpressionError(f"unknown field '{node.id}'")
    elif isinstance(node, ast.UnaryOp):
        if not isinstance(node.op, ast.USub | ast.UAdd):
            raise ExpressionError("only unary minus or plus")
        _check(node.operand)
    elif isinstance(node, ast.BinOp):
        if type(node.op) not in BINOPS:
            raise ExpressionError(f"operator {type(node.op).__name__} not allowed")
        _check(node.left)
        _check(node.right)
    elif isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.keywords:
            raise ExpressionError("only plain calls with positional arguments")
        name, args = node.func.id, node.args
        if name in UNARY and len(args) == 1:
            _check(args[0])
        elif name in LAGGED and len(args) == 2:
            k = args[1]
            if not (
                isinstance(k, ast.Constant) and type(k.value) is int and 1 <= k.value <= MAX_LAG
            ):
                raise ExpressionError(f"{name} needs an integer lag from 1 to {MAX_LAG}")
            _check(args[0])
        else:
            raise ExpressionError(f"unknown call {name} with {len(args)} arguments")
    else:
        raise ExpressionError(f"{type(node).__name__} not allowed")


def fields_used(tree: ast.expr) -> set[str]:
    return {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id in FIELDS}


def evaluate(tree: ast.expr, panel: pd.DataFrame) -> pd.Series:
    """The expression per (decision_at, cik) row of ``panel`` (one row per pair), NaN where any
    input is missing or the arithmetic is undefined."""
    dates = pd.DatetimeIndex(sorted(panel["decision_at"].unique()))
    months = dates.year * 12 + dates.month
    if len(dates) > 1 and not (np.diff(months) == 1).all():
        raise ValueError("decision dates must be consecutive months for lag to mean months")
    wide = {f: panel.pivot(index="decision_at", columns="cik", values=f).reindex(dates)
            for f in fields_used(tree)}  # fmt: skip
    sector = panel.pivot(index="decision_at", columns="cik", values="sector").reindex(dates)
    out = _eval(tree, wide, sector)
    if not isinstance(out, pd.DataFrame):  # a constant expression ranks nothing
        out = pd.DataFrame(np.nan, index=dates, columns=sector.columns)
    out = out.replace([np.inf, -np.inf], np.nan)
    long = out.stack(future_stack=True).rename("value")
    idx = pd.MultiIndex.from_frame(panel[["decision_at", "cik"]])
    return long.reindex(idx).set_axis(panel.index)


def _finite(v):
    """Inf (a division by zero) becomes NaN at once, so it never ranks or z-scores as extreme."""
    return v.replace([np.inf, -np.inf], np.nan) if isinstance(v, pd.DataFrame) else v


def _eval(node, wide, sector):
    if isinstance(node, ast.Constant):
        return float(node.value)
    if isinstance(node, ast.Name):
        return wide[node.id]
    if isinstance(node, ast.UnaryOp):
        v = _eval(node.operand, wide, sector)
        return -v if isinstance(node.op, ast.USub) else v
    if isinstance(node, ast.BinOp):
        with np.errstate(divide="ignore", invalid="ignore"):
            return _finite(BINOPS[type(node.op)](_eval(node.left, wide, sector),
                                         _eval(node.right, wide, sector)))  # fmt: skip
    name, args = node.func.id, node.args
    x = _eval(args[0], wide, sector)
    if not isinstance(x, pd.DataFrame):
        x = pd.DataFrame(x, index=sector.index, columns=sector.columns)
    if name == "lag":
        return x.shift(args[1].value)
    if name == "delta":
        return x - x.shift(args[1].value)
    if name == "rank":
        return x.rank(axis=1, pct=True)
    if name == "abs":
        return x.abs()
    if name == "log1p":
        with np.errstate(invalid="ignore", divide="ignore"):
            return _finite(np.log1p(x.where(x > -1)))
    # zscore_sector: within each decision date and sector
    long = pd.DataFrame({"x": x.stack(future_stack=True),
                         "s": sector.stack(future_stack=True)})  # fmt: skip
    long = long[long["x"].notna() & long["s"].notna()]
    n = long.groupby([long.index.get_level_values(0), long["s"]])["x"].transform("size")
    long["s"] = long["s"].where(n >= MIN_SECTOR, "Other")
    g = long.groupby([long.index.get_level_values(0), long["s"]])["x"]
    z = (long["x"] - g.transform("mean")) / g.transform("std")
    return z.where(np.isfinite(z)).unstack().reindex(index=x.index, columns=x.columns)
