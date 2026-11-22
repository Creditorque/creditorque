"""Regression tests for quant review 2: each reproduces a probe that produced a PASS."""

import tempfile
from dataclasses import replace

import numpy as np
import pandas as pd
import pytest

from p2_research_validation import demo
from p2_research_validation import synthetic as sy
from p2_research_validation.bias import (
    FAIL,
    PASS,
    WARN,
    check_costs,
    check_return_gaps,
    check_strategy_survivorship,
)
from p2_research_validation.evaluate import evaluate_strategy
from p2_research_validation.ledger import Ledger


@pytest.fixture(scope="module")
def panel():
    return sy.make_panel(n_issuers=150, n_months=96, seed=0)


@pytest.fixture(scope="module")
def noise(panel):
    q = demo._observed_quality(panel)
    scores = q.assign(score=np.random.default_rng(1).standard_normal(len(q)))
    return demo._strategy(panel, scores, panel.universe)


def _closed_ledger():
    led = Ledger(tempfile.mkdtemp())
    led.register("f", "p1", "h", trial_id="t")
    led.close_family("f")
    return led


def test_fabricated_net_returns_fail_the_cost_check(noise):
    assert check_costs(noise).status == PASS
    assert check_costs(replace(noise, returns=noise.gross_returns + 0.004)).status == FAIL
    understated = replace(noise, turnover=noise.turnover * 0.05)  # review 3: cost check agreed
    assert check_costs(understated).status == WARN  # with itself; turnover now comes from weights
    wrong_bps = replace(noise, cost_model={"one_way_bps": 5.0})
    assert check_costs(wrong_bps).status == WARN


def test_zero_cost_is_what_was_paid_not_what_the_dict_says(noise, panel):
    zc = replace(noise, returns=noise.gross_returns, cost_model={"one_way_bps": 0})
    ev = evaluate_strategy(zc, "t", _closed_ledger(), panel.universe)
    assert ev.metrics["zero_cost"] is True


def test_missing_periods_inside_the_series_fail(noise):
    r = noise.returns.copy()
    r[r < 0] = np.nan
    assert check_return_gaps(noise.returns).status == PASS
    assert check_return_gaps(r).status == FAIL


def test_evidence_cannot_be_waived_and_waivers_need_reasons(panel):
    q = panel.quality.sort_values(["entity_id", "period_end"])
    leak = pd.DataFrame(
        {
            "decision_at": q["period_end"],
            "entity_id": q["entity_id"],
            "score": q.groupby("entity_id")["x"].shift(-1),
            "feature_available_at": q["period_end"],
        }
    ).dropna()
    res = demo._strategy(panel, leak, panel.universe)
    with pytest.raises(ValueError, match="needs a reason"):
        evaluate_strategy(res, "t", _closed_ledger(), panel.universe, {"delay canary": " "})
    ev = evaluate_strategy(res, "t", _closed_ledger(), panel.universe, {"delay canary": "trust me"})
    assert ev.verdict.verdict != "PASS"


def test_survivorship_without_features_is_not_checked(noise, panel):
    no_feats = replace(noise, features=pd.DataFrame())
    c = check_strategy_survivorship(no_feats, panel.universe)
    assert c.status == WARN and c.missing_input


def test_waivers_are_printed(noise, panel):
    from p2_research_validation.report import to_dict, to_markdown

    no_feats = replace(noise, features=pd.DataFrame())
    w = {"look-ahead (features)": "vendor gives no timestamps"}
    ev = evaluate_strategy(no_feats, "t", _closed_ledger(), panel.universe, w)
    assert any("waived by the caller" in r for r in ev.verdict.reasons)
    assert "vendor gives no timestamps" in to_markdown(to_dict(ev))


def test_reserved_family_prefix():
    with pytest.raises(ValueError, match="reserved"):
        Ledger(tempfile.mkdtemp()).register("x", "m", "h", trial_id="family:x")


def test_report_goes_stale_when_family_grows(noise, panel):
    from p2_research_validation.report import is_stale, to_dict

    led = Ledger(tempfile.mkdtemp())
    led.register("f", "p1", "h", trial_id="t")
    d = to_dict(evaluate_strategy(noise, "t", led, panel.universe))
    assert d["metrics"]["provisional"] and not is_stale(d, led)
    led.register("f", "p1", "h2", trial_id="t2")
    assert is_stale(d, led)


def _tiny_signal(pred_rows):
    from p2_research_validation.contracts import SignalResult

    d = pd.date_range("2020-01-31", periods=10, freq="ME")
    labels = pd.DataFrame(
        {"decision_at": d, "entity_id": 1, "label": 0, "label_start": d, "label_end": d}
    )
    preds = labels[["decision_at", "entity_id"]].iloc[pred_rows].assign(score=0.1, ref=0.1, fold=0)
    return SignalResult(preds, labels, None, "binary", "r", [(np.arange(5), np.arange(5, 10))])


def test_dropping_tested_rows_fails_coverage():
    from p2_research_validation.bias import check_out_of_fold

    assert check_out_of_fold(_tiny_signal(slice(5, 10))).status == PASS
    assert check_out_of_fold(_tiny_signal(slice(5, 9))).status == FAIL


def test_completed_signal_cannot_be_rejudged_on_new_predictions():
    from p2_research_validation.evaluate import _open_trial, signal_inputs_hash

    led = Ledger(tempfile.mkdtemp())
    led.register("f", "p3", "h", trial_id="s")
    first = _tiny_signal(slice(5, 10))
    led.complete("s", None, {}, inputs_hash=signal_inputs_hash(first))
    _open_trial(led, "s", signal_inputs_hash(first))
    other = replace(first, predictions=first.predictions.assign(score=0.9))
    with pytest.raises(ValueError, match="differ"):
        _open_trial(led, "s", signal_inputs_hash(other))


def test_rejudge_updates_the_family_p_value_and_keeps_the_trial_complete():
    # ADR-0033: when the referee's test changes, a completed trial is judged again on the same
    # inputs; the family is ranked on the new p-value and the old one stays in the log.
    led = Ledger(tempfile.mkdtemp())
    led.register("f", "p3", "h", trial_id="s")
    with pytest.raises(ValueError, match="not complete"):
        led.rejudge("s", {"p_value": 0.5}, "too early")
    led.complete("s", None, {"p_value": 0.001, "bss": 0.02}, inputs_hash="x")
    led.rejudge("s", {"p_value": 0.2, "p_value_before_rejudge": 0.001}, "test changed")
    (t,) = led.family("f")
    assert t.status == "complete" and led.trial("s")["status"] == "complete"
    assert t.metrics == {"p_value": 0.2, "bss": 0.02, "p_value_before_rejudge": 0.001}
    assert [e["event"] for e in led.events()] == ["register", "complete", "rejudge"]
    assert led.stored_inputs_hash("s") == "x"
    with pytest.raises(ValueError, match="already ended"):
        led.fail("s", "cannot end twice")
