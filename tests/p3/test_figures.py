"""p3 charts: per-block skill by hand, reliability bins, and byte-identical SVGs on a rerun."""

import numpy as np
import pandas as pd

from p3_predictive_signals import figures as G


def _pred(n_fold=3, per=200, seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for k in range(n_fold):
        p = rng.uniform(0.02, 0.5, per)
        y = (rng.uniform(size=per) < p).astype(int)
        rows.append(pd.DataFrame({
            "decision_at": pd.Timestamp(f"{2016 + k}-05-15", tz="UTC"), "fold": k, "label": y,
            "ref": np.full(per, y.mean()), "logit": p, "gbm": np.clip(p * 1.1, 0, 1),
        }))  # fmt: skip
    return pd.concat(rows, ignore_index=True)


def test_fold_skill_matches_definition():
    pred = _pred()
    f = G.fold_skill(pred)
    g = pred[pred["fold"] == 1]
    want = 1 - np.mean((g["gbm"] - g["label"]) ** 2) / np.mean((g["ref"] - g["label"]) ** 2)
    assert np.isclose(f.loc[f["fold"] == 1, "gbm"].item(), want)
    assert (f["logit"] > 0).all()  # the true probability beats a constant


def test_reliability_bins_cover_every_row():
    r = G.reliability(_pred(), "logit")
    assert len(r) == 10 and r["n"].sum() == 600
    assert r["pred_mean"].is_monotonic_increasing


def test_render_is_reproducible(tmp_path):
    pred = _pred()
    model = {
        "p2": {m: {"bss": 0.02, "bss_ci": [0.01, 0.03], "bss_vs_past_base_rate": 0.09,
                   "bss_vs_past_base_rate_ci": [0.08, 0.1]} for m in G.MODELS},
        "decile_event_rate": {m: list(np.linspace(0.03, 0.37, 10)) for m in ("ref", *G.MODELS)},
        "event_rate_test": 0.13,
    }  # fmt: skip
    units = [{"unit": g, "kind": "group", "d_brier": 0.001, "d_brier_range": [0.0005, 0.0015],
              "folds_positive": 3, "folds": 3} for g in G.GROUP_NAME]  # fmt: skip
    imp = {"models": {m: {"units": units} for m in G.MODELS}}
    a = G.render(pred, model, imp, tmp_path / "a")
    G.render(pred, model, imp, tmp_path / "b")
    assert len(a) == 6
    for name in a:
        assert (tmp_path / "a" / name).read_bytes() == (tmp_path / "b" / name).read_bytes()


def test_precision_at_top_share():
    pred = pd.DataFrame({"label": [1, 1, 0, 0, 1, 0, 0, 0, 0, 0],
                         "logit": np.arange(10, 0, -1) / 10})  # fmt: skip
    assert G.precision_at(pred, "logit", 0.2) == 1.0
    assert G.precision_at(pred, "logit", 0.5) == 0.6
