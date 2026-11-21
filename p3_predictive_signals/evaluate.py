"""Walk-forward loop for the p3 event signal -> one p2 ``SignalResult`` per model (ADR-0024).

Splits are p2's ``WalkForward``: expanding window, the first ``MIN_TRAIN`` decisions train only,
``TEST_BLOCK``-decision test blocks, training rows purged by each row's label interval
(``HORIZON``). Every model and the naive history reference are fit on the same training rows.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from p2_research_validation import stats as st
from p2_research_validation.contracts import SignalResult
from p2_research_validation.splits import WalkForward
from p3_predictive_signals import models as M
from p3_predictive_signals.features import FEATURES

HORIZON = pd.DateOffset(days=182)  # label window; the purge length
MIN_TRAIN, TEST_BLOCK = 20, 4
REFERENCE = ("naive history: training-fold event rate by debt-size decile x event in the past "
             "24 months")  # fmt: skip
# A test block belongs to the regime of its first decision (ADR-0025), so no block is split.
REGIMES = {"2016-2021": ("2016-01-01", "2021-12-31"), "2022-2026": ("2022-01-01", "2026-12-31")}


def frame(labels: pd.DataFrame, panel: pd.DataFrame) -> pd.DataFrame:
    """Labels joined with features, one row per (decision_at, cik), sorted; positional splits
    index this frame."""
    keys = ["decision_at", "cik"]
    d = labels[[*keys, "label", "label_start", "label_end"]].merge(panel, on=keys, how="left")
    d = d.sort_values(keys).reset_index(drop=True)
    d["size_decile"] = M.size_decile(d)
    return d


def splitter() -> WalkForward:
    return WalkForward(label_horizon=HORIZON, test_periods=TEST_BLOCK, min_train_periods=MIN_TRAIN)


def walk_forward(d: pd.DataFrame, kinds=M.MODELS) -> tuple[pd.DataFrame, list, list[dict]]:
    """Out-of-fold predictions (decision_at, cik, fold, label, ref, overall, <kind>...), the
    splits and per-fold info."""
    splits = list(splitter().split(d))
    out, info = [], []
    for k, (tr, te) in enumerate(splits):
        train, test = d.iloc[tr], d.iloc[te]
        p = test[["decision_at", "cik", "label"]].assign(
            fold=k, ref=M.naive_history(train, test), overall=train["label"].mean()
        )
        row = {"fold": k, "train_rows": len(tr), "test_rows": len(te),
               "test_start": str(test["decision_at"].min().date())}  # fmt: skip
        for kind in kinds:
            p[kind], row[kind] = M.fit_predict(kind, train, test)
        out.append(p)
        info.append(row)
    return pd.concat(out, ignore_index=True), splits, info


def signal_result(d: pd.DataFrame, pred: pd.DataFrame, splits: list, kind: str) -> SignalResult:
    ren = {"cik": "entity_id"}
    return SignalResult(
        predictions=pred[["decision_at", "cik", kind, "ref", "fold"]]
        .rename(columns={kind: "score", **ren}),
        labels=d[["decision_at", "cik", "label", "label_start", "label_end"]].rename(columns=ren),
        features=d[["decision_at", "cik", "feature_available_at", *FEATURES]].rename(columns=ren),
        task="binary",
        reference_model=REFERENCE,
        splits=splits,
        label_horizon=HORIZON,
    )  # fmt: skip


def skill(pred: pd.DataFrame, score: str, ref: str = "ref") -> dict:
    """Brier skill of ``score`` against ``ref``, overall and per regime, with AUC."""
    out = {
        "bss": round(st.brier_skill(pred["label"], pred[score], pred[ref]), 4),
        "auc": round(st.auc(pred["label"].to_numpy(float), pred[score].to_numpy(float)), 4),
    }
    start = pred.groupby("fold")["decision_at"].transform("min")
    for name, (a, b) in REGIMES.items():
        r = pred[start.between(pd.Timestamp(a, tz="UTC"), pd.Timestamp(b, tz="UTC"))]
        out[f"bss_{name}"] = round(st.brier_skill(r["label"], r[score], r[ref]), 4)
    return out  # fmt: skip


def decile_rates(pred: pd.DataFrame, score: str) -> list[float]:
    dec = pd.qcut(pred[score].rank(method="first"), 10, labels=False)
    return pred["label"].groupby(dec).mean().round(4).tolist()


def mean_brier(pred: pd.DataFrame, col: str) -> float:
    return round(float(np.mean((pred[col] - pred["label"]) ** 2)), 5)
