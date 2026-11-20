"""What other modules hand to p2 (Design 02 §4)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

import numpy as np
import pandas as pd


@dataclass(frozen=True)
class StrategyResult:
    returns: pd.Series  # net of costs, indexed by period end, one value per period
    gross_returns: pd.Series  # same index, before costs
    turnover: pd.Series  # one-way turnover per period, fraction of NAV
    weights: pd.DataFrame  # decision_at, entity_id, weight
    universe: pd.DataFrame  # decision_at, entity_id: who the strategy considered eligible
    features: pd.DataFrame  # decision_at, entity_id, feature_available_at, <feature columns>
    periods_per_year: int = 12
    cost_model: dict = field(default_factory=dict)
    # Optional: per-entity period returns (period_end, entity_id, ret). With it, p2 re-derives
    # the gross return from the weights and checks the execution lag instead of trusting it.
    asset_returns: pd.DataFrame | None = None


@dataclass(frozen=True)
class SignalResult:
    predictions: pd.DataFrame  # decision_at, entity_id, score, ref (reference probability), fold
    labels: pd.DataFrame  # decision_at, entity_id, label, label_start, label_end
    features: pd.DataFrame  # decision_at, entity_id, feature_available_at, ...
    task: Literal["binary", "continuous"]
    reference_model: str  # what "no skill" means, e.g. "naive history: size decile x past events"
    # The (train, test) row indices into `labels` actually used, so p2 can recheck them.
    splits: list[tuple[np.ndarray, np.ndarray]] = field(default_factory=list)
    label_horizon: pd.DateOffset | None = None
    embargo: pd.DateOffset | None = None
