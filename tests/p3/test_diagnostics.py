"""p3 diagnostics: mean matching, level vs ranking, bootstrap calibration, precision at recall."""

import numpy as np
import pandas as pd
import pytest

from p3_predictive_signals import diagnostics as D


def _pred(n_dates=8, per=300, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for k in range(n_dates):
        rate = 0.05 + 0.03 * k  # the event rate drifts across decisions
        x = rng.normal(size=per)
        p = 1 / (1 + np.exp(-(np.log(rate / (1 - rate)) + x)))
        y = (rng.random(per) < p).astype(int)
        rows.append(pd.DataFrame({
            "decision_at": pd.Timestamp("2016-05-15", tz="UTC") + pd.DateOffset(months=3 * k),
            "fold": k // 4, "label": y, "ref": np.full(per, 0.1), "logit": p, "gbm": p,
        }))  # fmt: skip
    return pd.concat(rows, ignore_index=True)


def test_mean_matched_hits_the_target_and_keeps_the_order():
    ref = np.array([0.05, 0.1, 0.3, 0.6])
    out = D.mean_matched(ref, 0.4)
    assert out.mean() == pytest.approx(0.4)
    assert np.all(np.diff(out) > 0)


def test_level_only_skill_vanishes_against_the_mean_matched_reference():
    pred = _pred()
    # A score that knows each decision's event rate but ranks no issuer: pure level.
    pred["logit"] = pred.groupby("decision_at")["label"].transform("mean")
    t = D.level_vs_ranking(pred)
    assert (t["bss_logit"] > 0).all()
    assert (t["bss_logit"] - t["bss_logit_matched"] > 0).all()
    assert (t["auc_gbm"] > t["auc_ref"]).all()  # the true probability ranks; a constant cannot


def test_reliability_bootstrap_brackets_the_rate():
    r = D.reliability_bootstrap(_pred(), "gbm")
    assert len(r) == 10 and r["n"].sum() == 2400
    assert ((r["lo"] <= r["rate"]) & (r["rate"] <= r["hi"])).all()
    assert r["pred_mean"].is_monotonic_increasing


def test_precision_at_recall_by_hand():
    pred = pd.DataFrame({"s": [0.9, 0.8, 0.7, 0.6, 0.5, 0.4], "label": [1, 0, 1, 0, 1, 1]})
    # 4 events: half of them (2) are caught after the top 3 rows, of which 2 are events.
    assert D.precision_at_recall(pred, "s", 0.5) == pytest.approx(2 / 3)
