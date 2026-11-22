import numpy as np
import pandas as pd

from p2_research_validation import synthetic as sy
from p2_research_validation.bias import (
    FAIL,
    PASS,
    check_execution,
    check_look_ahead,
    check_survivorship,
)
from p2_research_validation.contracts import StrategyResult
from p2_research_validation.verdict import decide


def _strategy(lag_ok: bool) -> StrategyResult:
    panel = sy.make_panel(n_issuers=50, n_months=36, seed=1)
    s = panel.quality.rename(columns={"period_end": "decision_at", "x": "score"})
    s = s.merge(panel.universe[["decision_at", "entity_id"]])
    w = sy.quintile_weights(s)
    net, gross, to = sy.backtest(w, panel.returns, 0.0)
    if not lag_ok:  # weights earn the period ending at their own decision date
        m = w.rename(columns={"decision_at": "period_end"}).merge(panel.returns, how="left")
        gross = (m["weight"] * m["ret"].fillna(0)).groupby(m["period_end"]).sum()
    feats = s.assign(feature_available_at=s["decision_at"])
    return StrategyResult(gross, gross, to, w, panel.universe, feats, asset_returns=panel.returns)


def test_execution_check_passes_honest_lag_and_fails_same_period():
    assert check_execution(_strategy(True)).status == PASS
    assert check_execution(_strategy(False)).status == FAIL


def test_look_ahead_fails_when_feature_arrives_after_decision():
    d = pd.to_datetime(["2020-01-31", "2020-02-29"])
    f = pd.DataFrame({"decision_at": d, "entity_id": [1, 1], "feature_available_at": d})
    assert check_look_ahead(f).status == PASS
    late = f.assign(feature_available_at=d + pd.Timedelta(days=1))
    assert check_look_ahead(late).status == FAIL


def test_survivorship_fails_when_exited_entities_are_missing():
    ref = pd.DataFrame(
        {
            "decision_at": pd.to_datetime(["2020-01-31"] * 3),
            "entity_id": [1, 2, 3],
            "exit_at": [pd.NaT, pd.Timestamp("2020-06-30"), pd.NaT],
        }
    )
    assert check_survivorship(ref, ref).status == PASS
    assert check_survivorship(ref[ref["entity_id"] != 2], ref).status == FAIL


def test_verdict_rules():
    assert decide([], dsr=0.97, pbo=0.3).verdict == "PASS"
    assert decide([], dsr=0.97, pbo=None).verdict == "PASS"
    assert decide([], dsr=0.90, pbo=0.3).verdict == "INCONCLUSIVE"
    assert decide([], dsr=0.97, pbo=0.55).verdict == "INCONCLUSIVE"
    assert decide([], dsr=0.79, pbo=0.1).verdict == "REJECT"
    assert decide([], dsr=0.99, pbo=0.6).verdict == "REJECT"
    assert decide([], skill_p=0.025).verdict == "PASS"
    assert decide([], skill_p=0.026).verdict == "REJECT"


def test_undefined_statistics_never_pass():
    assert decide([], dsr=float("nan"), pbo=None).verdict == "REJECT"
    assert decide([], skill_p=float("nan")).verdict == "REJECT"


def test_heavily_smoothed_returns_are_rejected_not_passed():
    import numpy as np

    from p2_research_validation import stats as st

    r = np.cumsum(np.random.default_rng(0).normal(0.001, 0.001, 60))  # rho1 close to 1
    t = st.sharpe_test(r)
    assert t.t_eff <= 1 or not np.isfinite(t.dsr)
    assert decide([], dsr=t.dsr, pbo=None).verdict == "REJECT"


def test_high_pbo_rejects_only_when_winner_fails_out_of_sample():
    # ADR-0007: interchangeable good variants -> INCONCLUSIVE, not REJECT.
    good = decide([], dsr=0.99, pbo=0.7, winner_oos_positive=1.0)
    assert good.verdict == "INCONCLUSIVE"
    assert "selection added nothing" in good.reasons[-1]
    assert decide([], dsr=0.99, pbo=0.7, winner_oos_positive=0.5).verdict == "REJECT"
    assert decide([], dsr=0.99, pbo=0.7, winner_oos_positive=0.2).verdict == "REJECT"
    # Missing evidence about the winner: stay on the conservative side.
    assert decide([], dsr=0.99, pbo=0.7).verdict == "REJECT"
    # The winner share never rescues a low DSR or a NaN.
    assert decide([], dsr=0.5, pbo=0.7, winner_oos_positive=1.0).verdict == "REJECT"
    assert decide([], dsr=0.99, pbo=0.7, winner_oos_positive=float("nan")).verdict == "REJECT"
    # Below the reject threshold the winner share changes nothing.
    assert decide([], dsr=0.99, pbo=0.3, winner_oos_positive=0.0).verdict == "PASS"


def test_missing_availability_time_fails():
    d = pd.to_datetime(["2020-01-31", "2020-02-29"])
    f = pd.DataFrame(
        {"decision_at": d, "entity_id": [1, 1], "feature_available_at": [d[0], pd.NaT]}
    )
    assert check_look_ahead(f).status == FAIL


def test_survivorship_uses_what_was_scored_not_the_declared_universe():
    from p2_research_validation.bias import traded_universe

    panel = sy.make_panel(n_issuers=60, n_months=48, seed=2)
    alive_at_end = set(panel.universe.loc[panel.universe["exit_at"].isna(), "entity_id"])
    s = panel.quality.rename(columns={"period_end": "decision_at", "x": "score"})
    s = s.merge(panel.universe[["decision_at", "entity_id"]])
    survivors = s[s["entity_id"].isin(alive_at_end)]
    feats = survivors.assign(feature_available_at=survivors["decision_at"])
    w = sy.quintile_weights(survivors)
    net, gross, to = sy.backtest(w, panel.returns, 0.0)
    # Declares the honest point-in-time universe but scored survivors only.
    res = StrategyResult(net, gross, to, w, panel.universe, feats, asset_returns=panel.returns)
    assert check_survivorship(res.universe, panel.universe).status == PASS  # the old blind spot
    assert check_survivorship(traded_universe(res), panel.universe).status == FAIL


def test_decide_needs_a_statistic_and_bh_refuses_nan():
    import numpy as np
    import pytest

    from p2_research_validation.stats import benjamini_hochberg

    with pytest.raises(ValueError):
        decide([])
    with pytest.raises(ValueError):
        benjamini_hochberg([0.01, np.nan, 0.5])


def test_in_sample_predictions_fail_the_out_of_fold_check():
    import numpy as np

    from p2_research_validation.bias import check_out_of_fold
    from p2_research_validation.contracts import SignalResult

    d = pd.date_range("2020-01-31", periods=10, freq="ME")
    labels = pd.DataFrame(
        {"decision_at": d, "entity_id": 1, "label": 0, "label_start": d, "label_end": d}
    )
    splits = [(np.arange(5), np.arange(5, 10))]
    oof = labels[["decision_at", "entity_id"]].iloc[5:].assign(score=0.1, ref=0.1, fold=0)
    ins = labels[["decision_at", "entity_id"]].assign(score=0.1, ref=0.1, fold=0)
    mk = lambda p: SignalResult(  # noqa: E731
        predictions=p, labels=labels, features=None, task="t", reference_model="r", splits=splits
    )
    assert check_out_of_fold(mk(oof)).status == PASS
    assert check_out_of_fold(mk(ins)).status == FAIL


def test_caps_and_bh_never_create_a_pass():
    assert decide([], dsr=0.99, pbo=0.2, caps=["survivorship: not checked"]).verdict == (
        "INCONCLUSIVE"
    )
    assert decide([], dsr=0.5, pbo=0.2, caps=["x"]).verdict == "REJECT"
    assert decide([], skill_p=0.01, bh_rejected=False).verdict == "INCONCLUSIVE"
    assert decide([], skill_p=0.01, bh_rejected=True).verdict == "PASS"


def test_delay_canary_catches_look_ahead_behind_honest_timestamps():
    from p2_research_validation import demo
    from p2_research_validation.bias import WARN, check_delay_canary

    panel = sy.make_panel(n_issuers=200, n_months=120, seed=3)
    q = panel.quality.sort_values(["entity_id", "period_end"])
    nxt = q.groupby("entity_id")["x"].shift(-1)
    leak = pd.DataFrame(
        {
            "decision_at": q["period_end"],
            "entity_id": q["entity_id"],
            "score": nxt,
            "feature_available_at": q["period_end"],  # the lie
        }
    ).dropna()
    honest = leak.assign(score=q.loc[leak.index, "x"])
    assert check_delay_canary(demo._strategy(panel, leak, panel.universe)).status == WARN
    assert check_delay_canary(demo._strategy(panel, honest, panel.universe)).status == PASS


def test_past_base_rate_uses_only_resolved_labels():
    from p2_research_validation.stats import past_base_rate

    d = pd.to_datetime(["2020-01-31", "2020-02-29", "2020-03-31"])
    lab = pd.DataFrame(
        {
            "decision_at": d,
            "label": [1, 0, 0],
            "label_start": d,
            "label_end": d + pd.Timedelta(1, "D"),
        }
    )
    r = past_base_rate(lab)
    assert np.isnan(r.iloc[0]) and r.iloc[1] == 1.0 and r.iloc[2] == 0.5


def test_closed_family_refuses_new_trials(tmp_path):
    import pytest

    from p2_research_validation.ledger import Ledger

    led = Ledger(tmp_path)
    led.register("f", "m", "h", trial_id="a")
    led.close_family("f")
    assert led.family_closed("f")
    with pytest.raises(ValueError, match="closed"):
        led.register("f", "m", "h2", trial_id="b")
