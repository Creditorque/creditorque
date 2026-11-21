"""Models for the p3 event signal (ADR-0024): naive history reference, logit and shallow GBM.

``fit_predict`` takes one walk-forward fold's training and test rows. Inside the training rows the
last ``INNER_DECISIONS`` decisions are an inner validation block; inner training rows are those
whose label ends before it starts (an inner purge). The setting (C or the number of trees) is
chosen on the block by log loss, and a Platt sigmoid fitted on the block calibrates the test
predictions. The model is not refit on the block.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import log_loss

from p3_predictive_signals.features import FEATURES

SEED = 20261120
INNER_DECISIONS = 4
C_GRID = (0.01, 0.1, 1.0, 10.0)
MAX_TREES = 400
GBM = {"max_depth": 3, "learning_rate": 0.05, "min_samples_leaf": 100}
WINSOR = (0.01, 0.99)
MIN_CELL = 30
EPS = 1e-6
MODELS = ("logit", "gbm")


def size_decile(panel: pd.DataFrame) -> pd.Series:
    """Cross-sectional debt-size decile (0–9) per decision; -1 where debt is missing."""
    r = panel.groupby("decision_at")["log_debt"].rank(pct=True)
    return np.ceil(r * 10).clip(1, 10).sub(1).fillna(-1).astype(int)


def naive_history(train: pd.DataFrame, test: pd.DataFrame) -> np.ndarray:
    """Training event frequency per (size decile, had an event in the past 24 months); a cell
    with fewer than ``MIN_CELL`` training rows takes the overall training frequency."""

    def cell(d):
        return d["size_decile"].to_numpy() * 2 + (d["events_24m"].to_numpy() > 0)

    g = train["label"].groupby(cell(train)).agg(["mean", "size"])
    rate = g["mean"].where(g["size"] >= MIN_CELL)
    return pd.Series(cell(test)).map(rate).fillna(train["label"].mean()).to_numpy(float)


def inner_split(train: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """Positions (into ``train``) of the inner training rows and the inner validation block."""
    dates = train["decision_at"].drop_duplicates().sort_values()
    first_val = dates.iloc[-INNER_DECISIONS]
    val = np.flatnonzero(train["decision_at"] >= first_val)
    fit = np.flatnonzero(train["label_end"] < first_val)
    return fit, val


class Prep:
    """Logit inputs: winsorize at the fit rows' 1st/99th percentiles, impute the median, add a
    missing flag per feature that has any missing value, standardize."""

    def fit(self, x: pd.DataFrame) -> Prep:
        self.lo, self.hi = x.quantile(WINSOR[0]), x.quantile(WINSOR[1])
        self.med = x.clip(self.lo, self.hi, axis=1).median()
        self.flags = [c for c in x.columns if x[c].isna().any()]
        z = self._raw(x)
        self.mu, self.sd = z.mean(), z.std().replace(0, 1.0)
        return self

    def _raw(self, x: pd.DataFrame) -> pd.DataFrame:
        z = x.clip(self.lo, self.hi, axis=1).fillna(self.med)
        miss = x[self.flags].isna().astype(float).add_suffix("_missing")
        return pd.concat([z, miss], axis=1)

    def transform(self, x: pd.DataFrame) -> np.ndarray:
        return ((self._raw(x) - self.mu) / self.sd).fillna(0.0).to_numpy()


def _logit(p: np.ndarray) -> np.ndarray:
    p = np.clip(p, EPS, 1 - EPS)
    return np.log(p / (1 - p)).reshape(-1, 1)


def platt(raw_val: np.ndarray, y_val: np.ndarray) -> LogisticRegression:
    """Sigmoid on the logit of the raw probability (C large: essentially unpenalized)."""
    return LogisticRegression(C=1e6).fit(_logit(raw_val), y_val)


def _fit_logit(xf, yf, xv, yv) -> tuple[object, dict]:
    best = None
    for c in C_GRID:
        m = LogisticRegression(C=c, max_iter=2000).fit(xf, yf)
        loss = log_loss(yv, m.predict_proba(xv)[:, 1], labels=[0, 1])
        if best is None or loss < best[0]:
            best = (loss, c, m)
    return best[2], {"C": best[1], "inner_log_loss": round(best[0], 5)}


def _fit_gbm(xf, yf, xv, yv) -> tuple[object, dict]:
    m = HistGradientBoostingClassifier(max_iter=MAX_TREES, early_stopping=False,
                                       random_state=SEED, **GBM).fit(xf, yf)  # fmt: skip
    losses = [log_loss(yv, p[:, 1], labels=[0, 1]) for p in m.staged_predict_proba(xv)]
    n = int(np.argmin(losses)) + 1
    m = HistGradientBoostingClassifier(max_iter=n, early_stopping=False, random_state=SEED,
                                       **GBM).fit(xf, yf)  # fmt: skip
    return m, {"trees": n, "inner_log_loss": round(float(losses[n - 1]), 5)}


def fit_predict(kind: str, train: pd.DataFrame, test: pd.DataFrame) -> tuple[np.ndarray, dict]:
    """Calibrated test probabilities and what was chosen, for ``kind`` in ``MODELS``."""
    fit, val = inner_split(train)
    f, v = train.iloc[fit], train.iloc[val]
    yf, yv = f["label"].to_numpy(), v["label"].to_numpy()
    if kind == "logit":
        prep = Prep().fit(f[FEATURES])
        xf, xv, xt = (prep.transform(d[FEATURES]) for d in (f, v, test))
        model, info = _fit_logit(xf, yf, xv, yv)
    elif kind == "gbm":
        xf, xv, xt = (d[FEATURES].to_numpy(float) for d in (f, v, test))
        model, info = _fit_gbm(xf, yf, xv, yv)
    else:
        raise ValueError(f"unknown model {kind!r}")
    cal = platt(model.predict_proba(xv)[:, 1], yv)
    p = cal.predict_proba(_logit(model.predict_proba(xt)[:, 1]))[:, 1]
    info |= {"inner_fit_rows": len(f), "inner_val_rows": len(v)}
    if kind == "logit":
        names = [*FEATURES, *(f"{c}_missing" for c in prep.flags)]
        info["coef"] = dict(zip(names, np.round(model.coef_[0], 4).tolist(), strict=True))
    return p, info
