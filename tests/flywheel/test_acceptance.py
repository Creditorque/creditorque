"""The acceptance verdict of ADR-0034, ADR-0035 and step 4e (flywheel.run.accept) on hand-built
run summaries."""

from scipy.special import expit

from flywheel.run import NULL_TRUTH, STOP_TRUTH
from flywheel.run import accept as _accept


def _run(factor: bool, noise: int, traces=(10, 10, 0), net=0.01, off=False) -> dict:
    checked, found, early = traces
    passed = [{"field": "net_leverage"}] * factor + [{"field": "field_01"}] * noise
    return {
        "factor_passed": factor, "noise_passed": noise, "passed": passed,
        "active_return_net": net, "factor_suspended": off,
        "trace_in_context": {"checked": checked, "found": found, "early": early},
    }  # fmt: skip


STOPPED = [_run(True, 0, off=True)] * 20  # the cause stops and every seed suspends the factor


def accept(runs, null, stopped=STOPPED):
    return _accept(runs, null, stopped)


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
    assert NULL_TRUTH.b == 0.0
    assert abs(1 - (1 - expit(NULL_TRUTH.a)) ** 4 - 0.05) < 1e-12


def test_suspension_bars_false_stops_at_most_2_and_real_stops_at_least_13():
    null = [_run(False, 0)] * 20
    world = lambda k: [_run(True, 0, off=i < k) for i in range(20)]  # noqa: E731
    assert accept(world(2), null)["passed"] and not accept(world(3), null)["passed"]
    assert accept(world(0), null, world(13))["passed"]
    out = accept(world(0), null, world(12))
    assert not out["passed"] and out["cause_stops_seeds_with_factor_suspended"] == 12
    assert STOP_TRUTH.stop_q == 68 and STOP_TRUTH.b == 6.0
