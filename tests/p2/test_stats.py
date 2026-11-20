"""Known values and defining properties of the p2 statistics (Design 02 §9)."""

import numpy as np
import pytest
from scipy import stats as sps

from p2_research_validation import stats as st


def test_psr_for_gaussian_moments():
    # With skew 0 and kurtosis 3 the denominator is sqrt(1 + SR^2 / 2), not 1: the standard
    # error of an estimated Sharpe grows with the Sharpe itself. It is close to 1 for small SR.
    sr, t = 0.2, 120
    expected = sps.norm.cdf(sr * np.sqrt(t - 1) / np.sqrt(1 + sr**2 / 2))
    assert st.psr(sr, t, 0.0, 3.0) == pytest.approx(expected)
    assert st.psr(0.02, t) == pytest.approx(sps.norm.cdf(0.02 * np.sqrt(t - 1)), abs=1e-4)


def test_psr_increases_with_sample_length():
    assert st.psr(0.1, 60) < st.psr(0.1, 120) < st.psr(0.1, 240)


@pytest.mark.parametrize("n", [10, 100, 1000])
def test_expected_max_sharpe_matches_monte_carlo(n):
    rng = np.random.default_rng(n)
    t = 60
    sims = rng.standard_normal((20_000, n)) / np.sqrt(t - 1)  # Sharpe estimates under the null
    mc = sims.max(axis=1).mean()
    assert st.expected_max_sharpe(n, 1 / (t - 1)) == pytest.approx(mc, rel=0.03)


def test_expected_max_sharpe_learning_note_value():
    # L02 table: N = 200, T = 60 -> 2.77 standard errors.
    assert st.expected_max_sharpe(200, 1 / 59) * np.sqrt(59) == pytest.approx(2.77, abs=0.01)


def test_expected_max_sharpe_increases_with_n_and_is_zero_at_one():
    vals = [st.expected_max_sharpe(n, 0.01) for n in (1, 2, 10, 100)]
    assert vals[0] == 0.0
    assert all(a < b for a, b in zip(vals, vals[1:], strict=False))


def test_dsr_equals_psr0_when_one_trial_and_decreases_with_n():
    r = np.random.default_rng(1).normal(0.01, 0.03, 120)
    t = st.sharpe_test(r, n_trials=1)
    assert t.dsr == pytest.approx(t.psr0)
    d = [st.dsr(r, n) for n in (1, 10, 100)]
    assert d[0] > d[1] > d[2]


def test_effective_t_shrinks_for_autocorrelation_at_any_lag():
    rng = np.random.default_rng(2)
    e = rng.standard_normal(5000)
    ar = np.empty_like(e)
    ar[0] = e[0]
    for i in range(1, len(e)):
        ar[i] = 0.5 * ar[i - 1] + e[i]
    t_eff, rho = st.effective_t(ar)
    assert rho == pytest.approx(0.5, abs=0.05)
    assert t_eff == pytest.approx(5000 * (1 - rho) / (1 + rho))
    assert st.effective_t(e)[0] == pytest.approx(5000, rel=0.05)  # white noise: ~ T
    ma3 = e[3:] + 0.8 * e[:-3]  # rho1 = 0, smoothed at lag 3: lag 1 alone would miss it
    assert abs(st.effective_t(ma3)[1]) < 0.05
    assert st.effective_t(ma3)[0] < 0.65 * len(ma3)  # true factor 1.98, Bartlett ~1.75


def test_pbo_low_for_one_strong_trial_among_noise():
    rng = np.random.default_rng(3)
    m = rng.standard_normal((240, 20)) * 0.03
    m[:, 0] += 0.02
    assert st.pbo_cscv(m).pbo < 0.05


@pytest.mark.parametrize("n", [5, 7, 20])
def test_pbo_on_pure_noise_averages_one_half(n):
    # Odd N included: a winner exactly at the median counts as half (ADR-0008 item 4).
    # Before that fix, N = 5 averaged about 0.60.
    pbos = [
        st.pbo_cscv(np.random.default_rng(s).standard_normal((240, n)), S=8).pbo for s in range(100)
    ]
    assert 0.45 <= np.mean(pbos) <= 0.55


def test_pbo_not_assessed_for_few_or_near_identical_trials():
    rng = np.random.default_rng(4)
    assert st.pbo_cscv(rng.standard_normal((240, 3))).status == "too few trials"
    base = rng.standard_normal((240, 1))
    copies = base + 0.01 * rng.standard_normal((240, 6))
    assert st.pbo_cscv(copies).status == "low variety"


def test_pbo_drops_oldest_rows_and_samples_large_split_counts():
    m = np.random.default_rng(5).standard_normal((250, 6))
    full = st.pbo_cscv(m, S=16)
    assert full.dropped_rows == 250 % 16 and full.n_splits == 12_870
    sampled = st.pbo_cscv(m, S=24, max_splits=2000)
    assert sampled.n_splits == 2000


def test_benjamini_hochberg_textbook_example():
    # Benjamini and Hochberg (1995), 15 p-values; at q = 0.05 the first four are rejected.
    p = [0.0001, 0.0004, 0.0019, 0.0095, 0.0201, 0.0278, 0.0298, 0.0344,
         0.0459, 0.3240, 0.4262, 0.5719, 0.6528, 0.7590, 1.0000]  # fmt: skip
    rejected, _ = st.benjamini_hochberg(p, q=0.05)
    assert rejected.sum() == 4 and rejected[:4].all()


def test_benjamini_hochberg_never_rejects_more_than_unadjusted():
    p = np.random.default_rng(6).uniform(size=200)
    rejected, adjusted = st.benjamini_hochberg(p, q=0.10)
    assert rejected.sum() <= (p <= 0.10).sum()
    assert (adjusted >= p).all()


def test_brier_skill_and_auc():
    y = np.array([0, 0, 1, 1])
    assert st.brier_skill(y, y, np.full(4, 0.5)) == 1.0
    assert st.auc(y, [0.1, 0.2, 0.8, 0.9]) == 1.0
    assert st.auc(y, [0.9, 0.8, 0.2, 0.1]) == 0.0


def test_annualize_without_autocorrelation_is_sqrt_q():
    assert st.annualize(0.2, 12) == pytest.approx(0.2 * np.sqrt(12))
