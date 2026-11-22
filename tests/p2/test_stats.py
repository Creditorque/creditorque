"""Known values and defining properties of the p2 statistics (Design 02 §9)."""

import numpy as np
import pandas as pd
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


# --- Signal tests (ADR-0033) -----------------------------------------------------------


def _signal_frame(d, dates, entities):
    """Rows whose loss difference is exactly ``d``: label 0, score 0, ref = sqrt(d) or, for a
    negative d, ref 0 and score = sqrt(-d)."""
    d = np.asarray(d, float)
    return pd.DataFrame({
        "decision_at": pd.to_datetime("2020-01-31") + pd.to_timedelta(np.asarray(dates) * 30, "D"),
        "entity_id": entities, "label": 0.0,
        "ref": np.sqrt(np.clip(d, 0, None)), "score": np.sqrt(np.clip(-d, 0, None)),
    })  # fmt: skip


def test_signflip_known_values_and_block_layout():
    # 7 dates, block 2 -> 3 blocks, the short last date joins block 3: means 1, 2, 6.
    df = _signal_frame([1, 1, 2, 2, 3, 6, 9], range(7), list("abcdefg"))
    # Only the all-plus assignment reaches the observed sum of 9: 1 of 2^3.
    assert st.block_signflip_pvalue(df, block=2) == (1 / 8, 3)
    # Means 1, 2, -6: the sums are +-9, +-7, +-5, +-3 and five of the eight are >= -3.
    worse = _signal_frame([1, 1, 2, 2, -3, -6, -9], range(7), list("abcdefg"))
    assert st.block_signflip_pvalue(worse, block=2) == (5 / 8, 3)
    # Ties count: means 1, -1 give sums 2, 0, 0, -2 and three are >= 0. No skill at all: p = 1.
    assert st.block_signflip_pvalue(_signal_frame([1, -1], [0, 1], ["a", "b"]), 1)[0] == 0.75
    assert st.block_signflip_pvalue(_signal_frame([0, 0], [0, 1], ["a", "b"]), 1)[0] == 1.0


def test_signflip_cannot_go_below_one_over_two_to_the_blocks():
    # The defining limit (ADR-0033): B blocks cannot support a p-value below 1 / 2^B, however
    # large and steady the skill. Three blocks never clear 0.025; six blocks can.
    for b in (1, 3, 6, 10):
        df = _signal_frame(np.full(4 * b, 5.0), range(4 * b), np.arange(4 * b))
        assert st.block_signflip_pvalue(df, block=4) == (1 / 2**b, b)


def test_signflip_holds_its_level_without_normality():
    # Defining property: exact under symmetry, so with no skill p <= a happens at most a of the
    # time, here with 10 blocks of very unequal spread and heavy tails (t with 2 degrees of
    # freedom), where a t-test has no guarantee.
    rng = np.random.default_rng(13)
    dates = np.repeat(np.arange(10), 5)
    scale = np.repeat(np.array([0.1, 0.1, 0.1, 1, 1, 1, 1, 5, 5, 20]), 5)
    ps = np.array([
        st.block_signflip_pvalue(
            _signal_frame(scale * rng.standard_t(2, size=50), dates, np.arange(50)), block=1
        )[0]
        for _ in range(4000)
    ])  # fmt: skip
    for a in (0.05, 0.025, 0.0045):
        assert (ps <= a).mean() <= a + 3 * np.sqrt(a / 4000)
    assert (ps <= 0.05).mean() > 0.03  # and not far below it: the test is not just strict


def test_signflip_random_assignments_agree_with_the_exact_count(monkeypatch):
    d = np.random.default_rng(14).normal(0.4, 1, 14)
    df = _signal_frame(d, range(14), np.arange(14))
    exact, _ = st.block_signflip_pvalue(df, block=1)
    monkeypatch.setattr(st, "SIGNFLIP_EXACT_MAX_BLOCKS", 8)
    drawn, b = st.block_signflip_pvalue(df, block=1)
    assert b == 14 and drawn == pytest.approx(exact, abs=4 * np.sqrt(exact / st.SIGNFLIP_DRAWS))


def test_block_t_pvalue_known_value():
    # ADR-0033 option 3, kept for the bench only (F78).
    df = _signal_frame([1, 1, 2, 2, 3, 6, 9], range(7), list("abcdefg"))
    p, b = st.block_t_pvalue(df, block=2)
    means = np.array([1.0, 2.0, 6.0])
    t = means.mean() / (means.std(ddof=1) / np.sqrt(3))
    assert b == 3 and p == pytest.approx(float(sps.t.sf(t, 2)))
    # Fewer than two blocks, or no spread between blocks, is no evidence.
    assert st.block_t_pvalue(df, block=4) == (1.0, 1)
    assert st.block_t_pvalue(_signal_frame([1, 1, 1, 1], range(4), list("abcd")), 2)[0] == 1.0


def test_block_t_test_holds_its_level_for_normal_block_means():
    # Defining property of option 3: with no skill and 3 blocks of 4 dates, p <= a happens
    # about a of the time, also far in the tail where the old bootstrap gave 1.8% at 0.0045
    # (F77). Rows share a date shock, so dates, not rows, are the evidence.
    rng = np.random.default_rng(11)
    dates = np.repeat(np.arange(12), 50)
    ps = np.array([
        st.block_t_pvalue(
            _signal_frame(rng.normal(size=12)[dates] + rng.normal(size=600), dates, np.arange(600)),
            block=4,
        )[0]
        for _ in range(4000)
    ])  # fmt: skip
    assert (ps <= 0.05).mean() == pytest.approx(0.05, abs=0.012)
    assert (ps <= 0.0045).mean() <= 0.009


def test_cluster_t_pvalue_known_value():
    # Issuer a: rows 1, 3; issuer b: 2; issuer c: 6. Mean 3; centred sums -2, -1, 3.
    df = _signal_frame([1, 3, 2, 6], [0, 1, 0, 0], ["a", "a", "b", "c"])
    p, g = st.cluster_t_pvalue(df)
    se = np.sqrt(3 / 2 * (4 + 1 + 9)) / 4
    assert g == 3 and p == pytest.approx(float(sps.t.sf(3 / se, 2)))
    assert st.cluster_t_pvalue(_signal_frame([1, 2], [0, 1], ["a", "a"])) == (1.0, 1)


def test_cluster_test_keeps_rows_without_an_issuer_id_as_one_cluster():
    # Dropping them from the variance while keeping them in the mean would understate it.
    named = _signal_frame([1, 3, 2, 6], [0, 1, 0, 0], ["a", "a", "b", "c"])
    unnamed = named.assign(entity_id=["a", "a", None, "c"])
    assert st.cluster_t_pvalue(unnamed) == st.cluster_t_pvalue(named)


def test_cluster_test_with_one_row_per_issuer_is_the_one_sample_t_test():
    d = np.random.default_rng(3).normal(0.3, 1, 40)
    p, _ = st.cluster_t_pvalue(_signal_frame(d, np.zeros(40), np.arange(40)))
    assert p == pytest.approx(sps.ttest_1samp(d, 0, alternative="greater").pvalue)


def test_issuer_test_holds_its_level_when_issuers_persist_and_row_test_would_not():
    # 30 issuers x 20 dates; each issuer has its own persistent loss difference with mean 0.
    rng = np.random.default_rng(12)
    ent, dates = np.repeat(np.arange(30), 20), np.tile(np.arange(20), 30)
    ps, naive = [], []
    for _ in range(3000):
        d = rng.normal(size=30)[ent] + 0.5 * rng.normal(size=600)
        ps.append(st.cluster_t_pvalue(_signal_frame(d, dates, ent))[0])
        naive.append(d.mean() / (d.std(ddof=1) / np.sqrt(600)) > 1.96)
    assert (np.array(ps) <= 0.025).mean() == pytest.approx(0.025, abs=0.01)
    assert np.mean(naive) > 0.2  # treating rows as independent rejects far too often
