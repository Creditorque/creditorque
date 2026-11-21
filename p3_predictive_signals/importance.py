"""Out-of-fold permutation importance for the p3 models (descriptive; not a trial).

Each walk-forward fold's model is refit exactly as in the registered run (checked against the
stored predictions). On that fold's test block, one feature, or a group of related features
permuted jointly, is shuffled across the block's rows and the rise in Brier score is recorded,
``REPEATS`` times per fold. Correlated features share information, so permuting one alone
understates what the group carries; the groups are the design 04 §4 feature groups.

Importance is measured on test rows only, with the model as fitted, so it says what the model
relies on out of sample, not what would happen if it were retrained without a feature.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from p2_research_validation import stats as st
from p3_predictive_signals import evaluate as E
from p3_predictive_signals import models as M
from p3_predictive_signals.features import FEATURES

REPEATS = 20
SEED = 20261121
GROUPS = {
    "size": ["log_debt"],
    "refinancing": ["implied_cost", "coupon_gap"],
    "maturity": ["mat_12m", "mat_24m"],
    "balance_sheet": ["leverage", "coverage", "cash_debt"],
    "rates": ["ust10", "ust10_chg3m", "baa_spread", "baa_spread_chg3m"],
    "market_access": ["issued_12m"],
    "history": ["events_24m"],
    "sector": ["financial"],
}
TOL = 1e-9


def _brier(y: np.ndarray, p: np.ndarray) -> float:
    return float(np.mean((p - y) ** 2))


def fold_models(d: pd.DataFrame):
    """(fold, fitted model per kind, test frame) for each walk-forward fold."""
    for k, (tr, te) in enumerate(E.splitter().split(d)):
        train, test = d.iloc[tr], d.iloc[te]
        yield k, {kind: M.fit(kind, train)[0] for kind in M.MODELS}, test


def permutation(d: pd.DataFrame, stored: pd.DataFrame) -> tuple[pd.DataFrame, float]:
    """Long table fold, model, unit (feature or group), kind (feature/group), repeat, rows,
    d_brier, d_auc; and the largest gap between refit and stored predictions."""
    rng = np.random.default_rng(SEED)
    units = [(f, "feature", [f]) for f in FEATURES] + [(g, "group", c) for g, c in GROUPS.items()]
    rows, gap = [], 0.0
    keys = ["decision_at", "cik"]
    for k, fitted, test in fold_models(d):
        y = test["label"].to_numpy(float)
        ref = stored[stored["fold"] == k].set_index(keys).loc[pd.MultiIndex.from_frame(test[keys])]
        for kind, m in fitted.items():
            base = m.predict(test)
            gap = max(gap, float(np.max(np.abs(base - ref[kind].to_numpy()))))
            b0, a0 = _brier(y, base), st.auc(y, base)
            for name, unit_kind, cols in units:
                for r in range(REPEATS):
                    x = test.copy()
                    x[cols] = test[cols].to_numpy()[rng.permutation(len(test))]
                    p = m.predict(x)
                    rows.append((k, kind, name, unit_kind, r, len(test), _brier(y, p) - b0,
                                 st.auc(y, p) - a0))  # fmt: skip
    cols = ["fold", "model", "unit", "kind", "repeat", "rows", "d_brier", "d_auc"]
    return pd.DataFrame(rows, columns=cols), gap


def summarize(perm: pd.DataFrame, pred: pd.DataFrame) -> dict:
    """Per model and unit: pooled rise in Brier (test-row weighted over folds, mean of repeats)
    with the 2.5–97.5 % range over repeats, the share of the model's Brier gain over the naive
    history it erases, the AUC drop, and in how many folds the rise is positive."""
    out = {}
    for kind, g in perm.groupby("model"):
        gain = E.mean_brier(pred, "ref") - E.mean_brier(pred, kind)
        res = []
        for (unit, unit_kind), u in g.groupby(["unit", "kind"]):
            w = u["rows"] / u.groupby("repeat")["rows"].transform("sum")
            by_rep = (u["d_brier"] * w).groupby(u["repeat"]).sum()
            auc_rep = (u["d_auc"] * w).groupby(u["repeat"]).sum()
            per_fold = u.groupby("fold")["d_brier"].mean()
            res.append({
                "unit": unit, "kind": unit_kind,
                "d_brier": round(float(by_rep.mean()), 6),
                "d_brier_range": [round(float(x), 6) for x in by_rep.quantile([0.025, 0.975])],
                "share_of_gain": round(float(by_rep.mean()) / gain, 3) if gain > 0 else None,
                "d_auc": round(float(auc_rep.mean()), 4),
                "folds_positive": int((per_fold > 0).sum()), "folds": int(per_fold.size),
            })  # fmt: skip
        res.sort(key=lambda r: -r["d_brier"])
        out[kind] = {"brier_gain_over_reference": round(gain, 6), "units": res}
    return out


def coefficient_stability(info: list[dict]) -> list[dict]:
    """Logit coefficients (standardized inputs) across folds: mean, standard deviation and the
    number of folds whose sign matches the mean's."""
    c = pd.DataFrame([f["logit"]["coef"] for f in info])
    out = [{"term": t, "mean": round(float(v.mean()), 4), "sd": round(float(v.std()), 4),
            "same_sign_folds": int((np.sign(v) == np.sign(v.mean())).sum()),
            "folds": int(v.notna().sum())} for t, v in c.items()]  # fmt: skip
    return sorted(out, key=lambda r: -abs(r["mean"]))
