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
