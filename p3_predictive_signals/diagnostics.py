"""Diagnostics of the registered p3 results (descriptive; no fitting, no new trial).

Reads the stored out-of-fold predictions only. Four questions a reader of the headline skill asks:

1. **Level or ranking?** Per test block, how much of the skill survives when the reference is
   shifted (in log-odds) so its mean equals the model's? The shift uses no labels, so what is left
   is skill from ranking issuers, not from getting the block's overall event rate right.
2. **Calibration uncertainty.** Decile intervals from a moving-block bootstrap over decision
   dates, since rows at one decision share a rate environment and are not independent draws.
3. **Bootstrap block length.** The p2 Brier-skill interval for 1, 2, 4 and 8-decision blocks.
4. **Per-regime intervals** for the two regimes of ADR-0025.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.optimize import brentq

from p2_research_validation import stats as st
from p3_predictive_signals import evaluate as E

MODELS = ("logit", "gbm")
N_BOOT, SEED = 1000, 20261121
CAL_BLOCK = 2  # decisions per bootstrap block: the label horizon (182 days) over the 91-day step
BLOCKS = (1, 2, 4, 8)
EPS = 1e-6


def _brier(y, p) -> float:
    return float(np.mean((np.asarray(p, float) - np.asarray(y, float)) ** 2))


def _lo(p):
    p = np.clip(np.asarray(p, float), EPS, 1 - EPS)
    return np.log(p / (1 - p))


def mean_matched(ref: np.ndarray, target_mean: float) -> np.ndarray:
    """``ref`` shifted by one constant in log-odds so its mean equals ``target_mean``."""
    z = _lo(ref)

    def gap(c):
        return float(np.mean(1 / (1 + np.exp(-(z + c))))) - target_mean

    return 1 / (1 + np.exp(-(z + brentq(gap, -10, 10))))


def level_vs_ranking(pred: pd.DataFrame) -> pd.DataFrame:
    """Per test block: event rate, mean prediction per score, AUC per score, Brier skill against
    the reference and against the mean-matched reference, per model."""
    rows = []
    for k, g in pred.groupby("fold"):
        y = g["label"].to_numpy(float)
        r = {"fold": int(k), "start": str(g["decision_at"].min().date()), "rows": len(g),
             "rate": y.mean(), "mean_ref": g["ref"].mean(),
             "auc_ref": st.auc(y, g["ref"])}  # fmt: skip
        for m in MODELS:
            p = g[m].to_numpy(float)
            r[f"mean_{m}"], r[f"auc_{m}"] = p.mean(), st.auc(y, p)
            r[f"bss_{m}"] = 1 - _brier(y, p) / _brier(y, g["ref"])
            r[f"bss_{m}_matched"] = 1 - _brier(y, p) / _brier(y, mean_matched(g["ref"], p.mean()))
        rows.append(r)
    return pd.DataFrame(rows)


def pooled_matched(pred: pd.DataFrame) -> dict:
    """Pooled skill against the per-block mean-matched reference, per model."""
    out = {}
    for m in MODELS:
        ref = pred.groupby("fold", group_keys=False).apply(
            lambda g, m=m: pd.Series(mean_matched(g["ref"], g[m].mean()), index=g.index)
        )
        out[m] = 1 - _brier(pred["label"], pred[m]) / _brier(pred["label"], ref.loc[pred.index])
    return out


def _date_blocks(pred: pd.DataFrame, block: int, rng) -> np.ndarray:
    """Row positions of one moving-block bootstrap resample over decision dates."""
    groups = pred.reset_index(drop=True).groupby("decision_at").indices
    dates = sorted(groups)
    n = len(dates)
    starts = rng.integers(0, n - block + 1, int(np.ceil(n / block)))
    picked = np.concatenate([np.arange(s, s + block) for s in starts])[:n]
    return np.concatenate([groups[dates[i]] for i in picked])


def reliability_bootstrap(pred: pd.DataFrame, score: str, bins: int = 10) -> pd.DataFrame:
    """Per decile of ``score`` (fixed on the full sample): mean prediction, observed rate and a
    95 % interval for the rate from resampling decision dates in ``CAL_BLOCK`` blocks."""
    d = pred.reset_index(drop=True)
    dec = pd.qcut(d[score].rank(method="first"), bins, labels=False).to_numpy()
    y = d["label"].to_numpy(float)
    rng = np.random.default_rng(SEED)
    draws = np.full((N_BOOT, bins), np.nan)
    for b in range(N_BOOT):
        rows = _date_blocks(d, CAL_BLOCK, rng)
        s = pd.Series(y[rows]).groupby(dec[rows]).mean()
        draws[b, s.index] = s.to_numpy()
    out = d.groupby(dec).agg(pred_mean=(score, "mean"), rate=("label", "mean"), n=("label", "size"))
    out["lo"], out["hi"] = (
        np.nanquantile(draws, 0.025, axis=0),
        np.nanquantile(draws, 0.975, axis=0),
    )
    out["outside"] = (out["pred_mean"] < out["lo"]) | (out["pred_mean"] > out["hi"])
    return out


def block_sensitivity(pred: pd.DataFrame) -> dict:
    """Brier skill against the reference with its interval for each bootstrap block length."""
    return {m: {b: st.brier_skill_interval(pred.rename(columns={m: "score"}), b, N_BOOT, seed=SEED)
                for b in BLOCKS} for m in MODELS}  # fmt: skip


def regime_intervals(pred: pd.DataFrame) -> dict:
    """Per regime (a block belongs to the regime of its first decision): skill and interval."""
    start = pred.groupby("fold")["decision_at"].transform("min")
    out = {}
    for name, (a, b) in E.REGIMES.items():
        r = pred[start.between(pd.Timestamp(a, tz="UTC"), pd.Timestamp(b, tz="UTC"))]
        out[name] = {"rows": len(r), "decisions": int(r["decision_at"].nunique()),
                     **{m: st.brier_skill_interval(r.rename(columns={m: "score"}), CAL_BLOCK,
                                                   N_BOOT, seed=SEED) for m in MODELS}}  # fmt: skip
    return out


def precision_at_recall(pred: pd.DataFrame, score: str, recall: float = 0.5) -> float:
    """Precision among the highest scores just large enough to catch ``recall`` of the events."""
    s = pred.sort_values(score, ascending=False, kind="stable")["label"].to_numpy()
    k = int(np.searchsorted(np.cumsum(s), recall * s.sum())) + 1
    return float(s[:k].mean())


def seed_sensitivity(pred: pd.DataFrame, block: int = CAL_BLOCK, seeds=range(5)) -> dict:
    """Lower end of the skill interval for several bootstrap seeds (seed 0 is p2's)."""
    return {m: [st.brier_skill_interval(pred.rename(columns={m: "score"}), block, N_BOOT,
                                        seed=s)[1] for s in seeds] for m in MODELS}  # fmt: skip


def reference_noise(d: pd.DataFrame) -> float:
    """Expected Brier skill a model gains over the naive history from the reference's estimation
    noise alone: per test row, the binomial variance p(1-p)/n of its training cell rate, summed
    and divided by the reference's test Brier sum. Uses the walk-forward splits; fits nothing."""
    from p3_predictive_signals import models as M

    def cell(x):
        return x["size_decile"].to_numpy() * 2 + (x["events_24m"].to_numpy() > 0)

    noise = brier_sum = 0.0
    for tr, te in E.splitter().split(d):
        train, test = d.iloc[tr], d.iloc[te]
        g = train["label"].groupby(cell(train)).agg(["mean", "size"])
        var = (g["mean"] * (1 - g["mean"]) / g["size"]).where(g["size"] >= M.MIN_CELL)
        rate = train["label"].mean()
        v = pd.Series(cell(test)).map(var).fillna(rate * (1 - rate) / len(train))
        noise += float(v.sum())
        brier_sum += float(((M.naive_history(train, test) - test["label"]) ** 2).sum())
    return noise / brier_sum
