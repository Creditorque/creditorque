import pandas as pd
import pytest

from p2_research_validation.ledger import Ledger


def test_failed_and_abandoned_trials_still_count(tmp_path):
    led = Ledger(tmp_path)
    r = pd.Series([0.01, -0.02, 0.03], index=pd.date_range("2020-01-31", periods=3, freq="ME"))
    a = led.register("fam", "p1", "works")
    b = led.register("fam", "p1", "crashes")
    c = led.register("fam", "p1", "looked bad")
    led.register("other", "p1", "unrelated")
    led.complete(a, r, {"sharpe": 0.1})
    led.fail(b, "exception")
    led.abandon(c, "stopped early")
    assert led.n_trials("fam") == 3
    assert led.n_trials() == 4
    statuses = {t.trial_id: t.status for t in led.family("fam")}
    assert statuses == {a: "complete", b: "fail", c: "abandon"}
    assert list(led.family_returns("fam").columns) == [a]


def test_cannot_complete_an_unregistered_trial(tmp_path):
    with pytest.raises(KeyError, match="not registered"):
        Ledger(tmp_path).complete("nope", pd.Series([0.0]))


def test_duplicate_registration_rejected(tmp_path):
    led = Ledger(tmp_path)
    led.register("fam", "p1", "x", trial_id="t1")
    with pytest.raises(ValueError):
        led.register("fam", "p1", "x", trial_id="t1")


def test_a_trial_ends_once_and_revived_or_altered_trials_are_refused(tmp_path):
    import numpy as np
    import pandas as pd
    import pytest

    from p2_research_validation.contracts import StrategyResult
    from p2_research_validation.evaluate import evaluate_strategy
    from p2_research_validation.ledger import Ledger

    led = Ledger(tmp_path)
    idx = pd.date_range("2000-01-31", periods=60, freq="ME")
    r = pd.Series(np.random.default_rng(0).normal(0, 0.01, 60), index=idx)
    t = led.register("f", "p1", "h", trial_id="a")
    led.complete(t, r)
    with pytest.raises(ValueError, match="already ended"):
        led.complete(t, r * 2)
    with pytest.raises(ValueError, match="already ended"):
        led.abandon(t, "changed my mind")
    with pytest.raises(ValueError, match="already registered"):
        led.register("f", "p1", "h", trial_id="a")
    empty = pd.DataFrame()
    other = StrategyResult(r + 0.01, r + 0.01, pd.Series(dtype=float), empty, empty, empty)
    with pytest.raises(ValueError, match="differ from those stored"):
        evaluate_strategy(other, t, led)
    dead = led.register("f", "p1", "h2", trial_id="b")
    led.fail(dead, "crashed")
    with pytest.raises(ValueError, match="cannot be evaluated"):
        evaluate_strategy(other, dead, led)
