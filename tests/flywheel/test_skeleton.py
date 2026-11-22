"""Walking skeleton (build step 2): clock, kernel features and labels, the five stages, one run.
Design 08 §3-6."""

import numpy as np
import pandas as pd
import pytest

from common.pit import AVAILABLE_AT
from flywheel import know
from flywheel.contracts import Score
from flywheel.explore import Explore, idea_agent, signal_result, spec_id
from flywheel.invest import COST, Invest, position_limit, turnover_limit
from flywheel.kernel import HORIZON_Q, feature_at, fit_logit, label_end, labels, panel, turns
from flywheel.learn import Learn
from flywheel.run import run_seed
from flywheel.store import PITStore
from flywheel.world import FINANCIAL_FIELDS, generate
from p2_research_validation import bias
from p2_research_validation.ledger import Ledger

W = generate(0)
Q = W.quarter_ends


@pytest.fixture(scope="module")
def store():
    s = PITStore()
    s.append(W.records, at=W.records[AVAILABLE_AT].min())
    return s


def _rec(issuer, field, period_end, available_at, value=1.0):
    return {"issuer": issuer, "field": field, "period_end": pd.Timestamp(period_end),
            "value": value, AVAILABLE_AT: pd.Timestamp(available_at),
            "source_id": f"{field}:{issuer}:{period_end}"}  # fmt: skip


def test_clock_yields_quarter_ends_from_start_and_rejects_bad_start():
    assert list(turns(Q, 38)) == [Q[38], Q[39]]
    for bad in (-1, len(Q)):
        with pytest.raises(ValueError):
            list(turns(Q, bad))


def test_level_feature_is_the_previous_quarter_known_at_the_decision(store):
    view = store.as_of(Q[10])
    f = feature_at(view, "net_leverage", "level", Q[[9, 10]])
    fin = W.records[(W.records["field"] == "net_leverage") & (W.records["issuer"] == "I007")]
    for d, prev in ((Q[9], Q[8]), (Q[10], Q[9])):
        row = f[(f["decision_at"] == d) & (f["issuer"] == "I007")].iloc[0]
        truth = fin[fin["period_end"] == prev].iloc[0]
        assert row["x"] == truth["value"] and row["fact_ids"] == [truth["source_id"]]
        assert row["feature_available_at"] <= d
    assert (f["feature_available_at"] <= f["decision_at"]).all()


def test_change_feature_spans_the_horizon(store):
    view = store.as_of(Q[12])
    lev = W.records[(W.records["field"] == "net_leverage") & (W.records["issuer"] == "I003")]
    v = lev.set_index("period_end")["value"]
    f = feature_at(view, "net_leverage", "change", Q[[12]])
    row = f[f["issuer"] == "I003"].iloc[0]
    assert row["x"] == pytest.approx(v[Q[11]] - v[Q[11 - HORIZON_Q]])
    assert len(row["fact_ids"]) == 2
    # The first decision date with a change: 4 quarters back from the latest known quarter.
    assert feature_at(view, "net_leverage", "change", Q[[HORIZON_Q]]).empty
    assert not feature_at(view, "net_leverage", "change", Q[[HORIZON_Q + 1]]).empty


def test_feature_ignores_a_record_not_yet_available():
    view = pd.DataFrame([_rec("A", "x", "2001-03-31", "2001-05-15", 1.0),
                         _rec("A", "x", "2001-06-30", "2001-08-14", 2.0)])  # fmt: skip
    d = pd.DatetimeIndex(["2001-08-13", "2001-08-14"])
    assert feature_at(view, "x", "level", d)["x"].tolist() == [1.0, 2.0]


def test_label_counts_a_downgrade_only_inside_the_window():
    d = pd.Timestamp("2005-03-31")
    view = pd.DataFrame([_rec("A", "downgrade", d, d),  # on the decision day: not after it
                         _rec("B", "downgrade", "2006-03-31", "2006-03-31"),  # last day: in
                         _rec("C", "downgrade", "2006-04-01", "2006-04-01")])  # fmt: skip
    rows = pd.DataFrame({"decision_at": [d] * 4, "issuer": list("ABCD")})
    out = labels(view, rows)
    assert out["label"].tolist() == [0, 1, 0, 0]
    assert (out["label_end"] == label_end(d)).all() and label_end(d) == pd.Timestamp("2006-03-31")


def test_panel_only_uses_decisions_whose_label_closed(store):
    t = Q[20]
    rows = panel(store.as_of(t), "net_leverage", "change", t, Q)
    assert rows["label_end"].max() <= t and rows["decision_at"].max() == Q[20 - HORIZON_Q]


def test_fit_logit_recovers_a_known_slope():
    rng = np.random.default_rng(1)
    x = rng.normal(size=20_000)
    y = (rng.random(x.size) < 1 / (1 + np.exp(-(-2.0 + 0.8 * x)))).astype(float)
    a, b = fit_logit(x, y)
    assert a == pytest.approx(-2.0, abs=0.08) and b == pytest.approx(0.8, abs=0.06)


def test_idea_agent_proposes_22_distinct_specs():
    specs = idea_agent()
    assert len(specs) == 2 * len(FINANCIAL_FIELDS) == 22
    assert len({spec_id(s) for s in specs}) == 22


def test_explore_hands_p2_clean_out_of_fold_predictions(store):
    t = Q[28]
    r = signal_result(panel(store.as_of(t), "net_leverage", "change", t, Q))
    checks = [bias.check_look_ahead(r.features), *bias.check_label_leakage(r),
              bias.check_out_of_fold(r)]  # fmt: skip
    assert [c.status for c in checks] == ["PASS"] * 4


def test_explore_judges_each_spec_once_in_one_whole_family(store, tmp_path):
    ex = Explore(Ledger(tmp_path), "fam", Q, 0)
    # At Q[19] the level specs have enough history but the change specs do not: wait.
    assert ex.run(store, Q[19], {}) == [] and not ex.ledger.events()
    passed = ex.run(store, Q[28], {})
    n_events = len(ex.ledger.events())
    assert len(ex.report) == 22 and ex.ledger.family_closed("fam")
    assert {(r["n_trials"], r["provisional"]) for r in ex.report.values()} == {(22, False)}
    assert ex.run(store, Q[29], {}) == passed and len(ex.ledger.events()) == n_events


def test_a_crash_after_registering_still_counts_every_trial(store, tmp_path, monkeypatch):
    import flywheel.explore as E

    real, calls = E.signal_result, []

    def third_fails(rows):
        calls.append(1)
        if len(calls) == 3:
            raise RuntimeError("fit failed")
        return real(rows)

    monkeypatch.setattr(E, "signal_result", third_fails)
    ex = Explore(Ledger(tmp_path), "fam", Q, 0)
    with pytest.raises(RuntimeError, match="fit failed"):
        ex.run(store, Q[28], {})
    statuses = [ex.ledger.trial(spec_id(s))["status"] for s in idea_agent()[:3]]
    assert statuses == ["fail"] * 3 and ex.ledger.family_closed("fam")


def test_rails():
    target = pd.Series([-0.01, -0.005, 0.002])
    clipped, check = position_limit(target, 200)
    assert clipped.tolist() == [-0.005, -0.005, 0.0] and check == "clipped"
    assert position_limit(clipped, 200)[1] == "pass"
    trades, check = turnover_limit(pd.Series([-0.04, -0.04, 0.02]), cap=0.05)
    assert trades.abs().sum() == pytest.approx(0.05) and check == "scaled 0.500"
    small, check = turnover_limit(pd.Series([-0.01]), cap=0.05)
    assert small.tolist() == [-0.01] and check == "pass"


def _score(issuer, t, p, spec="spec-x", facts=None):
    return Score(issuer, t, "downgrade", p, spec, facts or (f"fin:{issuer}:net_leverage",))


def test_invest_underweights_hot_names_with_reasons_and_cost_then_restores():
    t, t2 = Q[16], Q[17]
    inv = Invest()
    ctx = {i: None for i in ["A", "B", *(f"Z{k:03d}" for k in range(198))]}  # N = 200
    dec = inv.run(t, [_score("A", t, 0.5), _score("B", t, 0.01)], ctx)
    assert [(d.issuer, d.action, d.size) for d in dec] == [("A", "underweight", -1 / 200)]
    assert dec[0].reasons == ("spec-x", "fin:A:net_leverage")  # the spec and its facts only
    assert dec[0].cost == pytest.approx(COST / 200)
    assert dec[0].rail_checks["position_limit"] == "pass"
    again = inv.run(t2, [_score("A", t2, 0.01)], ctx)
    assert [(d.issuer, d.action, d.size) for d in again] == [("A", "restore", 0.0)]
    assert again[0].reasons == ("spec-x", "fin:A:net_leverage")  # the spec now below it


def _downgraded_in(issuer, a, b):
    dg = W.records[(W.records["field"] == "downgrade") & (W.records["issuer"] == issuer)]
    return ((dg[AVAILABLE_AT] > a) & (dg[AVAILABLE_AT] <= b)).any()


def test_learn_resolves_at_the_horizon_and_know_sees_the_trace_only_then():
    s = PITStore()
    s.append(W.records, at=W.records[AVAILABLE_AT].min())
    t0, t_end, t_prev = Q[20], label_end(Q[20]), Q[20 - HORIZON_Q]
    names = sorted(set(W.records["issuer"]))
    hit = next(i for i in names if _downgraded_in(i, t0, t_end))
    # Downgraded just before the decision, not after it: the outcome must be 0.
    before_only = next(
        i for i in names if _downgraded_in(i, t_prev, t0) and not _downgraded_in(i, t0, t_end)
    )
    universe = {i: None for i in names}
    dec = Invest().run(t0, [_score(i, t0, 0.9) for i in (hit, before_only)], universe)
    learn = Learn()
    for k in range(20, 20 + HORIZON_Q):
        assert learn.resolve(s, Q[k]) == []
        learn.record(dec if k == 20 else [], [])
    traces = learn.resolve(s, Q[20 + HORIZON_Q])
    got = {(tr.decision_id.split(":")[1], tr.outcome) for tr in traces}
    assert got == {(hit, 1), (before_only, 0)}
    before = know.contexts(s, Q[20 + HORIZON_Q] - pd.Timedelta(days=1))
    after = know.contexts(s, Q[20 + HORIZON_Q])
    assert before[hit].precedents == [] and len(after[hit].precedents) == 1
    assert after[hit].precedents[0] in traces


def test_learn_realized_brier_is_the_mean_squared_error(store):
    t0, t_end = Q[20], label_end(Q[20])
    names = sorted(set(W.records["issuer"]))
    hit = next(i for i in names if _downgraded_in(i, t0, t_end))
    quiet = next(i for i in names if not _downgraded_in(i, t0, t_end))
    learn = Learn()
    learn.record([], [_score(hit, t0, 0.2, "s"), _score(quiet, t0, 0.2, "s")])
    learn.resolve(PITStore(), Q[21])  # not due yet: nothing resolved
    assert learn.realized_brier() == {}
    learn.resolve(store, t_end)
    assert learn.realized_brier()["s"] == pytest.approx(((0.2 - 1) ** 2 + 0.2**2) / 2)


def test_one_seed_runs_every_turn_and_each_trace_reaches_know_at_t_plus_4(tmp_path):
    # This test is about the loop, not the referee. Since ADR-0033 a spec passing alone in a
    # family of 22 needs at least 8 time blocks and a 40-quarter world has 3 or 4 at the first
    # judgement, so this world is longer: 64 quarters, first turn at quarter 58 (10 or 11 blocks).
    long = {"start_q": 58, "n_quarters": 64}
    out = run_seed(0, tmp_path, **long)
    assert out["turns"] == 6 and [r["contexts"] for r in out["turn_log"]] == [200] * 6
    tic = out["trace_in_context"]
    assert tic["checked"] == out["traces"] > 0
    assert tic["found"] == tic["checked"] and tic["early"] == 0
    with pytest.raises(FileExistsError):
        run_seed(0, tmp_path, **long)


def test_a_changed_test_rejudges_a_completed_trial_once_and_keeps_the_old_p_value(
    store, tmp_path, monkeypatch
):
    # ADR-0033: p3's trials were completed under the old test. Judged again on the same inputs,
    # the ledger gets one rejudge event, Benjamini-Hochberg ranks on the new p-value, and the
    # report shows the old one beside it.
    from p2_research_validation import evaluate, stats
    from p2_research_validation.evaluate import evaluate_signal
    from p2_research_validation.ledger import Ledger

    t = Q[28]
    r = signal_result(panel(store.as_of(t), "net_leverage", "change", t, Q))
    led = Ledger(tmp_path)
    led.register("f", "flywheel", "h", trial_id="s")
    led.register("f", "flywheel", "a sibling completed under the old test", trial_id="old")
    led.complete("old", None, {"p_value": 0.0001}, inputs_hash="x")
    led.close_family("f")
    with monkeypatch.context() as m:  # stands in for the test in force when the trial completed
        m.setattr(evaluate, "SIGNAL_TEST", "an earlier test")
        m.setattr(stats, "block_signflip_pvalue", lambda df, block, **k: (0.001, 3))
        m.setattr(stats, "cluster_t_pvalue", lambda df, **k: (0.001, 200))
        old = evaluate_signal(r, "s", led)
    assert old.metrics["p_value"] == 0.001 and old.verdict.verdict == "PASS"
    new = evaluate_signal(r, "s", led)
    assert new.metrics["p_value"] >= 1 / 8  # three blocks cannot do better
    assert new.metrics["p_value_before_rejudge"] == 0.001 and new.verdict.verdict == "REJECT"
    # Ranked on the new value; the sibling's stale 0.0001 counts as p = 1 until it is rejudged.
    assert new.metrics["p_value_bh"] == pytest.approx(min(1.0, 2 * new.metrics["p_value"]))
    again = evaluate_signal(r, "s", led, seed=7)  # another seed is not another test
    assert [e["event"] for e in led.events() if e["trial_id"] == "s"] == [
        "register", "complete", "rejudge",
    ]  # fmt: skip
    assert again.metrics["p_value_before_rejudge"] == 0.001
    assert again.verdict.verdict == "REJECT"
