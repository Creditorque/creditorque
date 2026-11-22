"""The logistic fit behind Design 08's honest-power numbers: known values and the defining
property of a clustered standard error."""

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from flywheel_honest_power import _fit  # noqa: E402


def _data(n, b, seed=0, a=-2.0):
    rng = np.random.default_rng(seed)
    x = rng.normal(size=n)
    y = (rng.random(n) < 1 / (1 + np.exp(-(a + b * x)))).astype(float)
    return x, y


def test_recovers_a_known_slope():
    x, y = _data(50_000, b=0.7)
    b, t, _ = _fit(x, y, np.arange(len(x)))
    se = b / t
    assert abs(b - 0.7) < 3 * se


def test_singleton_clusters_match_the_ordinary_error_when_the_model_is_right():
    x, y = _data(50_000, b=0.7, seed=1)
    _, t, t_cl = _fit(x, y, np.arange(len(x)))
    assert abs(t_cl / t - 1) < 0.05


def test_copying_every_row_into_its_original_cluster_leaves_the_clustered_error_unchanged():
    # Defining property: duplicated evidence is not new evidence. The ordinary t grows by
    # sqrt(2); the clustered t does not move.
    x, y = _data(5_000, b=0.5, seed=2)
    g = np.arange(len(x))
    b1, t1, c1 = _fit(x, y, g)
    b2, t2, c2 = _fit(np.r_[x, x], np.r_[y, y], np.r_[g, g])
    assert abs(b2 - b1) < 1e-8
    assert abs(t2 / t1 - np.sqrt(2)) < 1e-6
    assert abs(c2 / c1 - 1) < 1e-6
