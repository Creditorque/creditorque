"""Time-ordered splits with purging and embargo (Design 02 §5.2, learning note L03).

Every splitter takes the label panel: one row per observation with ``decision_at``,
``label_start`` and ``label_end``. Splits are positional row indices into that panel.

The test span of a fold runs from the earliest ``label_start`` to the latest ``label_end``
of its rows, not just over its decision dates: the last test rows' labels reach one horizon
past the last test decision, and a training label that overlaps that tail shares information
with the test answers.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

import numpy as np
import pandas as pd

LABEL_COLS = ("decision_at", "label_start", "label_end")
Split = tuple[np.ndarray, np.ndarray]


def _check_panel(labels: pd.DataFrame) -> None:
    missing = [c for c in LABEL_COLS if c not in labels]
    if missing:
        raise ValueError(f"label panel missing columns: {missing}")


def _test_span(labels: pd.DataFrame, test_idx: np.ndarray) -> tuple[pd.Timestamp, pd.Timestamp]:
    rows = labels.iloc[test_idx]
    return rows["label_start"].min(), rows["label_end"].max()


def purge(
    labels: pd.DataFrame,
    train_idx: np.ndarray,
    test_idx: np.ndarray,
    embargo: pd.DateOffset | pd.Timedelta | None = None,
) -> np.ndarray:
    """Drop training rows whose label interval intersects the test span, and (with
    ``embargo``) rows whose ``label_start`` falls within ``embargo`` after the span."""
    t_a, t_b = _test_span(labels, test_idx)
    tr = labels.iloc[train_idx]
    overlaps = (tr["label_start"] <= t_b) & (tr["label_end"] >= t_a)
    keep = ~overlaps
    if embargo is not None:
        keep &= ~((tr["label_start"] > t_b) & (tr["label_start"] <= t_b + embargo))
    return np.asarray(train_idx)[keep.to_numpy()]


@dataclass(frozen=True)
class WalkForward:
    """Expanding-window walk-forward. Trains only on the past, so no embargo is needed.

    ``label_horizon`` documents the purge length in code; purging itself uses each row's
    label interval, so it is exact even when horizons vary.
    """

    label_horizon: pd.DateOffset
    test_periods: int = 12
    min_train_periods: int = 60

    def split(self, labels: pd.DataFrame) -> Iterator[Split]:
        _check_panel(labels)
        dates = np.sort(labels["decision_at"].unique())
        d = labels["decision_at"].to_numpy()
        for start in range(self.min_train_periods, len(dates), self.test_periods):
            block = dates[start : start + self.test_periods]
            test_idx = np.flatnonzero(np.isin(d, block))
            train_idx = np.flatnonzero(d < block[0])
            yield purge(labels, train_idx, test_idx), test_idx

    @property
    def scheme(self) -> str:
        return "walk-forward"


@dataclass(frozen=True)
class PurgedKFold:
    """Contiguous folds in time order; each is the test block once, training on the rest
    after purging and an embargo (default: one label horizon)."""

    label_horizon: pd.DateOffset
    n_splits: int = 5
    embargo: pd.DateOffset | None = None

    def split(self, labels: pd.DataFrame) -> Iterator[Split]:
        _check_panel(labels)
        embargo = self.embargo if self.embargo is not None else self.label_horizon
        dates = np.sort(labels["decision_at"].unique())
        d = labels["decision_at"].to_numpy()
        for block in np.array_split(dates, self.n_splits):
            in_test = np.isin(d, block)
            test_idx = np.flatnonzero(in_test)
            train_idx = np.flatnonzero(~in_test)
            yield purge(labels, train_idx, test_idx, embargo), test_idx

    @property
    def scheme(self) -> str:
        return "purged k-fold"


@dataclass(frozen=True)
class LeakReport:
    n_folds: int
    n_overlap: int  # training rows whose label interval meets the test span
    n_embargo: int  # training rows starting inside the embargo after the test span
    folds_with_leak: list[int]

    @property
    def leaked(self) -> bool:
        return self.n_overlap + self.n_embargo > 0


def check_splits(
    labels: pd.DataFrame,
    splits: list[Split],
    embargo: pd.DateOffset | pd.Timedelta | None = None,
) -> LeakReport:
    """Re-derive, from the label panel, whether any split the caller used leaks.

    This does not trust the caller's splitter: it recomputes overlaps for the indices that
    were actually used.
    """
    _check_panel(labels)
    n_overlap = n_embargo = 0
    bad: list[int] = []
    for k, (train_idx, test_idx) in enumerate(splits):
        t_a, t_b = _test_span(labels, np.asarray(test_idx))
        tr = labels.iloc[np.asarray(train_idx)]
        o = int(((tr["label_start"] <= t_b) & (tr["label_end"] >= t_a)).sum())
        e = 0
        if embargo is not None:
            e = int(((tr["label_start"] > t_b) & (tr["label_start"] <= t_b + embargo)).sum())
        if o or e:
            bad.append(k)
        n_overlap += o
        n_embargo += e
    return LeakReport(len(splits), n_overlap, n_embargo, bad)
