"""The acceptance verdict of ADR-0029 (flywheel.run.accept) on hand-built run summaries."""

from scipy.special import expit

from flywheel.run import NULL_TRUTH, accept


def _run(factor: bool, noise: int, traces=(10, 10, 0)) -> dict:
    checked, found, early = traces
    passed = [{"field": "net_leverage"}] * factor + [{"field": "field_01"}] * noise
    return {
        "factor_passed": factor, "noise_passed": noise, "passed": passed, "specs_judged": 22,
        "trace_in_context": {"checked": checked, "found": found, "early": early},
    }  # fmt: skip


def test_passes_at_the_bar():
    runs = [_run(k < 13, 0) for k in range(20)]
    assert accept(runs, [_run(False, 0)] * 20)["passed"]


def test_each_condition_can_fail_alone():
    ok = [_run(True, 0)] * 20
    null = [_run(False, 0)] * 20
    assert not accept([_run(k < 12, 0) for k in range(20)], null)["passed"]  # 12 / 20
    assert not accept([_run(True, 2)] * 20, null)["passed"]  # noise 2 / 20 = 10%
    assert not accept(ok, [_run(False, 2)] * 20)["passed"]  # b = 0 world 2 / 22 = 9%
    assert not accept([_run(True, 0, (10, 9, 0))] * 20, null)["passed"]  # a trace missing
    assert not accept([_run(True, 0, (10, 10, 1))] * 20, null)["passed"]  # a trace early


def test_null_world_keeps_five_percent_annual_downgrades():
    assert NULL_TRUTH.b == 0.0
    assert abs(1 - (1 - expit(NULL_TRUTH.a)) ** 4 - 0.05) < 1e-12
