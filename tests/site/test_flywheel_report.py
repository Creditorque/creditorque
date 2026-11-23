"""The flywheel summary the site shows: per-seed flags and medians by hand, and the verdict
carried over as the run wrote it."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import pytest  # noqa: E402
from flywheel_report import summarize  # noqa: E402

from flywheel import signals as forge  # noqa: E402

LEVERAGE = forge.recipe_id(
    {"field": "net_leverage", "transform": "change", "target": "downgrade_4q", "horizon_q": 4}
)


def _run(
    seed, net, gross, cost, suspended_at=None, passed=("f",), noise=0, early=0,
    skills=("skill-shock",), late=0,
):  # fmt: skip
    # The book's return split between the factor (when it passed) and the true skill.
    owners = ["change:net_leverage"] * bool(passed) + [s for s in skills if s == "skill-shock"]
    share = {k: {"gross": gross / len(owners), "cost": cost / len(owners),
                 "net": net / len(owners)} for k in owners}  # fmt: skip
    log = [
        {"suspended": [LEVERAGE] if k == suspended_at else [],
         # ADR-0042: the limit scales a target at turn 0 of every run with a return; the
         # book of seed 2 where the cause stops is above the cap at one turn, not the last.
         "theme_capped": k == 0 and bool(gross or net),
         "theme_weight": 0.03 if (seed, net, k) == (2, -0.02, 1) else 0.02,
         # every approved skill holds, except that seed 1 loses the true skill at its last turn
         "skills_approved": [s for s in skills if (seed, k, s) != (1, 3, "skill-shock")]}
        for k in range(4)
    ]  # fmt: skip
    true_event = "skill-shock" in skills and (seed, net, bool(passed)) != (1, 0, True)
    decoy_event = (seed, net) == (1, 0.01)
    return {
        "seed": seed, "turns": 4, "specs_judged": 22,
        "passed": [{"field": "net_leverage", "transform": "change"} for _ in passed],
        # The spread recipe is approved in seeds 0 and 2, the tone recipe in seeds 0 and 1.
        "spread_passed": seed != 1, "tone_passed": seed != 2,
        "factor_passed": bool(passed), "factor_suspended": suspended_at is not None,
        "noise_passed": noise, "decisions": 10, "cost": cost,
        "active_return_gross": gross, "active_return_net": net, "turn_log": log,
        "trace_in_context": {"checked": 5, "found": 5, "early": early},
        "skills": {"skill-shock": {}, "skill-shock-decoy": {}},
        "skills_passed": list(skills),
        "skill_records": {"skill-shock": {"insights": 10, "hits": 4}},
        "insight_paths": {"insights": 6, "records": 12, "late": late},
        "views": {"v1": 1, "v2": 0, "v3": 0},
        "attribution": share, "attribution_gap": 1e-6 if (seed, net) == (2, -0.02) else 0.0,
        # ADR-0041: four complete teams, except that seed 2 lacks the picked one where
        # nothing was traded (net 0: its no-cause world); the true event hypothesis is
        # approved where the true skill is, the question answered yes in seed 0 only.
        "teams": {k: {"agents": ["evaluator", "reporter"], "hypotheses": 2, "registered": 2,
                      "ended": 2, "closed": True}
                  for k in ("signal-search", "skill-audit", "event-impact-study", "picked")
                  if (seed, net, k) != (2, 0, "picked")},
        "events": {"event-energy": {}, "event-trade": {}},
        # The decoy passes only in the stopped world of seed 1 (net 0.01); the true one where
        # the true skill does, except in seed 1's no-cause world (net 0, factor passed).
        "events_passed": ["event-energy"] * (true_event) + ["event-trade"] * decoy_event,
        "answers": {"q": {"question": "Does it?", "approved": seed == 0 or net == -0.02}},
    }  # fmt: skip


def test_summary_by_hand():
    runs = {
        "world": [_run(0, 0.02, 0.03, 0.01),
                  _run(1, -0.01, 0.01, 0.02, suspended_at=2, noise=1,
                       skills=("skill-shock", "skill-shock-decoy"), late=1),
                  _run(2, 0.04, 0.06, 0.02, early=1, skills=())],
        "b0": [_run(0, 0, 0, 0, passed=()), _run(1, 0, 0, 0), _run(2, 0, 0, 0, passed=())],
        "stopped": [_run(0, -0.03, 0, 0, suspended_at=1), _run(1, 0.01, 0, 0),
                    _run(2, -0.02, 0, 0, suspended_at=3)],
    }  # fmt: skip
    verdict = {"passed": False, "conditions": {"a": True}}
    out = summarize(verdict, runs, "abc1234")
    assert out["acceptance"] is verdict and out["commit"] == "abc1234"
    assert (out["turns"], out["specs_per_family"], out["decisions"]) == (4, 22, 30)
    assert out["median_net"] == 0.02 and out["median_gross"] == 0.03
    assert out["median_net_cause_stops"] == -0.02
    assert out["cost_share_of_gross"] == pytest.approx(0.5)
    s0, s1, s2 = out["seeds"]
    # ADR-0041. Seed 2's no-cause world lacks a team; its world did not approve the event.
    # Seed 1 is complete and approved the event; seed 2 is neither.
    assert [x["teams_complete"] for x in out["seeds"]] == [True, True, False]
    assert [x["event_found"] for x in out["seeds"]] == [True, True, False]
    assert [x["studio_ok"] for x in out["seeds"]] == [True, True, False]
    assert all(x["no_decoy_event"] for x in out["seeds"])  # the world's own runs only
    assert out["events"]["event-energy"] == {
        "approved": 2, "approved_cause_stops": 3, "approved_no_cause": 2
    }  # fmt: skip
    assert out["events"]["event-trade"] == {
        "approved": 0, "approved_cause_stops": 1, "approved_no_cause": 0
    }  # fmt: skip
    assert out["answers"]["q"] == {
        "question": "Does it?", "yes": 1, "yes_cause_stops": 2, "yes_no_cause": 1
    }  # fmt: skip
    assert out["teams"]["picked"] == {"agents": ["evaluator", "reporter"], "trials": 2}
    wanted = ("factor_found", "no_decoy", "null_clean", "traces_on_time", "net_positive",
              "kept", "stopped")  # fmt: skip
    assert [s0[k] for k in wanted] == [True] * 7
    assert [s1[k] for k in wanted] == [True, False, False, True, False, False, False]
    assert s2["traces_on_time"] is False
    assert (s0["false_stop_turn"], s0["stop_turn"]) == (None, 1)
    assert (s1["false_stop_turn"], s1["stop_turn"]) == (2, None)
    assert s2["stop_turn"] == 3
    assert out["earliest_stop"] == 2
    # The PM's skills: approved per seed, graded insights summed, views summed.
    skill = ("true_skill", "no_decoy_skill", "no_look_ahead")
    assert [s0[k] for k in skill] == [True, True, True]
    assert [s1[k] for k in skill] == [True, False, False]
    assert [s2[k] for k in skill] == [False, True, True]
    assert out["skills"]["skill-shock"] == {
        "approved": 2, "withdrawn": 1, "insights": 30, "hits": 12
    }  # fmt: skip
    assert out["skills"]["skill-shock-decoy"] == {
        "approved": 1, "withdrawn": 0, "insights": 0, "hits": 0
    }  # fmt: skip
    assert out["views"] == {"graded": 9, "hits": 3}
    # Accounts: the factor has one in all three seeds, the true skill in seeds 0 and 1; seed 2
    # is the factor's alone.
    lev, sk = out["accounts"]["change:net_leverage"], out["accounts"]["skill-shock"]
    assert (lev["seeds"], lev["positive"], sk["seeds"], sk["positive"]) == (3, 2, 2, 1)
    assert lev["median_net"] == pytest.approx(0.01) and lev["gross"] == pytest.approx(0.08)
    assert lev["cost"] + sk["cost"] == pytest.approx(0.05)  # every cost is in an account
    assert [s["factor_account"] for s in (s0, s1, s2)] == pytest.approx([0.01, -0.005, 0.04])
    assert [s["own_positive"] for s in (s0, s1, s2)] == [True, False, True]
    # Seed 2's accounts are off in the world whose cause stops: that seed's flag fails.
    assert [s["accounts_sum"] for s in (s0, s1, s2)] == [True, True, False]
    # ADR-0042: seed 2 breaches the cap where its cause stops. The limit scaled a target in
    # one turn of four in every run of the world and of the stopped world.
    assert [s["cap_ok"] for s in (s0, s1, s2)] == [True, True, False]
    assert [s["cap_bound"] for s in (s0, s1, s2)] == [True, True, True]
    assert [s["theme_weight"] for s in (s0, s1, s2)] == [0.02, 0.02, 0.03]
    assert (out["theme_cap"], out["capped_turns"]) == (0.025, 0.25)
    assert out["capped_turns_cause_stops"] == 0.25
    # A run whose limit never scaled anything is inside the cap and did not bind.
    idle = summarize(verdict, {k: [_run(3, 0, 0, 0)] for k in runs}, "c")["seeds"][0]
    assert idle["cap_ok"] is True and idle["cap_bound"] is False
    # Nothing to check is not a pass: no factor found, or no decision resolved.
    quiet = _run(3, 0, 0, 0, passed=()) | {
        "trace_in_context": {"checked": 0, "found": 0, "early": 0},
        "insight_paths": {"insights": 0, "records": 0, "late": 0},
    }
    row = summarize(verdict, {k: [quiet] for k in runs}, "c")["seeds"][0]
    assert row["kept"] is None and row["traces_on_time"] is None and row["no_decoy"] is True
    assert row["no_look_ahead"] is None and row["factor_account"] is None
    assert row["own_positive"] is None
    # ADR-0040: both new inputs approved in seed 0 only; the factor approved in all three,
    # withdrawn in seed 1 of the world and in seeds 0 and 2 where the cause stops.
    assert [s["inputs_found"] for s in (s0, s1, s2)] == [True, False, False]
    assert [s["spread_found"] for s in (s0, s1, s2)] == [True, False, True]
    assert out["gross"] == pytest.approx(0.10)
    assert out["recipes"] == {
        "change:net_leverage": {
            "approved": 3,
            "withdrawn": 1,
            "withdrawn_cause_stops": 2,
            "approved_cause_stops": 3,
        }
    }


def test_committed_summary_matches_its_own_verdict():
    """The committed file's per-seed flags add up to the counts in the verdict it carries."""
    import json

    d = json.loads(
        (Path(__file__).resolve().parents[2] / "reports/flywheel/summary.json").read_text()
    )
    a, seeds = d["acceptance"], d["seeds"]
    count = lambda k: sum(s[k] is True for s in seeds)  # noqa: E731
    assert len(seeds) == a["seeds"]
    assert count("factor_found") == a["factor_passed"]
    assert a["seeds"] - count("null_clean") == a["null_seeds_with_a_pass"]
    assert count("net_positive") == a["seeds_with_positive_active_return"]
    assert sum(s["kept"] is False for s in seeds) == a["seeds_with_factor_suspended"]
    assert count("stopped") == a["cause_stops_seeds_with_factor_suspended"]
    assert count("true_skill") == a["seeds_with_true_skill_approved"]
    assert sum(s["no_decoy_skill"] is False for s in seeds) == a["seeds_with_decoy_skill_approved"]
    assert d["skills"]["skill-shock"]["approved"] == a["seeds_with_true_skill_approved"]
    assert count("spread_found") == a["seeds_with_spread_recipe_approved"]
    assert count("tone_found") == a["seeds_with_tone_recipe_approved"]
    assert d["recipes"]["change:spread"]["approved"] == a["seeds_with_spread_recipe_approved"]
    assert d["recipes"]["change:net_leverage"]["approved"] == a["factor_passed"]
    assert (
        d["recipes"]["change:net_leverage"]["withdrawn_cause_stops"]
        == a["cause_stops_seeds_with_factor_suspended"]
    )
    assert max(s["theme_weight"] for s in seeds) == a["largest_theme_weight"]
    assert count("cap_bound") == a["seeds_where_the_theme_cap_bound"]
    assert count("cap_ok") == a["seeds"] and max(s["theme_weight"] for s in seeds) <= 0.025 + 1e-12
    late = sum(s["no_look_ahead"] is False for s in seeds)
    assert (late == 0) == (a["insights"]["late_records"] == 0)
