"""The deterministic half of p5: expression -> p1 backtest -> p2 verdict (ADR-0031).

The grid is the decisions whose next month has a return. The holdout is its last 36 decisions;
discovery trades from ``grid[MAX_LAG]`` (so every trial, with any lag the language allows, starts
on the same date and has no leading months with no position) up to the holdout start. An
expression is evaluated on the whole panel (it only looks backwards), then cut to the period, so
a lag at the start of the holdout reads discovery-period values, which were known then.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.stats import norm

from p1_systematic_credit import backtest, scoring
from p2_research_validation import stats as st
from p2_research_validation.contracts import StrategyResult

from .language import MAX_LAG, evaluate

HOLDOUT_MONTHS = 36
MIN_DISTINCT = 5  # distinct score values per decision (median) for a quintile sort to mean anything


@dataclass(frozen=True)
class Periods:
    grid: pd.DatetimeIndex  # every decision date of the panel

    @property
    def holdout_start(self) -> pd.Timestamp:
        return self.grid[-HOLDOUT_MONTHS]

    def discovery(self) -> pd.DatetimeIndex:
        """From ``grid[MAX_LAG]`` to the holdout start; the holdout start ends the last discovery
        period (its return is earned in discovery's final month) and is not traded here."""
        return self.grid[MAX_LAG:][self.grid[MAX_LAG:] <= self.holdout_start]

    def holdout(self) -> pd.DatetimeIndex:
        return self.grid[self.grid >= self.holdout_start]


def scores(tree: ast.expr, sign: int, feats: pd.DataFrame) -> pd.DataFrame:
    """decision_at, cik, score = sign x expression; rows with no value dropped."""
    v = evaluate(tree, feats)
    out = feats[["decision_at", "cik"]].assign(score=sign * v)
    return out[np.isfinite(out["score"])]


def backtest_period(
    sc: pd.DataFrame, feats: pd.DataFrame, rets: pd.DataFrame, grid: pd.DatetimeIndex
) -> StrategyResult:
    """p1's Q5 - Q1 backtest on the decisions in ``grid`` (the last one is not traded)."""
    traded = sc[sc["decision_at"].isin(grid[:-1])]
    if traded.empty:
        raise ValueError("the expression has no value on any decision of the period")
    # A score with no spread across issuers would be sorted by issuer id alone (ties go by cik).
    if traded.groupby("decision_at")["score"].nunique().median() < MIN_DISTINCT:
        raise ValueError("the score barely varies across issuers; quintiles would be by issuer id")
    traded = traded.sort_values(["decision_at", "cik"]).reset_index(drop=True)  # ties: by cik
    q = scoring.quintiles(traded)
    f = traded.merge(
        feats[["decision_at", "cik", "feature_available_at"]], on=["decision_at", "cik"]
    )
    return backtest.run(traded, q, rets, f.rename(columns={"cik": "entity_id"}), grid)


def sharpe_interval(r: pd.Series, periods_per_year: int = 12) -> dict:
    """Sharpe x sqrt(periods_per_year), its approximate 95% interval and the one-sided p-value of
    Sharpe <= 0, with se = sqrt((1 + SR^2 / 2) / T) per period (Lo 2002, iid returns: no
    correction for autocorrelation or fat tails, which p2's own statistics make)."""
    r = r.dropna()
    sr = st.sharpe(r)
    se = np.sqrt((1 + 0.5 * sr**2) / len(r))
    k = np.sqrt(periods_per_year)
    lo, hi = float((sr - 1.96 * se) * k), float((sr + 1.96 * se) * k)
    return {"sharpe_sqrt12": float(sr * k), "ci95": [lo, hi], "p_le_0": float(norm.sf(sr / se)),
            "T": len(r)}  # fmt: skip
