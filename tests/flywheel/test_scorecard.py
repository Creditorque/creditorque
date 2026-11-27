"""The PM scorecard (ADR-0044): known values, defining properties, and the run's own log."""

import numpy as np
import pytest

from flywheel.learn import PER_YEAR, scorecard
from flywheel.run import run_seed, scoreboard


def _turns(gross, cost=None, turnover=None):
    cost = cost or [0.0] * len(gross)
    turnover = turnover or [0.0] * len(gross)
    return [
        {"active_return": g, "cost": c, "turnover": w}
        for g, c, w in zip(gross, cost, turnover, strict=True)
    ]


def test_known_values():
    # Quarterly net returns 1%, -1%, 2%, 0%: mean 0.5%, sample deviation sqrt(1.6667e-4).
    card = scorecard(_turns([0.012, -0.008, 0.021, 0.0], [0.002, 0.002, 0.001, 0.0],
                            [0.05, 0.05, 0.025, 0.0]))  # fmt: skip
    assert card["active_return"] == pytest.approx(0.02)
    assert card["tracking_error"] == pytest.approx(
        2 * np.std([0.01, -0.01, 0.02, 0.0], ddof=1), abs=1e-6
    )
    assert card["information_ratio"] == pytest.approx(0.02 / card["tracking_error"], abs=1e-5)
    assert card["max_drawdown"] == pytest.approx(0.01)  # from 0.01 down to 0.00
    assert card["turnover"] == pytest.approx(0.125)  # 0.125 over one year of four turns
    assert card["cost_share"] == pytest.approx(0.005 / 0.025)


def test_a_book_that_never_moved_has_no_ratio():
    card = scorecard(_turns([0.0] * 8))
    assert card["information_ratio"] is None and card["cost_share"] is None
    assert (card["active_return"], card["tracking_error"], card["max_drawdown"]) == (0, 0, 0)


def test_float_noise_is_not_a_book():
    # A seed that holds nothing logs returns of size 1e-17, not exact zeros.
    card = scorecard(_turns([3e-17, -2e-17, 1e-17, 0.0]))
    assert card["information_ratio"] is None and card["cost_share"] is None


def test_cost_share_is_undefined_for_a_book_that_lost_before_costs():
    card = scorecard(_turns([-0.01, 0.004], [0.001, 0.001]))
    assert card["cost_share"] is None and card["active_return"] == pytest.approx(-0.016)


def test_drawdown_counts_a_fall_from_the_start():
    # The sum starts at zero: a book that only loses has a drawdown equal to its loss.
    assert scorecard(_turns([-0.01, -0.02]))["max_drawdown"] == pytest.approx(0.03)
    assert scorecard(_turns([0.01, 0.02]))["max_drawdown"] == 0


def test_defining_properties():
    rng = np.random.default_rng(100)
    gross = list(rng.normal(0.002, 0.01, 40))
    cost = list(rng.uniform(0, 0.001, 40))
    card = scorecard(_turns(gross, cost))
    # Twice the returns and costs: return, tracking error and drawdown double; ratios stay.
    twice = scorecard(_turns([2 * g for g in gross], [2 * c for c in cost]))
    for k in ("active_return", "tracking_error", "max_drawdown"):
        assert twice[k] == pytest.approx(2 * card[k], abs=2e-6)
    assert twice["information_ratio"] == pytest.approx(card["information_ratio"], abs=1e-5)
    assert twice["cost_share"] == pytest.approx(card["cost_share"], abs=1e-5)
    # The annual return is the total over the years the log covers.
    net = sum(gross) - sum(cost)
    assert card["active_return"] == pytest.approx(net / (40 / PER_YEAR), abs=1e-6)
    # Costs alone lower the return, and a path with costs never falls less.
    free = scorecard(_turns(gross))
    assert free["active_return"] > card["active_return"] and free["cost_share"] == 0
    assert free["max_drawdown"] <= card["max_drawdown"]
    # The order of the quarters changes the drawdown and nothing else.
    back = scorecard(_turns(gross[::-1], cost[::-1]))
    assert {k: v for k, v in back.items() if k != "max_drawdown"} == {
        k: v for k, v in card.items() if k != "max_drawdown"
    }


def test_one_turn_is_refused():
    with pytest.raises(ValueError, match="two turns"):
        scorecard(_turns([0.01]))


def test_scoreboard_skips_the_seeds_where_a_measure_is_undefined():
    runs = [{"scorecard": scorecard(_turns(g))} for g in ([0.0, 0.0], [0.01, 0.03], [0.02, 0.0])]
    board = scoreboard(runs)
    assert board["information_ratio"]["seeds"] == 2 and board["active_return"]["seeds"] == 3
    assert board["active_return"] == {"seeds": 3, "median": 0.04, "low": 0.0, "high": 0.08}
    # The median, not the mean: one large seed does not move it.
    wide = [{"scorecard": scorecard(_turns(g))} for g in ([0.01, 0.0], [0.02, 0.0], [0.3, 0.0])]
    assert scoreboard(wide)["active_return"]["median"] == pytest.approx(0.04)
    none = scoreboard(runs[:1])["information_ratio"]
    assert none == {"seeds": 0}


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    return run_seed(200, tmp_path_factory.mktemp("card"), n_quarters=80)


def test_the_runs_scorecard_agrees_with_its_summary(run):
    card, log = run["scorecard"], run["turn_log"]
    # The pairing: each turn's return is the book's over the quarter that ended, and the
    # turns' returns and costs sum to the run's own totals.
    assert sum(r["active_return"] for r in log) == pytest.approx(
        run["active_return_gross"], abs=1e-6
    )
    assert abs(log[0]["active_return"]) < 1e-12 and log[0]["cost"] > 0  # trades, then earns
    years = len(log) / PER_YEAR
    assert card["active_return"] * years == pytest.approx(run["active_return_net"], abs=1e-5)
    if card["cost_share"] is not None:
        assert card["cost_share"] == pytest.approx(
            run["cost"] / run["active_return_gross"], abs=1e-4
        )


def test_turnover_is_the_traded_weight_the_costs_were_charged_on(run):
    from flywheel.invest import COST, MAX_TURNOVER

    assert run["decisions"] > 0
    for r in run["turn_log"]:
        assert r["cost"] == pytest.approx(2 * COST * r["turnover"], abs=1e-12)
        assert r["turnover"] <= MAX_TURNOVER + 1e-12
        # Scaled means the book wanted to trade more than the limit and traded the limit.
        if r["turnover_scaled"]:
            assert r["turnover"] == pytest.approx(MAX_TURNOVER, abs=1e-9)
    assert any(r["turnover_scaled"] for r in run["turn_log"])
