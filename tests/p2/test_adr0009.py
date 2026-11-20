"""ADR-0009: statistics that selective completion and family splitting cannot move."""

import numpy as np
import pandas as pd
import pytest

from p2_research_validation import demo
from p2_research_validation import stats as st
from p2_research_validation import synthetic as sy
from p2_research_validation.evaluate import evaluate_strategy
from p2_research_validation.ledger import Ledger
from p2_research_validation.verdict import DSR_PASS


def test_completing_only_near_copies_of_the_best_cannot_shrink_v():
    # Item 1: 200 noise trials registered; only the best and 4 near-copies are completed.
    rng = np.random.default_rng(0)
    m = rng.standard_normal((200, 60))
    best = m[np.argmax([st.sharpe(r) for r in m])]
    copies = [best + 0.05 * rng.standard_normal(60) for _ in range(4)]
    fam = [st.sharpe(r) for r in (best, *copies)]
    t = st.sharpe_test(best, 200, fam)
    assert t.var_sr_source == "null floor"
    assert t.var_sr == pytest.approx(1 / (t.t_eff - 1))
    # The honest answer: as if every trial were noise. Without the floor DSR was ~0.97-1.00.
    assert t.dsr == pytest.approx(st.sharpe_test(best, 200).dsr) and t.dsr < DSR_PASS


def test_family_spread_above_the_floor_is_kept():
    rng = np.random.default_rng(1)
    fam = list(rng.normal(0, 0.5, 8))  # far wider than 1/(T-1)
    t = st.sharpe_test(rng.standard_normal(120), 8, fam)
    assert t.var_sr_source == "family" and t.var_sr == pytest.approx(np.var(fam, ddof=1))


@pytest.fixture(scope="module")
def panel():
    return sy.make_panel(n_issuers=200, n_months=240, seed=0)  # passes at N = 1


@pytest.fixture(scope="module")
def good(panel):
    return demo._strategy(panel, demo._observed_quality(panel), panel.universe)


def test_open_family_is_capped_and_passes_once_closed(good, panel, tmp_path):
    # Item 3. The same inputs are judged again after closing: the stored hash matches.
    led = Ledger(tmp_path)
    led.register("f", "p1", "observed quality", trial_id="t")
    open_ev = evaluate_strategy(good, "t", led, panel.universe)
    assert open_ev.verdict.verdict == "INCONCLUSIVE" and open_ev.metrics["provisional"]
    assert any("is open" in r for r in open_ev.verdict.reasons)
    led.close_family("f")
    closed_ev = evaluate_strategy(good, "t", led, panel.universe)
    assert closed_ev.metrics["dsr"] >= DSR_PASS
    assert closed_ev.verdict.verdict == "PASS"


def test_splitting_trials_into_families_does_not_lower_n(good, panel, tmp_path):
    # Item 2: the same strategy with 300 other one-trial families in the project.
    led = Ledger(tmp_path)
    idx = good.returns.index
    rng = np.random.default_rng(2)
    for i in range(300):
        tid = led.register(f"g{i}", "p1", "noise", trial_id=f"n{i}")
        led.complete(tid, pd.Series(rng.standard_normal(len(idx)), index=idx), {})
    led.register("f", "p1", "observed quality", trial_id="t")
    led.close_family("f")
    ev = evaluate_strategy(good, "t", led, panel.universe)
    assert ev.metrics["dsr"] >= DSR_PASS > ev.metrics["dsr_project"]  # ~1.00 vs ~0.49
    assert ev.verdict.verdict == "INCONCLUSIVE"
    assert any("project-wide N = 301" in r for r in ev.verdict.reasons)
