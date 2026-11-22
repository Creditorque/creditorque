"""Statistics for judging backtests and signals (Design 02 §5.3).

All Sharpe ratios here are per period (e.g. monthly). Annualize only for display
(``annualize``); every test uses per-period values, so units never mix.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from itertools import combinations
from math import comb

import numpy as np
import pandas as pd
from scipy import stats as sps

EULER_GAMMA = 0.5772156649015329
# Lags used for the effective sample size: one year of monthly data (ADR-0008 item 5).
EFFECTIVE_T_LAGS = 12
# Lag-1 autocorrelation above this also applies the AR(1) correction (Design 02, "Why these
# choices"); it is the only one that keeps shrinking T as returns approach a random walk.
RHO_THRESHOLD = 0.1
# Fewer completed trials than this: the cross-sectional variance of Sharpe ratios is too noisy.
MIN_TRIALS_FOR_VARIANCE = 5


def _clean(returns) -> np.ndarray:
    r = np.asarray(returns, dtype=float)
    return r[~np.isnan(r)]


def sharpe(returns) -> float:
    """Per-period Sharpe ratio: mean / sample standard deviation."""
    r = _clean(returns)
    sd = r.std(ddof=1)
    return float(r.mean() / sd) if sd > 0 else 0.0


def autocorr1(returns) -> float:
    """First-order autocorrelation."""
    r = _clean(returns)
    if len(r) < 3 or r.std() == 0:
        return 0.0
    return float(np.corrcoef(r[:-1], r[1:])[0, 1])


def autocorr(returns, k: int) -> float:
    r = _clean(returns)
    if len(r) <= k + 2 or r.std() == 0:
        return 0.0
    return float(np.corrcoef(r[:-k], r[k:])[0, 1])


def effective_t(returns, max_lag: int = EFFECTIVE_T_LAGS) -> tuple[float, float]:
    """(T used by tests, rho1). T_eff = T / f, where f is the larger of
    - 1 (negative autocorrelation never inflates T: that would be the optimistic side),
    - the Bartlett long-run variance factor 1 + 2 sum_k (1 - k/(L+1)) rho_k, k = 1..L,
      L = min(max_lag, T // 4) (ADR-0008 item 5: catches smoothing at lags beyond 1, e.g.
      r_t = e_t + 0.8 e_(t-3), whose rho1 is 0),
    - the AR(1) factor (1 + rho1)/(1 - rho1) when rho1 > RHO_THRESHOLD (the truncated sum
      is capped at 1 + L, so it alone would let a near random walk keep T_eff around T/13).
    """
    r = _clean(returns)
    t = float(len(r))
    rho = autocorr1(r)
    lags = min(max_lag, len(r) // 4)
    factor = 1.0 + 2.0 * sum((1 - k / (lags + 1)) * autocorr(r, k) for k in range(1, lags + 1))
    if rho > RHO_THRESHOLD:
        factor = max(factor, (1 + rho) / (1 - rho) if rho < 1 else np.inf)
    return t / max(1.0, factor), rho


def annualize(sr: float, periods_per_year: int, returns=None) -> float:
    """Annualized Sharpe for display. With ``returns``, uses Lo's (2002) eta(q) correction
    for autocorrelation over all q - 1 lags instead of sqrt(q)."""
    q = periods_per_year
    if returns is None:
        return sr * np.sqrt(q)
    r = _clean(returns)
    if len(r) <= q or r.std() == 0:
        return sr * np.sqrt(q)
    rhos = [np.corrcoef(r[:-k], r[k:])[0, 1] for k in range(1, q)]
    denom = q + 2 * sum((q - k) * rho for k, rho in zip(range(1, q), rhos, strict=True))
    return sr * q / np.sqrt(denom) if denom > 0 else sr * np.sqrt(q)


def psr(sr: float, t: float, skew: float = 0.0, kurt: float = 3.0, sr_star: float = 0.0) -> float:
    """Probabilistic Sharpe Ratio: P(true SR > sr_star). ``kurt`` is raw kurtosis (3 = normal)."""
    var = 1 - skew * sr + (kurt - 1) / 4 * sr**2
    if t <= 1 or var <= 0:
        return float("nan")
    z = (sr - sr_star) * np.sqrt(t - 1) / np.sqrt(var)
    return float(sps.norm.cdf(z))


def expected_max_sharpe(n_trials: int, var_sr: float) -> float:
    """Expected maximum per-period Sharpe of ``n_trials`` zero-skill trials whose estimated
    Sharpe ratios have variance ``var_sr``. Returns 0 for N = 1 (formula undefined there)."""
    if n_trials <= 1:
        return 0.0
    n = float(n_trials)
    z = (1 - EULER_GAMMA) * sps.norm.ppf(1 - 1 / n) + EULER_GAMMA * sps.norm.ppf(1 - 1 / (n * np.e))
    return float(np.sqrt(var_sr) * z)


@dataclass(frozen=True)
class SharpeTest:
    sharpe: float  # per period
    t: int
    t_eff: float
    rho1: float
    skew: float
    kurt: float
    psr0: float
    sr0: float  # deflation benchmark (expected max Sharpe of N noise trials)
    dsr: float
    n_trials: int
    var_sr: float
    var_sr_source: str  # "family", "null floor" or "null"


def sharpe_test(
    returns, n_trials: int = 1, family_sharpes=None, max_lag: int = EFFECTIVE_T_LAGS
) -> SharpeTest:
    """PSR and DSR for one return series selected from ``n_trials`` tries.

    ``family_sharpes``: per-period Sharpe ratios of the family's completed trials. With fewer
    than MIN_TRIALS_FOR_VARIANCE of them, the null sampling variance 1/(T_eff - 1) is used;
    with more, their variance, but never below that null variance (ADR-0009 item 1).
    """
    r = _clean(returns)
    sr = sharpe(r)
    t_eff, rho = effective_t(r, max_lag)  # max_lag = periods per year (ADR-0008 item 5)
    skew = float(sps.skew(r, bias=False)) if len(r) > 3 else 0.0
    kurt = float(sps.kurtosis(r, fisher=False, bias=False)) if len(r) > 4 else 3.0
    fam = None if family_sharpes is None else _clean(family_sharpes)
    var_null = 1.0 / max(t_eff - 1, 1.0)
    if fam is not None and len(fam) >= MIN_TRIALS_FOR_VARIANCE:
        # ADR-0009 item 1: noise trials spread at least by their sampling variance. Less means
        # the completed trials are near-copies and say nothing about the ones not run.
        v_fam = float(fam.var(ddof=1))
        var_sr, source = (v_fam, "family") if v_fam >= var_null else (var_null, "null floor")
    else:
        var_sr, source = var_null, "null"
    sr0 = expected_max_sharpe(n_trials, var_sr)
    return SharpeTest(
        sharpe=sr,
        t=len(r),
        t_eff=t_eff,
        rho1=rho,
        skew=skew,
        kurt=kurt,
        psr0=psr(sr, t_eff, skew, kurt, 0.0),
        sr0=sr0,
        dsr=psr(sr, t_eff, skew, kurt, sr0),
        n_trials=n_trials,
        var_sr=var_sr,
        var_sr_source=source,
    )


def dsr(returns, n_trials: int, family_sharpes=None) -> float:
    """Deflated Sharpe Ratio: PSR against the expected best of ``n_trials`` noise trials."""
    return sharpe_test(returns, n_trials, family_sharpes).dsr


# --- Probability of Backtest Overfitting (CSCV) -------------------------------------------

LOW_VARIETY_CORR = 0.95
MIN_TRIALS_FOR_PBO = 4


@dataclass(frozen=True)
class PBOResult:
    pbo: float | None  # None = not assessed
    status: str  # "assessed", "too few trials", "low variety"
    S: int
    n_splits: int
    dropped_rows: int
    median_corr: float
    logits: np.ndarray  # one lambda per split
    is_sharpe: np.ndarray  # in-sample Sharpe of the IS winner, per split
    oos_sharpe: np.ndarray  # its out-of-sample Sharpe, per split
    degradation_slope: float  # OLS slope of OOS on IS Sharpe of the winner


def _median_pairwise_corr(m: np.ndarray) -> float:
    c = np.corrcoef(m, rowvar=False)
    iu = np.triu_indices_from(c, k=1)
    return float(np.nanmedian(c[iu]))


def pbo_cscv(
    matrix,
    S: int = 16,
    max_splits: int | None = 20_000,
    seed: int = 0,
) -> PBOResult:
    """PBO by combinatorially symmetric cross-validation (Bailey et al., 2017).

    ``matrix``: T periods x N trials of per-period returns (rows in time order).
    The oldest T mod S rows are dropped so blocks are equal. When C(S, S/2) exceeds
    ``max_splits``, a seeded random sample of that many splits is used.
    """
    m = np.asarray(matrix, dtype=float)
    t, n = m.shape
    empty = np.array([])
    median_corr = _median_pairwise_corr(m) if n >= 2 else float("nan")
    if n < MIN_TRIALS_FOR_PBO:
        return PBOResult(None, "too few trials", S, 0, 0, median_corr, empty, empty, empty, np.nan)
    if median_corr > LOW_VARIETY_CORR:
        return PBOResult(None, "low variety", S, 0, 0, median_corr, empty, empty, empty, np.nan)
    if S % 2 or S < 2 or t < 2 * S:
        raise ValueError(f"need an even S >= 2 and at least 2*S rows (S={S}, T={t})")

    drop = t % S
    m = m[drop:]
    blocks = m.reshape(S, -1, n)  # S x rows_per_block x N
    rows = blocks.shape[1]
    b_sum = blocks.sum(axis=1)  # S x N
    b_sq = (blocks**2).sum(axis=1)

    half = S // 2
    total = comb(S, half)
    if max_splits is not None and total > max_splits:
        rng = np.random.default_rng(seed)
        picks = np.array([np.sort(rng.choice(S, half, replace=False)) for _ in range(max_splits)])
    else:
        picks = np.array(list(combinations(range(S), half)))
    mask = np.zeros((len(picks), S), dtype=bool)
    np.put_along_axis(mask, picks, True, axis=1)

    def _sr(sel: np.ndarray) -> np.ndarray:
        k = rows * half
        s = sel.astype(float) @ b_sum
        sq = sel.astype(float) @ b_sq
        var = (sq - s**2 / k) / (k - 1)
        with np.errstate(divide="ignore", invalid="ignore"):
            return np.where(var > 0, (s / k) / np.sqrt(var), 0.0)

    is_sr = _sr(mask)
    oos_sr = _sr(~mask)
    best = is_sr.argmax(axis=1)
    idx = np.arange(len(picks))
    # Rank of the IS winner among OOS Sharpes: 1 = worst, N = best.
    oos_rank = (oos_sr < oos_sr[idx, best][:, None]).sum(axis=1) + 1
    omega = oos_rank / (n + 1)
    logits = np.log(omega / (1 - omega))
    is_w, oos_w = is_sr[idx, best], oos_sr[idx, best]
    slope = float(np.polyfit(is_w, oos_w, 1)[0]) if np.ptp(is_w) > 0 else float("nan")
    return PBOResult(
        # A winner exactly at the OOS median (logit 0, possible when N is odd) counts as half:
        # the paper counts it as overfit, which biases noise PBO above 0.5 (ADR-0008 item 4).
        pbo=float((logits < 0).mean() + 0.5 * (logits == 0).mean()),
        status="assessed",
        S=S,
        n_splits=len(picks),
        dropped_rows=drop,
        median_corr=median_corr,
        logits=logits,
        is_sharpe=is_w,
        oos_sharpe=oos_w,
        degradation_slope=slope,
    )


# --- Multiple testing ------------------------------------------------------------------


def benjamini_hochberg(pvalues, q: float = 0.10) -> tuple[np.ndarray, np.ndarray]:
    """Benjamini–Hochberg FDR control. Returns (rejected mask, adjusted p-values)."""
    p = np.asarray(pvalues, dtype=float)
    if not np.isfinite(p).all() or ((p < 0) | (p > 1)).any():
        raise ValueError("p-values must be finite and in [0, 1]; an untested hypothesis is p = 1")
    m = len(p)
    order = np.argsort(p)
    ranked = p[order] * m / np.arange(1, m + 1)
    adj_sorted = np.minimum(1.0, np.minimum.accumulate(ranked[::-1])[::-1])
    adjusted = np.empty(m)
    adjusted[order] = adj_sorted
    return adjusted <= q, adjusted


# --- Binary signals --------------------------------------------------------------------


def brier(y, p) -> float:
    y, p = np.asarray(y, float), np.asarray(p, float)
    return float(np.mean((p - y) ** 2))


def brier_skill(y, p, p_ref) -> float:
    """BSS = 1 - Brier(model) / Brier(reference). > 0 means better than the reference."""
    ref = brier(y, p_ref)
    return 1 - brier(y, p) / ref if ref > 0 else float("nan")


def brier_skill_interval(
    df: pd.DataFrame,
    block: int,
    n_boot: int = 1000,
    level: float = 0.95,
    seed: int = 0,
    date_col: str = "decision_at",
) -> tuple[float, float, float]:
    """BSS with a moving-block bootstrap interval over decision dates: (point, low, high)."""
    point, draws = brier_skill_bootstrap(df, block, n_boot, seed, date_col)
    lo, hi = np.nanquantile(draws, [(1 - level) / 2, (1 + level) / 2])
    return point, float(lo), float(hi)


def _loss_difference(df: pd.DataFrame) -> np.ndarray:
    """Per row, reference squared error minus model squared error; its mean is positive exactly
    when the Brier skill against ``ref`` is positive."""
    y, s, r = (df[c].to_numpy(float) for c in ("label", "score", "ref"))
    return (r - y) ** 2 - (s - y) ** 2


def _upper_t_pvalue(mean: float, se: float, dof: int) -> float:
    # No spread (or no clusters to estimate it from) is no evidence, whatever the mean.
    if dof < 1 or not se > 0 or not math.isfinite(mean):
        return 1.0
    return float(sps.t.sf(mean / se, dof))


def _block_means(df: pd.DataFrame, block: int, date_col: str) -> np.ndarray:
    """Mean loss difference per time block. The decision dates, in order, are cut into
    consecutive blocks of ``block`` dates (the label horizon, so overlapping labels stay
    together); a shorter last block joins the one before it."""
    d = _loss_difference(df)
    dates = df[date_col].to_numpy()
    order = np.unique(dates)
    n_blocks = max(1, len(order) // max(1, block))
    block_of_date = np.minimum(np.arange(len(order)) // max(1, block), n_blocks - 1)
    return pd.Series(d).groupby(block_of_date[np.searchsorted(order, dates)]).mean().to_numpy()


# Sign assignments are enumerated up to 2^22 (4 million); beyond that, drawn at random.
SIGNFLIP_EXACT_MAX_BLOCKS = 22
SIGNFLIP_DRAWS = 200_000


def block_signflip_pvalue(
    df: pd.DataFrame, block: int, date_col: str = "decision_at", seed: int = 0
) -> tuple[float, int]:
    """One-sided p-value for "no skill" from time blocks, and the block count B (ADR-0033,
    option 2; the test p2 uses).

    If there is no skill, each block's mean loss difference is as likely to be +x as -x. The
    p-value is the share of the 2^B sign assignments whose sum is at least the observed sum,
    so it is exact under that symmetry and can never be below 1 / 2^B: with few blocks the
    test cannot pass, which is the point. Above ``SIGNFLIP_EXACT_MAX_BLOCKS`` blocks the share
    is estimated from random assignments (with the +1 correction).
    """
    means = _block_means(df, block, date_col)
    n_blocks, observed = len(means), float(means.sum())
    if not np.isfinite(observed):
        return 1.0, n_blocks
    tol = 1e-12 * float(np.abs(means).sum())  # equal sums must count as equal
    if n_blocks <= SIGNFLIP_EXACT_MAX_BLOCKS:
        sums = np.zeros(1)
        for x in means:
            sums = np.concatenate([sums + x, sums - x])
        return float((sums >= observed - tol).mean()), n_blocks
    signs = np.random.default_rng(seed).choice([-1.0, 1.0], size=(SIGNFLIP_DRAWS, n_blocks))
    hits = int(((signs @ means) >= observed - tol).sum())
    return (1 + hits) / (1 + SIGNFLIP_DRAWS), n_blocks


def block_t_pvalue(
    df: pd.DataFrame, block: int, date_col: str = "decision_at"
) -> tuple[float, int]:
    """Student's t on the B block means with B - 1 degrees of freedom (ADR-0033, option 3).

    Not used by p2: it failed stage 1 of its calibration on the development seeds (F78). Kept
    so ``scripts/flywheel_referee_null.py --time-test t`` reproduces that result. B < 2 or
    zero spread gives p = 1.
    """
    means = _block_means(df, block, date_col)
    n_blocks = len(means)
    if n_blocks < 2:
        return 1.0, n_blocks
    se = float(means.std(ddof=1) / np.sqrt(n_blocks))
    return _upper_t_pvalue(float(means.mean()), se, n_blocks - 1), n_blocks


def cluster_t_pvalue(df: pd.DataFrame, cluster_col: str = "entity_id") -> tuple[float, int]:
    """One-sided p-value for "no skill" across issuers, and the issuer count G (ADR-0033).

    The mean loss difference over rows is tested with a cluster-robust variance (rows of one
    issuer are one piece of evidence; finite-cluster factor G / (G - 1)) and Student's t on
    G - 1 degrees of freedom. G < 2 or zero variance gives p = 1.
    """
    d = _loss_difference(df)
    mean = float(d.mean())
    # dropna=False: rows without an issuer id form one cluster; dropping them would keep them
    # in the mean and leave them out of the variance.
    ids = df[cluster_col].to_numpy()
    sums = pd.Series(d - mean).groupby(ids, dropna=False).sum().to_numpy()
    g = len(sums)
    if g < 2:
        return 1.0, g
    se = float(np.sqrt(g / (g - 1) * (sums**2).sum()) / len(d))
    return _upper_t_pvalue(mean, se, g - 1), g


def brier_skill_bootstrap(
    df: pd.DataFrame,
    block: int,
    n_boot: int = 1000,
    seed: int = 0,
    date_col: str = "decision_at",
) -> tuple[float, np.ndarray]:
    """(point BSS, ``n_boot`` moving-block bootstrap draws over decision dates).

    ``df`` has columns ``date_col``, ``label``, ``score``, ``ref``. Blocks are ``block``
    consecutive decision dates (the label horizon), so overlapping labels stay together.
    """
    groups = df.reset_index(drop=True).groupby(date_col).indices  # date -> row positions
    dates = np.sort(np.array(list(groups)))
    point = brier_skill(df["label"], df["score"], df["ref"])
    rng = np.random.default_rng(seed)
    n_dates = len(dates)
    block = max(1, min(block, n_dates))
    n_blocks = int(np.ceil(n_dates / block))
    y, s, r = (df[c].to_numpy(float) for c in ("label", "score", "ref"))
    by_date = [groups[d] for d in dates]
    draws = np.empty(n_boot)
    for b in range(n_boot):
        starts = rng.integers(0, n_dates - block + 1, n_blocks)
        picked = np.concatenate([np.arange(st, st + block) for st in starts])[:n_dates]
        rows = np.concatenate([by_date[k] for k in picked])
        draws[b] = brier_skill(y[rows], s[rows], r[rows])
    return point, draws


def past_base_rate(labels: pd.DataFrame) -> pd.Series:
    """p2's own no-skill reference (ADR-0008 item 3): for each row, the event rate of all
    labels already resolved (``label_end`` strictly before its ``decision_at``). NaN until
    the first label resolves. Uses only the past, so it cannot be tuned by the caller."""
    resolved = labels.sort_values("label_end")
    ends = resolved["label_end"].to_numpy()
    cum = np.concatenate([[0.0], np.cumsum(resolved["label"].to_numpy(float))])
    k = np.searchsorted(ends, labels["decision_at"].to_numpy(), side="left")
    with np.errstate(divide="ignore", invalid="ignore"):
        rate = np.where(k > 0, cum[k] / k, np.nan)
    return pd.Series(rate, index=labels.index)


def auc(y, score) -> float:
    """Area under the ROC curve via the rank-sum statistic."""
    y = np.asarray(y, bool)
    n1, n0 = y.sum(), (~y).sum()
    if n1 == 0 or n0 == 0:
        return float("nan")
    ranks = sps.rankdata(score)
    return float((ranks[y].sum() - n1 * (n1 + 1) / 2) / (n1 * n0))


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """Wilson score interval for a binomial proportion (L09 §3); label precision in p3, p4."""
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    centre = p + z * z / (2 * n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((centre - half) / (1 + z * z / n), (centre + half) / (1 + z * z / n))
