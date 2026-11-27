"""Walking skeleton (build step 2): clock, kernel features and labels, the five stages, one run.
Design 08 §3-6."""

import numpy as np
import pandas as pd
import pytest

from flywheel import know
from flywheel import signals as forge
from flywheel.contracts import Decision, PassedSpec, Score, SpecRecord
from flywheel.explore import SUSPEND_AFTER, Explore, idea_agent, suspended
from flywheel.invest import (
    COST,
    ENTER_EDGE,
    EXIT_EDGE,
    Invest,
    position_limit,
    turnover_limit,
)
from flywheel.judge import Ledger, walk_forward
from flywheel.kernel import HORIZON_Q, feature_at, fit_logit, label_end, labels, panel, turns
from flywheel.learn import UNATTRIBUTED, Learn, active_return, contributions
from flywheel.pit import AVAILABLE_AT
from flywheel.run import ALL, run_seed
from flywheel.signals import predictions
from flywheel.signals import recipe_id as spec_id
from flywheel.store import PITStore
from flywheel.world import FINANCIAL_FIELDS, generate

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


def test_idea_agent_proposes_27_distinct_specs():
    specs = idea_agent()
    # 11 financial fields x 2 transforms, the spread x 3, the text x 2 (ADR-0040).
    assert len(specs) == 2 * len(FINANCIAL_FIELDS) + 3 + 2 == 27
    assert len({spec_id(s) for s in specs}) == 27


def test_explore_predictions_are_out_of_fold_and_purged(store):
    t = Q[28]
    rows = panel(store.as_of(t), "net_leverage", "change", t, Q)
    pred = predictions(rows)
    d = rows.sort_values(["decision_at", "issuer"]).reset_index(drop=True)
    splits = walk_forward(d, 8, 4)
    # Every test row is predicted exactly once, and no fit saw a label still open at its
    # block's first decision date.
    assert (
        len(pred)
        == sum(len(te) for _, te in splits)
        == pred[["decision_at", "entity_id"]].drop_duplicates().shape[0]
    )
    for tr, te in splits:
        first = d.iloc[te]["decision_at"].min()
        assert (d.iloc[tr]["label_end"] < first).all() and len(tr) > 0
        # Independent of the splitter: the reference each test row carries is the downgrade
        # rate of exactly the rows resolved before its block began.
        resolved = d[d["label_end"] < first]["label"].mean()
        block = pred[pred["decision_at"].isin(d.iloc[te]["decision_at"])]
        assert block["ref"].nunique() == 1 and block["ref"].iloc[0] == pytest.approx(resolved)
    assert pred["fold"].nunique() == len(splits) and pred["score"].between(0, 1).all()


def test_explore_refuses_a_feature_from_the_future(store):
    t = Q[28]
    rows = panel(store.as_of(t), "net_leverage", "change", t, Q)
    late = rows.assign(feature_available_at=rows["decision_at"] + pd.Timedelta(days=1))
    with pytest.raises(ValueError, match="not yet available"):
        predictions(late)


def test_explore_judges_each_spec_once_in_one_whole_family(store, tmp_path):
    ex = Explore(Ledger(tmp_path), "fam", Q, 0)
    # At Q[19] the level specs have enough history but the change specs do not: wait.
    assert ex.run(store, Q[19], {}) == [] and not ex.ledger.events()
    passed = ex.run(store, Q[28], {})
    n_events = len(ex.ledger.events())
    assert len(ex.report) == 27 and ex.ledger.family_closed("fam")
    assert {r["n_trials"] for r in ex.report.values()} == {27}
    assert ex.run(store, Q[29], {}) == passed and len(ex.ledger.events()) == n_events


def test_a_crash_after_registering_still_counts_every_trial(store, tmp_path, monkeypatch):
    import flywheel.explore as E

    real, calls = E.forge.predictions, []

    def third_fails(rows):
        calls.append(1)
        if len(calls) == 3:
            raise RuntimeError("fit failed")
        return real(rows)

    monkeypatch.setattr(E.forge, "predictions", third_fails)
    ex = Explore(Ledger(tmp_path), "fam", Q, 0)
    with pytest.raises(RuntimeError, match="fit failed"):
        ex.run(store, Q[28], {})
    statuses = [ex.ledger.status(spec_id(s)) for s in idea_agent()[:3]]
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


REF = 0.05  # the reference of the scores built here
ENTER, EXIT = REF + ENTER_EDGE, REF + EXIT_EDGE  # the same thresholds as probabilities


def _score(issuer, t, p, spec="spec-x", facts=None, ref=REF):
    return Score(issuer, t, "downgrade", p, ref, spec, facts or (f"fin:{issuer}:net_leverage",))


def test_invest_underweights_hot_names_with_reasons_and_cost_then_restores():
    t, t2 = Q[16], Q[17]
    inv = Invest()
    ctx = {i: None for i in ["A", "B", *(f"Z{k:03d}" for k in range(198))]}  # N = 200
    dec = inv.run(t, [_score("A", t, 0.5), _score("B", t, 0.01)], ctx)
    assert [(d.issuer, d.action, d.size) for d in dec] == [("A", "underweight", -1 / 200)]
    assert dec[0].reasons == ("spec-x", "fin:A:net_leverage")  # the spec and its facts only
    assert dec[0].cost == pytest.approx(2 * COST / 200)  # the trade and its funding leg
    assert dec[0].sources == ("spec-x",)  # the account that owns the position
    assert dec[0].rail_checks["position_limit"] == "pass"
    again = inv.run(t2, [_score("A", t2, 0.01)], ctx)
    assert [(d.issuer, d.action, d.size) for d in again] == [("A", "restore", 0.0)]
    assert again[0].reasons == ("spec-x", "fin:A:net_leverage")  # the spec now below it
    assert again[0].sources == ()  # a restore opens nothing


def test_invest_trades_on_the_edge_over_each_scores_own_reference():
    # The same probability is an entry against a 5% reference and no trade against 8%: the
    # break-even is an excess over the names that fund the underweight (ADR-0039).
    ctx = {i: None for i in ["A", "B", *(f"Z{k:03d}" for k in range(198))]}
    inv = Invest()
    dec = inv.run(Q[16], [_score("A", Q[16], 0.12), _score("B", Q[16], 0.12, ref=0.08)], ctx)
    assert [d.issuer for d in dec] == ["A"]
    # A restores below its own reference; a name scored above a low reference is held.
    out = inv.run(Q[17], [_score("A", Q[17], 0.07, ref=0.08)], ctx)
    assert [(d.issuer, d.action) for d in out] == [("A", "restore")]
    # Two sources above the entry both own the position; one below it does not.
    three = [
        _score("B", Q[18], 0.30, "skill-s", ref=0.04),
        _score("B", Q[18], 0.20, "spec-x"),
        _score("B", Q[18], 0.06, "spec-y"),
        _score("B", Q[18], 0.25, "skill-s", ref=0.04),  # the same source twice counts once
    ]
    assert inv.run(Q[18], three, ctx)[0].sources == ("skill-s", "spec-x")


def test_invest_enters_above_break_even_and_holds_until_the_base_rate():
    # Break-even: a round trip costs 4 * COST per unit of weight, a downgrade avoided saves 8%.
    assert ENTER_EDGE == pytest.approx(4 * COST / 0.08) and EXIT_EDGE == 0.0
    inv = Invest()
    ctx = {i: None for i in ["A", "B", *(f"Z{k:03d}" for k in range(198))]}
    held = lambda: {i: w for i, w in inv.active.items() if w}  # noqa: E731
    lo, hi, mid = ENTER - 0.005, ENTER + 0.005, (ENTER + EXIT) / 2
    assert inv.run(Q[16], [_score("A", Q[16], lo), _score("B", Q[16], hi)], ctx)
    assert held() == {"B": -1 / 200}  # just below the entry would not pay for its round trip
    # In the band nothing trades: B stays underweight, A stays at benchmark.
    assert inv.run(Q[17], [_score("A", Q[17], lo), _score("B", Q[17], mid)], ctx) == []
    assert held() == {"B": -1 / 200}
    # One spec below the base rate does not restore a name another spec keeps in the band.
    both = [_score("B", Q[18], 0.01, "s1"), _score("B", Q[18], mid, "s2")]
    assert inv.run(Q[18], both, ctx) == []
    out = inv.run(Q[19], [_score("B", Q[19], 0.04)], ctx)
    assert [(d.issuer, d.action, d.size) for d in out] == [("B", "restore", 0.0)]
    assert out[0].reasons == ("spec-x", "fin:B:net_leverage")
    # A name no spec scores any more goes back to benchmark.
    inv.run(Q[20], [_score("A", Q[20], 0.5)], ctx)
    out = inv.run(Q[21], [], ctx)
    assert [(d.issuer, d.action, d.reasons) for d in out] == [("A", "restore", ())]


def test_invest_holds_a_part_filled_underweight_while_the_score_is_in_the_band():
    inv = Invest()
    names = [f"H{k:02d}" for k in range(20)]
    ctx = {i: None for i in [*names, *(f"Z{k:03d}" for k in range(180))]}  # N = 200
    # 20 full underweights want 0.10 of turnover: the rail fills half of each.
    dec = inv.run(Q[16], [_score(i, Q[16], 0.5) for i in names], ctx)
    assert [d.size for d in dec] == pytest.approx([-0.5 / 200] * 20)
    assert dec[0].rail_checks["turnover_limit"] == "scaled 0.500"
    mid = (ENTER + EXIT) / 2
    assert inv.run(Q[17], [_score(i, Q[17], mid) for i in names], ctx) == []
    assert inv.active[names].tolist() == pytest.approx([-0.5 / 200] * 20)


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


def test_learn_realized_brier_is_the_mean_squared_error():
    store = PITStore()  # its own: Learn appends each resolved score's outcome
    store.append(W.records, at=W.records[AVAILABLE_AT].min())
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
    # Each resolved score left its loss difference against ref 0.05 in the store, dated by its
    # decision and known from the turn it resolved; one date is not a block yet.
    out = store.as_of(t_end)
    out = out[out["field"] == know.OUTCOME_FIELD].set_index("issuer")
    assert out.loc[hit, "value"] == pytest.approx((0.05 - 1) ** 2 - (0.2 - 1) ** 2)
    assert out.loc[quiet, "value"] == pytest.approx(0.05**2 - 0.2**2)
    assert set(out["period_end"]) == {t0} and set(out[AVAILABLE_AT]) == {t_end}
    assert know.spec_records(store, t_end)["s"].blocks == ()


def _outcomes(spec, values_by_date, at):
    """Outcome rows as Learn writes them: two issuers per decision date."""
    rows = [(d, i, v) for d, vs in values_by_date.items() for i, v in zip("AB", vs, strict=True)]
    return pd.DataFrame(
        {
            "issuer": [i for _, i, _ in rows],
            "field": know.OUTCOME_FIELD,
            "period_end": [d for d, _, _ in rows],
            "value": [v for _, _, v in rows],
            AVAILABLE_AT: at,
            "source_id": [f"{know.OUTCOME_FIELD}:{spec}:{d.date()}:{i}" for d, i, _ in rows],
        }
    )


def test_know_groups_resolved_scores_into_complete_blocks_of_one_horizon():
    s = PITStore()
    # Six decision dates: one complete block of four (mean of 8 values), two dates left over.
    vals = {Q[k]: (0.01 * k, 0.03 * k) for k in range(6)}
    s.append(_outcomes("s1", vals, Q[10]), at=Q[10])
    assert know.spec_records(s, Q[9]) == {}  # not known before the turn that resolved them
    rec = know.spec_records(s, Q[10])["s1"]
    assert rec.blocks == pytest.approx((0.02 * (0 + 1 + 2 + 3) / 4,))
    # Two more dates complete the second block; another spec's rows stay apart.
    s.append(_outcomes("s1", {Q[6]: (-1.0, -1.0), Q[7]: (-1.0, -1.0)}, Q[12]), at=Q[12])
    s.append(_outcomes("s2", {Q[k]: (1.0, 1.0) for k in range(4)}, Q[12]), at=Q[12])
    recs = know.spec_records(s, Q[12])
    assert recs["s1"].blocks == pytest.approx((0.03, (0.04 + 0.12 + 0.05 + 0.15 - 4) / 8))
    assert recs["s2"].blocks == (1.0,)


def test_studio_withdraws_after_consecutive_blocks_at_or_below_zero(store):
    assert SUSPEND_AFTER == 3
    spec = PassedSpec("s", "net_leverage", "change", "downgrade_4q", HORIZON_Q, "v")
    rec = lambda *b: {"s": SpecRecord("s", b)}  # noqa: E731
    assert suspended(["s"], {}) == []  # no record yet
    assert suspended(["s"], rec(-1.0, -1.0)) == []  # two blocks are not enough
    assert suspended(["s"], rec(-1.0, -1.0, 0.1, -1.0, -1.0)) == []  # not consecutive
    assert suspended(["s"], rec(0.1, -1.0, 0.0, -1.0)) == ["s"]  # zero is not above zero
    assert suspended(["s"], rec(-1.0, -1.0, -1.0, 0.5, 0.5)) == ["s"]  # and it never lifts
    live = forge.score(store, spec.recipe, Q[30], Q)
    assert len(live) == 200 and all(0 < s.ref < 0.2 for s in live)  # ref: the fit's event rate
    assert len({s.ref for s in live}) == 1


def test_the_forge_runs_without_the_studio_and_gives_no_verdict(store):
    import ast
    import inspect

    # Independent: the module imports neither the Studio nor the stages after it, in any
    # form of import, and takes nothing from the judge that could give a verdict.
    names = set()
    for n in ast.walk(ast.parse(inspect.getsource(forge))):
        if isinstance(n, ast.Import):
            names |= {part for a in n.names for part in a.name.split(".")}
        elif isinstance(n, ast.ImportFrom):
            names |= set((n.module or "").split(".")) | {a.name for a in n.names}
    assert not names & {"explore", "idea", "invest", "learn", "run", "know"}
    assert not names & {"PASS", "judge_family", "Judgement", "Ledger", "benjamini_hochberg"}
    assert not hasattr(forge, "suspended") and not hasattr(forge, "SUSPEND_AFTER")
    # Any recipe on its list can be made, approved or not; a spec's id is its recipe's id.
    rs = forge.recipes()
    assert len(rs) == 27 and rs == idea_agent()
    decoy = next(r for r in rs if r["field"] != "net_leverage")
    hist = forge.history(store, decoy, Q[30], Q)
    assert hist["decision_at"].max() < Q[30] and hist["score"].between(0, 1).all()
    assert hist.equals(predictions(forge.labelled(store, decoy, Q[30], Q)))
    sc = forge.score(store, decoy, Q[30], Q)
    assert len(sc) == 200 and {s.spec_id for s in sc} == {forge.recipe_id(decoy)}
    assert forge.recipe_id(decoy | {"role": "control"}) == forge.recipe_id(decoy)


def test_the_studio_hands_on_only_specs_whose_live_record_holds(store, tmp_path):
    ex = Explore(Ledger(tmp_path), "fam", Q, 0, agent=list)  # nothing new to judge
    passed = [PassedSpec(i, "net_leverage", "change", "downgrade_4q", HORIZON_Q, i) for i in "ab"]
    ex.passed = list(passed)
    assert ex.run(store, Q[28], {}) == passed and ex.withdrawn == []
    bad = {"a": SpecRecord("a", (-1.0,) * SUSPEND_AFTER), "b": SpecRecord("b", (0.1,))}
    assert ex.run(store, Q[29], {}, bad) == passed[1:] and ex.withdrawn == ["a"]
    assert ex.passed == passed  # the verdict stays on record; only the approval is withdrawn
    assert ex.run(store, Q[30], {}, {}) == passed  # the Studio keeps no memory of its own


def test_one_seed_runs_every_turn_and_each_trace_reaches_know_at_t_plus_4(tmp_path):
    # Seed 200 is a development seed (ADR-0034); the acceptance seeds 0-19 are not run here.
    out = run_seed(200, tmp_path, n_quarters=80, rings=ALL)  # 12 turns; the acceptance run has 44
    assert out["turns"] == 12 and [r["contexts"] for r in out["turn_log"]] == [200] * 12
    # The loop: the scores of turns 0-3 have all resolved at turn 7, and Know's record then
    # holds its first block, not a turn earlier; no spec is suspended on one or two blocks.
    assert [r["live_blocks"] for r in out["turn_log"]] == [0] * 7 + [1] * 4 + [2]
    assert not out["factor_suspended"] and all(r["suspended"] == [] for r in out["turn_log"])
    tic = out["trace_in_context"]
    assert tic["checked"] == out["traces"] > 0
    assert tic["found"] == tic["checked"] and tic["early"] == 0
    # The book is settled before the turn's trades are recorded: up to and including the first
    # turn that trades there is nothing to settle; later turns do.
    log = out["turn_log"]
    k = next(i for i, r in enumerate(log) if r["decisions"])
    assert all(r["active_return"] == pytest.approx(0.0, abs=1e-15) for r in log[: k + 1])
    assert any(abs(r["active_return"]) > 1e-9 for r in log[k + 1 :])
    with pytest.raises(FileExistsError):
        run_seed(200, tmp_path, n_quarters=80, rings=ALL)


def test_active_return_of_a_fully_invested_book_by_hand():
    r = pd.Series({"A": -0.08, "B": 0.01, "C": 0.01, "D": 0.01})  # benchmark: -0.0125
    assert active_return({}, r) == pytest.approx(0.0)
    # A fully underweighted: the book is B, C, D at 1/3 each and earns 0.01.
    assert active_return({"A": -0.25}, r) == pytest.approx(0.01 - (-0.0125))
    # Underweighting a name that was not downgraded changes nothing when the rest earn the same.
    flat = pd.Series({"A": 0.01, "B": 0.01})
    assert active_return({"A": -0.5}, flat) == pytest.approx(0.0)
    assert active_return({"A": -0.25}, pd.Series(dtype=float)) == 0.0


def test_contributions_sum_to_the_active_return_for_any_book():
    # The defining property: sum over names of active weight x (return - book return) is the
    # book's active return, whatever the weights, the owners and the returns.
    rng = np.random.default_rng(0)
    for _ in range(50):
        n = int(rng.integers(3, 30))
        names = [f"I{k}" for k in range(n)]
        r = pd.Series(rng.normal(0, 0.05, n), index=names)
        owners, book = {}, {}
        for i in names[: int(rng.integers(0, n))]:
            w = -rng.uniform(0, 1 / n)
            cut = rng.uniform(0, 1)
            owners[i], book[i] = {"a": w * cut, "b": w * (1 - cut)}, w
        owners["GONE"], book["GONE"] = {"a": -0.01}, -0.01  # a name with no return this quarter
        parts = contributions(owners, r)
        assert sum(parts.values()) == pytest.approx(active_return(book, r), abs=1e-14)
    # By hand: A fully underweighted in a book of four, owned 3:1 by two sources.
    r = pd.Series({"A": -0.08, "B": 0.01, "C": 0.01, "D": 0.01})
    parts = contributions({"A": {"s1": -0.1875, "s2": -0.0625}}, r)
    assert parts["s1"] == pytest.approx(0.75 * 0.0225) and parts["s2"] == pytest.approx(0.005625)
    assert contributions({"A": {"s1": -0.25}}, pd.Series(dtype=float)) == {}


def test_learn_shares_a_position_and_its_costs_between_its_sources():
    def trade(k, size, cost, sources=()):
        action = "underweight" if sources else "restore"
        return Decision(f"d{k}", Q[20 + k], "A", action, size, (), {}, cost, sources)

    learn = Learn()
    learn.record([trade(0, -0.002, 0.0004, ("s1", "s2"))], [])  # shared equally
    assert learn.owners["A"] == pytest.approx({"s1": -0.001, "s2": -0.001})
    learn.record([trade(1, -0.005, 0.0006, ("s1",))], [])  # the add-on is s1's alone
    assert learn.owners["A"] == pytest.approx({"s1": -0.004, "s2": -0.001})
    learn.record([trade(2, -0.0025, 0.0005)], [])  # half restored: in proportion, 4 : 1
    assert learn.owners["A"] == pytest.approx({"s1": -0.002, "s2": -0.0005})
    learn.record([trade(3, 0.0, 0.0005)], [])
    assert learn.owners["A"] == {} and learn.book["A"] == 0.0
    acc = learn.attribution()
    assert acc["s1"]["cost"] == pytest.approx(0.0002 + 0.0006 + 0.0004 + 0.0004)
    assert acc["s2"]["cost"] == pytest.approx(0.0002 + 0.0001 + 0.0001)
    assert sum(a["cost"] for a in acc.values()) == pytest.approx(learn.costs)
    # An underweight that names no source is kept in an account of its own, not dropped; so
    # is the cost of a trade in a name the book does not hold.
    learn.record([Decision("d9", Q[30], "B", "underweight", -0.001, (), {}, 0.0001)], [])
    assert learn.owners["B"] == {UNATTRIBUTED: -0.001}
    learn.record([Decision("d10", Q[30], "C", "restore", 0.0, (), {}, 0.0003)], [])
    assert learn.attribution()[UNATTRIBUTED]["cost"] == pytest.approx(0.0004)
    assert learn.attribution_gap() < 1e-15
    # Two trades in one name in one call: the second sees the first.
    two = Learn()
    two.record([trade(0, -0.002, 0.0, ("s1",)), trade(1, -0.005, 0.0, ("s2",))], [])
    assert two.owners["A"] == pytest.approx({"s1": -0.002, "s2": -0.003})
    assert two.book["A"] == -0.005
    with pytest.raises(ValueError, match="no overweight"):
        two.record([Decision("d11", Q[30], "A", "restore", 0.001, (), {}, 0.0)], [])


def test_the_attribution_gap_is_large_when_the_accounts_are_wrong():
    def settled():
        store = PITStore()
        store.append(W.records, at=W.records[AVAILABLE_AT].min())
        learn = Learn()
        ret = W.records[(W.records["field"] == "return") & (W.records["period_end"] == Q[21])]
        names = ret.sort_values("value")["issuer"].tolist()
        n = len(names)
        learn.record(
            [Decision("a", Q[20], names[0], "underweight", -1 / n, (), {}, 0.001, ("s1",)),
             Decision("b", Q[20], names[-1], "underweight", -1 / n, (), {}, 0.001, ("s2",))], []
        )  # fmt: skip
        return learn, store, names

    learn, store, names = settled()
    learn.resolve(store, Q[21])
    assert learn.attribution_gap() < 1e-15 and abs(learn.gross[-1]) > 1e-5
    # The owners no longer hold what the book holds: the per-turn gap shows it.
    learn, store, names = settled()
    learn.owners[names[0]]["s1"] *= 0.5
    learn.resolve(store, Q[21])
    assert learn.gap > 1e-6 and learn.attribution_gap() == pytest.approx(learn.gap)
    # A return or a cost that reached the book and no account, or the reverse.
    for key in ("gross", "cost"):
        learn, store, names = settled()
        learn.resolve(store, Q[21])
        learn.accounts["s1"][key] += 1e-4
        assert learn.attribution_gap() == pytest.approx(1e-4)
    learn.accounts["s1"]["gross"] = float("nan")
    assert learn.attribution_gap() == float("inf")  # not a number is not a small gap
    learn, store, names = settled()
    learn.owners[names[0]]["s1"] = float("nan")
    learn.resolve(store, Q[21])
    assert learn.attribution_gap() == float("inf")


def test_learn_settles_the_book_on_the_next_quarter_and_charges_costs():
    t = Q[20]
    store = PITStore()
    store.append(W.records, at=W.records[AVAILABLE_AT].min())
    learn = Learn()
    learn.resolve(store, t)
    assert learn.gross == pytest.approx([0.0])  # nothing held yet
    ret = W.records[(W.records["field"] == "return") & (W.records["period_end"] == Q[21])]
    loser = ret.sort_values("value")["issuer"].iloc[0]
    n = ret["issuer"].nunique()
    d = Decision(f"{t.date()}:{loser}", t, loser, "underweight", -1 / n, (), {}, 0.001)
    learn.record([d], [])
    learn.resolve(store, Q[21])
    r = ret.set_index("issuer")["value"]
    assert learn.gross[1] == pytest.approx(r.drop(loser).mean() - r.mean())
    assert learn.active_return_net() == pytest.approx(learn.gross[1] - 0.001)
    # The one position names no source: its whole return and cost are in one account.
    acc = learn.attribution()[UNATTRIBUTED]
    assert acc["gross"] == pytest.approx(learn.gross[1]) and acc["cost"] == pytest.approx(0.001)
    assert learn.gap < 1e-15


def test_control_arm_ignores_a_record_that_says_stop(tmp_path, monkeypatch):
    # A record of three losing blocks for every spec, from the first turn on.
    class Dead(dict):
        def __contains__(self, key):
            return True

        def __getitem__(self, key):
            return SpecRecord(key, (-1.0,) * SUSPEND_AFTER)

    monkeypatch.setattr(know, "spec_records", lambda store, t: Dead())
    on = run_seed(200, tmp_path / "on", n_quarters=80, rings=ALL)
    off = run_seed(200, tmp_path / "off", n_quarters=80, suspend=False, rings=ALL)
    assert on["passed"] == off["passed"] != []  # the same family result in both arms
    assert on["factor_suspended"] and on["scores"] == 0 and on["decisions"] == 0
    assert not off["factor_suspended"] and off["scores"] > 0 and off["decisions"] > 0
    assert all(r["suspended"] == [] for r in off["turn_log"])
