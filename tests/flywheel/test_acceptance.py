"""The acceptance verdict of ADR-0034, ADR-0035, step 4e and ADR-0038 (flywheel.run.accept) on
hand-built run summaries."""

import json

import pytest
from scipy.special import expit

from flywheel.run import (
    ALL,
    CORE,
    EVENTS,
    INPUTS,
    NULL_TRUTH,
    PM,
    RINGS,
    STOP_TRUTH,
    THEME_LIMIT,
    factor_account,
    run_seed,
    teams_expected,
)
from flywheel.run import accept as _accept


def _team(hypotheses=2, registered=2, ended=2, closed=True) -> dict:
    return {"agents": [], "hypotheses": hypotheses, "registered": registered, "ended": ended,
            "closed": closed}  # fmt: skip


NAMES = ("signal-search", "event-impact-study", "skill-audit", "picked")
TEAMS4 = {k: _team() for k in NAMES}


def _run(
    factor: bool, noise: int, traces=(10, 10, 0), net=0.01, off=False,
    skills=("skill-shock",), paths=(5, 0), own=0.01, gap=0.0,
    spread=True, tone=True, masked=0.0, texts=100,
    events=None, answer=False, teams=TEAMS4, held=0.025, capped=True,
) -> dict:  # fmt: skip
    checked, found, early = traces
    if events is None:  # by default the true event hypothesis is approved where the factor is
        events = ("event-energy",) if factor else ()
    passed = [{"field": "net_leverage"}] * factor + [{"field": "field_01"}] * noise
    return {
        "factor_passed": factor, "noise_passed": noise, "passed": passed,
        "active_return_net": net, "factor_suspended": off,
        "trace_in_context": {"checked": checked, "found": found, "early": early},
        "skills_passed": list(skills),
        "insight_paths": {"insights": paths[0], "records": 2 * paths[0], "late": paths[1]},
        # The factor has an account only where it passed and opened a position.
        "attribution": {"change:net_leverage": {"net": own}} if factor else {},
        "attribution_gap": gap,
        "spread_passed": spread, "tone_passed": tone, "masked_tone_gap": masked, "texts": texts,
        "events_passed": list(events), "answers": {"q": {"approved": answer}}, "teams": teams,
        "turn_log": [{"theme_weight": 0.0, "theme_capped": False},
                     {"theme_weight": held, "theme_capped": capped}],
    }  # fmt: skip


STOPPED = [_run(True, 0, off=True)] * 20  # the cause stops and every seed suspends the factor


def accept(runs, null, stopped=STOPPED):
    return _accept(runs, null, stopped, ALL)


def test_passes_at_the_bar():
    # 13 factor passes, 1 decoy among 14 passes (7%), 2 of 20 no-cause seeds with a pass.
    runs = [_run(k < 13, int(k == 0)) for k in range(20)]
    null = [_run(False, int(k < 2)) for k in range(20)]
    out = accept(runs, null)
    assert out["passed"] and out["factor_passed"] == 13 and out["null_seeds_with_a_pass"] == 2
    assert out["decoy_share_of_passes"] == round(1 / 14, 4)


def test_each_condition_can_fail_alone():
    ok = [_run(True, 0)] * 20
    null = [_run(False, 0)] * 20
    assert not accept([_run(k < 12, 0) for k in range(20)], null)["passed"]  # 12 / 20
    # 20 factor passes and 3 decoys: 3 / 23 = 13% of passes.
    assert not accept([_run(True, int(k < 3)) for k in range(20)], null)["passed"]
    # Three no-cause seeds pass something; several passes in one seed count once.
    assert not accept(ok, [_run(False, 5 * int(k < 3)) for k in range(20)])["passed"]
    assert accept(ok, [_run(False, 5 * int(k < 2)) for k in range(20)])["passed"]
    assert not accept([_run(True, 0, (10, 9, 0))] * 20, null)["passed"]  # a trace missing
    assert not accept([_run(True, 0, (10, 10, 1))] * 20, null)["passed"]  # a trace early
    # Active return after costs above zero in 12 seeds only; exactly zero does not count.
    assert not accept([_run(True, 0, net=0.01 * (k < 12)) for k in range(20)], null)["passed"]
    assert accept([_run(True, 0, net=0.01 * (k < 13)) for k in range(20)], null)["passed"]


def test_decoys_are_a_share_of_passes_and_nothing_passed_is_zero():
    null = [_run(False, 0)] * 20
    runs = [_run(True, int(k < 2)) for k in range(20)]  # 2 decoys among 22 passes
    assert accept(runs, null)["conditions"]["decoys <= 10% of passes"]
    out = accept([_run(False, 0)] * 20, null)
    assert out["decoy_share_of_passes"] == 0.0 and not out["passed"]  # no factor found


def test_null_world_keeps_five_percent_annual_downgrades():
    assert NULL_TRUTH.b == 0.0 and NULL_TRUTH.shock_hazard == 0.0  # neither cause
    assert abs(1 - (1 - expit(NULL_TRUTH.a)) ** 4 - 0.05) < 1e-12
    # Where the leverage cause stops, the event cause goes on.
    assert STOP_TRUTH.stop_q is not None and STOP_TRUTH.shock_hazard > 0


def test_suspension_bars_false_stops_at_most_2_and_real_stops_at_least_13():
    null = [_run(False, 0)] * 20
    world = lambda k: [_run(True, 0, off=i < k) for i in range(20)]  # noqa: E731
    assert accept(world(2), null)["passed"] and not accept(world(3), null)["passed"]
    assert accept(world(0), null, world(13))["passed"]
    out = accept(world(0), null, world(12))
    assert not out["passed"] and out["cause_stops_seeds_with_factor_suspended"] == 12
    assert STOP_TRUTH.stop_q == 68 and STOP_TRUTH.b == 6.0


def test_the_pm_skill_conditions_count_the_true_skill_and_the_decoy_skill():
    null = [_run(False, 0, skills=())] * 20
    name = "PM's true skill approved in >= 13 / 20, decoy skill in <= 2"
    both = ("skill-shock", "skill-shock-decoy")
    # At the bar: the true skill in 13 seeds, the decoy skill in 2 of them.
    at_bar = [
        _run(True, 0, skills=both if k < 2 else ("skill-shock",) if k < 13 else ())
        for k in range(20)
    ]
    out = accept(at_bar, null)
    assert out["passed"] and out["seeds_with_true_skill_approved"] == 13
    assert out["seeds_with_decoy_skill_approved"] == 2
    twelve = [_run(True, 0, skills=("skill-shock",) if k < 12 else ()) for k in range(20)]
    assert not accept(twelve, null)["conditions"][name]
    three = [_run(True, 0, skills=both if k < 3 else ("skill-shock",)) for k in range(20)]
    assert not accept(three, null)["conditions"][name]
    # A skill approved where nothing is true is reported, not part of the condition.
    assert accept(at_bar, [_run(False, 0)] * 20)["null_seeds_with_a_skill_approved"] == 20


def test_one_late_record_on_any_path_fails_and_so_does_a_run_that_fired_nothing():
    null = [_run(False, 0, skills=())] * 20
    ok = [_run(True, 0)] * 20
    assert accept(ok, null)["conditions"]["no insight reads ahead"]
    late = [_run(True, 0, paths=(5, int(k == 7))) for k in range(20)]
    out = accept(late, null)
    assert not out["conditions"]["no insight reads ahead"] and not out["passed"]
    assert out["insights"] == {"fired": 100, "late_records": 1}
    silent = [_run(True, 0, paths=(0, 0))] * 20  # nothing fired: nothing was checked
    assert not accept(silent, null)["conditions"]["no insight reads ahead"]


def test_the_factors_own_account_is_counted_apart_from_the_book():
    null = [_run(False, 0, skills=())] * 20
    name = "factor's own account after costs > 0 in >= 13 / 20"
    # The book is above zero in every seed, the factor's own account in 12: a skill carried it.
    carried = [_run(True, 0, own=0.01 if k < 12 else -0.01) for k in range(20)]
    out = accept(carried, null)
    assert out["conditions"]["active return after costs > 0 in >= 13 / 20"]
    assert not out["conditions"][name] and out["seeds_with_factor_account_positive"] == 12
    assert accept([_run(True, 0, own=0.01 * (k < 13)) for k in range(20)], null)["conditions"][name]
    # A seed that did not find the factor has no such account and does not count.
    assert accept([_run(k < 13, 0) for k in range(20)], null)["conditions"][name]
    assert not accept([_run(k < 12, 0) for k in range(20)], null)["conditions"][name]
    # Both transforms of the factor count as the factor; a skill's or a decoy's account does not.
    two = {"change:net_leverage": {"net": -0.01}, "level:net_leverage": {"net": 0.03},
           "skill-shock": {"net": 0.5}, "change:field_01": {"net": 0.5}}  # fmt: skip
    assert factor_account(_run(True, 0) | {"attribution": two}) == pytest.approx(0.02)
    assert factor_account(_run(False, 0)) is None


def test_accounts_that_do_not_sum_to_the_book_fail_in_any_of_the_three_worlds():
    null = [_run(False, 0, skills=())] * 20
    ok = [_run(True, 0)] * 20
    name = "accounts sum to the book, every seed"
    assert accept(ok, null)["conditions"][name]
    off = [_run(True, 0, gap=1e-6 * (k == 3)) for k in range(20)]
    assert not accept(off, null)["conditions"][name]
    assert not accept(ok, [_run(False, 0, skills=(), gap=1e-6)] * 20)["conditions"][name]
    assert not accept(ok, null, [_run(True, 0, off=True, gap=1e-6)] * 20)["conditions"][name]
    assert accept(ok, null)["largest_attribution_gap"] == 0.0


def test_the_verdict_and_a_run_summary_are_plain_json(tmp_path):
    out = run_seed(200, tmp_path, n_quarters=80, rings=ALL)
    assert out["attribution"] and out["attribution_gap"] <= 1e-12
    net = sum(a["net"] for a in out["attribution"].values())
    assert net == pytest.approx(out["active_return_net"], abs=1e-5)  # each rounded to 6 places
    json.dumps(accept([out] * 20, [out] * 20, [out] * 20))  # no numpy scalar in the verdict


def test_the_forges_inputs_each_need_13_seeds_and_the_same_tone_when_masked():
    null = [_run(False, 0)] * 20
    key = next(k for k in accept([_run(True, 0)] * 20, null)["conditions"] if "masked" in k)

    def cond(runs):
        out = accept(runs, null)
        others = [v for k, v in out["conditions"].items() if k != key]
        assert all(others)  # only this condition is under test
        return out["conditions"][key], out

    ok, out = cond([_run(True, 0, spread=k < 13, tone=k >= 7) for k in range(20)])
    assert ok and out["seeds_with_spread_recipe_approved"] == 13
    assert out["seeds_with_tone_recipe_approved"] == 13 and out["texts_read"] == 2000
    assert not cond([_run(True, 0, spread=k < 12) for k in range(20)])[0]  # the spread alone
    assert not cond([_run(True, 0, tone=k < 12) for k in range(20)])[0]  # the tone alone
    # One text in one seed whose tone moves when its name and date are masked.
    bad, out = cond([_run(True, 0, masked=0.25 * (k == 7)) for k in range(20)])
    assert not bad and out["largest_masked_tone_gap"] == 0.25
    assert not cond([_run(True, 0, texts=0)] * 20)[0]  # nothing read is not a pass


def test_four_teams_must_be_complete_and_the_true_event_hypothesis_needs_13_seeds():
    null = [_run(False, 0, events=())] * 20
    key = next(k for k in accept([_run(True, 0)] * 20, null)["conditions"] if "four teams" in k)

    def cond(runs, null=null, stopped=STOPPED):
        out = accept(runs, null, stopped)
        assert all(v for k, v in out["conditions"].items() if k != key)
        return out["conditions"][key], out

    ev = ("event-energy",)
    ok, out = cond([_run(True, 0, events=ev * (k < 13)) for k in range(20)])
    assert ok and out["seeds_with_true_event_hypothesis_approved"] == 13
    assert out["runs_with_four_complete_teams"] == 60
    assert not cond([_run(True, 0, events=ev * (k < 12)) for k in range(20)])[0]
    # The hypothesis on the decoy theme: 2 seeds are allowed, 3 are not.
    both = ("event-energy", "event-trade")
    assert cond([_run(True, 0, events=both if k < 2 else ev) for k in range(20)])[0]
    bad, out = cond([_run(True, 0, events=both if k < 3 else ev) for k in range(20)])
    assert not bad and out["seeds_with_decoy_event_hypothesis_approved"] == 3
    # No cause: a hypothesis or an answer approved in 3 seeds fails, each counted per seed.
    n3 = [_run(False, 0, events=ev * (k == 0), answer=k in (1, 2)) for k in range(20)]
    bad, out = cond([_run(True, 0)] * 20, null=n3)
    assert not bad and out["null_seeds_with_an_event_hypothesis_or_answer_approved"] == 3
    # One run, in any of the three worlds, with a team missing or a trial not ended.
    three = {k: v for k, v in TEAMS4.items() if k != "picked"}
    open_ = TEAMS4 | {"skill-audit": _team(closed=False)}
    lost = TEAMS4 | {"signal-search": _team(registered=1, ended=1)}
    hung = TEAMS4 | {"event-impact-study": _team(ended=1)}
    empty = TEAMS4 | {"picked": _team(0, 0, 0)}
    for teams in (three, open_, lost, hung, empty):
        one = [_run(True, 0, off=True, teams=teams if k == 5 else TEAMS4) for k in range(20)]
        assert not cond([_run(True, 0)] * 20, stopped=one)[0]
        assert not cond([_run(True, 0, teams=teams if k == 5 else TEAMS4) for k in range(20)])[0]


def test_condition_14_the_theme_cap_is_never_breached_and_binds_somewhere():
    ok = [_run(True, 0)] * 20
    null = [_run(False, 0, capped=False)] * 20
    out = accept(ok, null)
    assert out["passed"] and out["largest_theme_weight"] == 0.025
    assert out["seeds_where_the_theme_cap_bound"] == 20
    key = "no theme above 2.5% of the book at any turn, and the cap bound"
    assert out["conditions"][key]
    # One turn of one run above the cap fails it, in any of the three worlds.
    over = _run(True, 0, held=0.0251)
    assert not accept([over, *ok[1:]], null)["conditions"][key]
    assert not accept(ok, [_run(False, 0, held=0.03), *null[1:]])["conditions"][key]
    assert not accept(ok, null, [_run(True, 0, off=True, held=0.03)] * 20)["conditions"][key]
    # A cap that never bound in the world shows nothing.
    assert not accept([_run(True, 0, capped=False)] * 20, null)["conditions"][key]
    assert accept([_run(True, 0, capped=k == 0) for k in range(20)], null)["conditions"][key]


# A word that names each condition, in the order ``accept`` writes them (ADR-0043).
WORDS = {
    "factor >=": "factor", "decoys": "decoys", "b = 0 seeds with a pass": "null",
    "traces": "traces", "active return": "net", "factor suspended in <=": "kept",
    "cause stops": "stopped", "PM's true skill": "skills", "no insight": "insights",
    "factor's own": "own", "accounts sum": "accounts", "spread and tone": "inputs",
    "four teams": "four-teams", "every team's trials": "teams",
    "true event hypothesis in": "events",
    "b = 0 seeds with an event": "null-events", "no theme above": "cap",
}  # fmt: skip
CORE9 = ["factor", "decoys", "null", "traces", "net", "kept", "stopped", "accounts", "teams"]
SIGNAL_TEAM = {"signal-search": _team()}


def _names(verdict: dict) -> list[str]:
    hits = [[w for k, w in WORDS.items() if c.startswith(k)] for c in verdict["conditions"]]
    assert all(len(h) == 1 for h in hits), verdict["conditions"]
    return [h[0] for h in hits]


def _core(*args, **kw) -> dict:
    """A run summary of the core: one team, no ring."""
    return _run(*args, teams=SIGNAL_TEAM, **kw) | {"rings": []}


def _verdict(*rings, runs=None, null=None, stopped=None, teams=None) -> dict:
    """The verdict for ``rings`` on run summaries that pass everything, unless given."""
    want = teams_expected(rings) if teams is None else teams
    mk = lambda f, **kw: [_run(f, 0, teams={k: _team() for k in want}, **kw)] * 20  # noqa: E731
    named = lambda rs: [r | {"rings": sorted(rings)} for r in rs]  # noqa: E731
    return _accept(named(runs or mk(True)), named(null or mk(False)),
                   named(stopped or mk(True, off=True)), frozenset(rings))  # fmt: skip


def test_the_core_has_nine_conditions_and_each_ring_adds_its_own():
    # The verdict is over the conditions of the rings that ran, in the order they were added;
    # with every ring it is the fourteen of system v1.10.0, in their order.
    assert _names(_verdict()) == CORE9 and _verdict()["passed"] and _verdict()["rings"] == []
    every = _names(_verdict(*RINGS))
    assert every == ["factor", "decoys", "null", "traces", "net", "kept", "stopped", "skills",
                     "insights", "own", "accounts", "inputs", "four-teams", "cap"]  # fmt: skip
    added = lambda *rings: [c for c in _names(_verdict(*rings)) if c not in CORE9]  # noqa: E731
    assert added(THEME_LIMIT) == ["cap"]
    # Any ring that adds a source to the book brings the factor's own account (ADR-0039).
    assert added(INPUTS) == ["own", "inputs"]
    assert added(PM) == ["skills", "insights", "own", "null-events"]
    assert added(EVENTS) == ["insights", "own", "events", "null-events"]
    # Together the two make the four teams, and condition 13 as it was written.
    assert added(PM, EVENTS) == ["skills", "insights", "own", "four-teams"]
    assert "teams" not in _names(_verdict(PM, EVENTS))
    alone = ((INPUTS,), (PM,), (EVENTS,), (THEME_LIMIT,), (PM, EVENTS))
    assert all(_verdict(*r)["passed"] for r in alone)


def test_a_ring_that_did_not_run_cannot_fail_the_core_and_one_that_ran_can():
    null = [_core(False, 0)] * 20
    stopped = [_core(True, 0, off=True)] * 20
    bad = [_core(True, 0, skills=(), held=0.03, own=-0.01)] * 20
    assert _accept(bad, null, stopped)["passed"]
    # A core condition fails whatever ran.
    assert not _accept([_core(k < 12, 0) for k in range(20)], null, stopped)["passed"]
    # The same faults, where the ring that checks them ran.
    for ring, fault in ((PM, {"skills": ()}), (THEME_LIMIT, {"held": 0.03}),
                        (INPUTS, {"own": -0.01}), (INPUTS, {"tone": False})):  # fmt: skip
        want = {k: _team() for k in teams_expected({ring})}
        runs = [_run(True, 0, teams=want, **fault)] * 20
        assert not _verdict(ring, runs=runs)["passed"], (ring, fault)


def test_one_ring_of_the_two_still_checks_its_teams_and_its_approvals():
    # Condition 13 needs both rings. With one, a decoy event rule approved everywhere, an
    # answer approved where there is no cause, or a trial left open must still fail.
    ev = {k: _team() for k in teams_expected({EVENTS})}
    decoy = [_run(True, 0, teams=ev, events=("event-energy", "event-trade"))] * 20
    assert not _verdict(EVENTS, runs=decoy)["conditions"][_key(_verdict(EVENTS), "events")]
    none = [_run(True, 0, teams=ev, events=())] * 20
    assert not _verdict(EVENTS, runs=none)["passed"]
    pm = {k: _team() for k in teams_expected({PM})}
    yes = [_run(False, 0, teams=pm, answer=True)] * 20
    out = _verdict(PM, null=yes)
    assert not out["conditions"][_key(out, "null-events")] and not out["passed"]
    # The core's own count: a trial registered and never ended, or a team that should not be.
    open_ = [_run(True, 0, teams={"signal-search": _team(ended=1)})] * 20
    assert not _verdict(runs=open_)["conditions"][_key(_verdict(), "teams")]
    assert not _verdict(teams=NAMES)["passed"]  # four teams judged in a run of the core


def _key(verdict: dict, word: str) -> str:
    return next(c for c, w in zip(verdict["conditions"], _names(verdict), strict=True) if w == word)


def test_the_verdict_refuses_runs_of_other_rings_than_it_is_asked_about():
    ok = [_core(True, 0)] * 20
    with pytest.raises(ValueError, match="the runs ran the rings"):
        _accept(ok, ok, ok, ALL)
    full = [_run(True, 0) | {"rings": sorted(ALL)}] * 20
    with pytest.raises(ValueError, match="the runs ran the rings"):
        _accept(full, full, full)  # the default is the core: six conditions would be dropped
    assert _accept(full, [_run(False, 0)] * 20, STOPPED, ALL)["passed"]
    # A summary written before the rings existed names none: it ran them all, and is refused
    # for anything less.
    old = [_run(True, 0)] * 20
    assert "rings" not in old[0] and _accept(old, [_run(False, 0)] * 20, STOPPED, ALL)["passed"]
    for asked in (CORE, frozenset({PM, EVENTS})):
        with pytest.raises(ValueError, match="the runs ran the rings"):
            _accept(old, old, old, asked)
