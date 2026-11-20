import numpy as np
import pandas as pd
import pytest

from p2_research_validation.splits import PurgedKFold, WalkForward, check_splits


def panel(n: int = 12, horizon: int = 2) -> pd.DataFrame:
    d = pd.date_range("2020-01-31", periods=n, freq="ME")
    return pd.DataFrame(
        {"decision_at": d, "label_start": d, "label_end": d + pd.offsets.MonthEnd(horizon)}
    )


def test_purged_kfold_hand_built_example():
    # 12 monthly rows, 2-month labels, 3 folds of 4 rows. Middle fold = rows 4..7.
    # Test span runs to row 7's label end (row 9's date). Rows 2, 3 overlap before it;
    # rows 8, 9 overlap after it; rows 10, 11 start inside the 2-month embargo. Only 0, 1 remain.
    splits = list(PurgedKFold(pd.offsets.MonthEnd(2), n_splits=3).split(panel()))
    train, test = splits[1]
    assert test.tolist() == [4, 5, 6, 7]
    assert train.tolist() == [0, 1]


def test_walk_forward_trains_only_on_purged_past():
    lab = panel(24, horizon=3)
    for train, test in WalkForward(
        pd.offsets.MonthEnd(3), test_periods=4, min_train_periods=8
    ).split(lab):
        assert lab["decision_at"].iloc[train].max() < lab["decision_at"].iloc[test].min()
        assert lab["label_end"].iloc[train].max() < lab["label_start"].iloc[test].min()


@pytest.mark.parametrize("seed", range(5))
def test_purged_kfold_never_leaks_with_random_horizons(seed):
    rng = np.random.default_rng(seed)
    d = pd.date_range("2010-01-31", periods=120, freq="ME").repeat(3)
    h = rng.integers(1, 13, len(d))
    lab = pd.DataFrame(
        {
            "decision_at": d,
            "label_start": d,
            "label_end": [x + pd.offsets.MonthEnd(int(k)) for x, k in zip(d, h, strict=True)],
        }
    )
    embargo = pd.offsets.MonthEnd(12)
    splits = list(PurgedKFold(pd.offsets.MonthEnd(12), n_splits=5).split(lab))
    assert not check_splits(lab, splits, embargo).leaked


def test_check_splits_flags_shuffled_kfold_on_overlapping_labels():
    lab = panel(60, horizon=12)
    idx = np.random.default_rng(0).permutation(60)
    folds = np.array_split(idx, 5)
    splits = [(np.setdiff1d(idx, f), f) for f in folds]
    report = check_splits(lab, splits, pd.offsets.MonthEnd(12))
    assert report.leaked and report.n_overlap > 0
