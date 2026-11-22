"""The flywheel summary the site shows: per-seed flags and medians by hand, and the verdict
carried over as the run wrote it."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import pytest  # noqa: E402
from flywheel_report import summarize  # noqa: E402


def _run(seed, net, gross, cost, suspended_at=None, passed=("f",), noise=0, early=0):
    log = [{"suspended": ["x"] if k == suspended_at else []} for k in range(4)]
    return {
        "seed": seed, "turns": 4, "specs_judged": 22, "passed": list(passed),
        "factor_passed": bool(passed), "factor_suspended": suspended_at is not None,
        "noise_passed": noise, "decisions": 10, "cost": cost,
        "active_return_gross": gross, "active_return_net": net, "turn_log": log,
        "trace_in_context": {"checked": 5, "found": 5, "early": early},
    }  # fmt: skip


def test_summary_by_hand():
    runs = {
        "world": [_run(0, 0.02, 0.03, 0.01), _run(1, -0.01, 0.01, 0.02, suspended_at=2, noise=1),
                  _run(2, 0.04, 0.06, 0.02, early=1)],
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
    wanted = ("factor_found", "no_decoy", "null_clean", "traces_on_time", "net_positive",
              "kept", "stopped")  # fmt: skip
    assert [s0[k] for k in wanted] == [True] * 7
    assert [s1[k] for k in wanted] == [True, False, False, True, False, False, False]
    assert s2["traces_on_time"] is False
    assert (s0["false_stop_turn"], s0["stop_turn"]) == (None, 1)
    assert (s1["false_stop_turn"], s1["stop_turn"]) == (2, None)
    assert s2["stop_turn"] == 3
    assert out["earliest_stop"] == 2
    # Nothing to check is not a pass: no factor found, or no decision resolved.
    quiet = _run(3, 0, 0, 0, passed=()) | {
        "trace_in_context": {"checked": 0, "found": 0, "early": 0}
    }
    row = summarize(verdict, {k: [quiet] for k in runs}, "c")["seeds"][0]
    assert row["kept"] is None and row["traces_on_time"] is None and row["no_decoy"] is True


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
