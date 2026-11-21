"""p3 features and models (ADR-0024): ratios, windows, reference, inner split, walk-forward."""

import numpy as np
import pandas as pd
import pytest

from p2_research_validation import bias
from p3_predictive_signals import evaluate as E
from p3_predictive_signals import features as F
from p3_predictive_signals import models as M

UTC = "UTC"


def test_ratios_coupon_gap_and_maturity_wall_by_hand():
    p = pd.DataFrame({
        "total_debt": [1000.0, 1000.0, 0.0], "interest": [60.0, 60.0, 5.0],
        "ebit": [200.0, 200.0, 1.0], "da": [50.0, 50.0, 0.0], "ocf": [1.0] * 3,
        "capex": [0.0] * 3, "baa": [5.0, 5.0, 5.0], "cash": [100.0, np.nan, 1.0],
        "due_1y": [100.0, np.nan, 1.0], "due_2y": [150.0, np.nan, 1.0],
    })  # fmt: skip
    r = F.ratios(p)
    assert r.loc[0, "implied_cost"] == pytest.approx(0.06)
    assert r.loc[0, "coupon_gap"] == pytest.approx(0.01)  # 6 % cost vs 5 % Baa yield
    assert r.loc[0, "mat_12m"] == pytest.approx(0.10)
    assert r.loc[0, "mat_24m"] == pytest.approx(0.25)
    assert r.loc[0, "leverage"] == pytest.approx(4.0)
    assert r.loc[0, "cash_debt"] == pytest.approx(0.10)
    # Missing schedule tags stay missing; zero debt gives no ratio at all.
    assert r.loc[1, ["mat_12m", "mat_24m", "cash_debt"]].isna().all()
    assert r.loc[2, ["log_debt", "implied_cost", "mat_12m", "cash_debt"]].isna().all()


def test_counts_before_window_is_past_only():
    t = pd.Timestamp("2020-05-15 21:00", tz=UTC)
    keys = pd.DataFrame({"decision_at": [t], "cik": [1]})
    at = [t - pd.Timedelta(days=730), t - pd.Timedelta(days=729), t, t + pd.Timedelta(seconds=1)]
    rows = pd.DataFrame({"cik": [1] * 4, "available_at": at})
    n = F.counts_before(rows, keys, 730, "n")
    assert n["n"].tolist() == [2]  # the boundary at -730 days and the future row are excluded


def test_instants_take_latest_period_and_preferred_tag():
    t = pd.Timestamp("2020-05-15 21:00", tz=UTC)

    def row(concept, end, value, at):
        return {"cik": 1, "concept": concept, "unit": "USD", "period_start": pd.NaT,
                "period_end": pd.Timestamp(end), "value": value,
                "available_at": pd.Timestamp(at, tz=UTC)}  # fmt: skip

    cash, alt = F.INSTANTS["cash"]
    facts = pd.DataFrame([
        row(cash, "2019-12-31", 10.0, "2020-02-20"),
        row(alt, "2020-03-31", 12.0, "2020-05-01"),
        row(cash, "2020-03-31", 11.0, "2020-05-01"),
        row(cash, "2020-06-30", 99.0, "2020-08-01"),  # not yet known
    ])  # fmt: skip
    w = F.instants(facts, pd.DatetimeIndex([t]))
    assert w.loc[0, "cash"] == 11.0
    assert np.isnan(w.loc[0, "due_1y"])


def test_naive_history_falls_back_for_small_cells():
    train = pd.DataFrame({"size_decile": [0] * 40 + [1] * 5, "events_24m": [0] * 45,
                          "label": [1] * 10 + [0] * 30 + [1] * 5})  # fmt: skip
    test = pd.DataFrame({"size_decile": [0, 1, 7], "events_24m": [0, 0, 3]})
    p = M.naive_history(train, test)
    overall = 15 / 45
    assert p.tolist() == pytest.approx([0.25, overall, overall])


def _synthetic(n_dates=30, n_issuers=200, seed=0):
    rng = np.random.default_rng(seed)
    dates = pd.date_range("2011-05-15 21:00", periods=n_dates, freq="3MS", tz=UTC)
    d = pd.DataFrame([(t, c) for t in dates for c in range(n_issuers)],
                     columns=["decision_at", "cik"])  # fmt: skip
    for f in F.FEATURES:
        d[f] = rng.normal(size=len(d))
    d.loc[rng.random(len(d)) < 0.2, "mat_12m"] = np.nan
    d["events_24m"] = rng.poisson(1.0, len(d))
    z = -2.0 + 1.5 * d["coupon_gap"]
    d["label"] = (rng.random(len(d)) < 1 / (1 + np.exp(-z))).astype(int)
    d["label_start"] = d["decision_at"]
    d["label_end"] = d["decision_at"] + pd.Timedelta(days=182)
    d["feature_available_at"] = d["decision_at"] - pd.Timedelta(days=1)
    d["size_decile"] = M.size_decile(d)
    return d


def test_inner_split_purges_the_validation_block():
    d = _synthetic(n_dates=12, n_issuers=5)
    fit, val = M.inner_split(d)
    first_val = d["decision_at"].drop_duplicates().sort_values().iloc[-M.INNER_DECISIONS]
    assert (d.iloc[val]["decision_at"] >= first_val).all()
    assert d.iloc[val]["decision_at"].nunique() == M.INNER_DECISIONS
    assert (d.iloc[fit]["label_end"] < first_val).all()


def test_platt_is_monotone_in_the_raw_score():
    rng = np.random.default_rng(1)
    raw = rng.random(500)
    y = (rng.random(500) < raw).astype(int)
    cal = M.platt(raw, y)
    grid = np.linspace(0.01, 0.99, 50)
    out = cal.predict_proba(M._logit(grid))[:, 1]
    assert np.all(np.diff(out) > 0)


def test_walk_forward_out_of_fold_purged_and_finds_planted_signal():
    d = _synthetic()
    pred, splits, info = E.walk_forward(d)
    tested = d["decision_at"].drop_duplicates().sort_values().iloc[E.MIN_TRAIN :]
    assert set(pred["decision_at"]) == set(tested)
    assert len(info) == len(splits) == int(np.ceil(len(tested) / E.TEST_BLOCK))
    for kind in M.MODELS:
        res = E.signal_result(d, pred, splits, kind)
        assert bias.check_out_of_fold(res).status == bias.PASS
        assert all(c.status == bias.PASS for c in bias.check_label_leakage(res))
        assert pred[kind].between(0, 1).all()
        assert E.skill(pred, kind)["bss"] > 0  # coupon_gap carries the planted signal


def test_permutation_importance_finds_planted_feature_and_reproduces_predictions(monkeypatch):
    from p3_predictive_signals import importance as I

    monkeypatch.setattr(I, "REPEATS", 3)
    d = _synthetic()
    pred, _, _ = E.walk_forward(d)
    perm, gap = I.permutation(d, pred)
    assert gap <= I.TOL  # refit models are the registered ones
    s = {r["unit"]: r for r in I.summarize(perm, pred)["gbm"]["units"]}
    assert s["coupon_gap"]["d_brier"] > 0.005
    assert s["coupon_gap"]["folds_positive"] == s["coupon_gap"]["folds"]
    assert abs(s["financial"]["d_brier"]) < 0.002  # noise feature


def test_naive_history_reads_no_test_labels():
    train = pd.DataFrame({"size_decile": [0] * 40, "events_24m": [0] * 40,
                          "label": [1] * 10 + [0] * 30})  # fmt: skip
    test = pd.DataFrame({"size_decile": [0, 0], "events_24m": [0, 0], "label": [0, 0]})
    a = M.naive_history(train, test)
    b = M.naive_history(train, test.assign(label=[1, 1]))
    assert a.tolist() == b.tolist() == pytest.approx([0.25, 0.25])


def test_rates_use_only_values_known_at_the_decision():
    t = pd.Timestamp("2020-05-15 21:00", tz=UTC)

    def obs(sid, value, at):
        return {"series_id": sid, "value": value, "available_at": pd.Timestamp(at, tz=UTC)}

    macro = pd.DataFrame([
        obs("DGS10", 1.0, "2020-02-10"), obs("DBAA", 4.0, "2020-02-10"),
        obs("DGS10", 0.7, "2020-05-14"), obs("DBAA", 3.5, "2020-05-14"),
        obs("DGS10", 9.9, "2020-05-15 21:00:01"), obs("DBAA", 9.9, "2020-05-16"),  # after t
    ])  # fmt: skip
    r = F.rates(macro, pd.DatetimeIndex([t])).iloc[0]
    assert r["ust10"] == 0.7 and r["baa_spread"] == pytest.approx(2.8)
    assert r["ust10_chg3m"] == pytest.approx(-0.3)
    assert r["rates_at"] <= t


@pytest.mark.parametrize("seed", [1, 2])
def test_walk_forward_finds_no_skill_in_noise(seed):
    """Defining property: labels independent of every feature give no skill over the training
    event rate. (Against the naive history they gain a little, about 0.005 here: its 20 cell
    rates carry estimation noise. On the real panel's larger cells that is about 0.0014.)"""
    d = _synthetic(seed=seed)
    d["label"] = (np.random.default_rng(100 + seed).random(len(d)) < 0.13).astype(int)
    pred, _, _ = E.walk_forward(d)
    for kind in M.MODELS:
        assert E.skill(pred, kind, ref="overall")["bss"] < 0.002
        assert E.skill(pred, kind)["bss"] < 0.015
