"""scripts/flywheel_demo.py: the walk-through of one market the site shows."""

import importlib.util
import json
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("flywheel_demo", ROOT / "scripts/flywheel_demo.py")
demo = importlib.util.module_from_spec(spec)
spec.loader.exec_module(demo)


def test_rate_by_group_sorts_within_each_date():
    # Two dates, ten issuers each; the event falls only on each date's two largest x, although
    # the second date's x are all larger than the first's.
    rows = pd.DataFrame(
        {
            "decision_at": [1] * 10 + [2] * 10,
            "x": list(range(10)) + list(range(100, 110)),
            "label": ([0] * 8 + [1, 1]) * 2,
        }
    )
    assert demo.rate_by_group(rows) == [0.0, 0.0, 0.0, 0.0, 1.0]


def test_score_bands_count_and_rate():
    scored = pd.DataFrame({"p": [0.01, 0.04, 0.07, 0.15, 0.15, 0.5], "label": [0, 1, 0, 1, 0, 1]})
    bands = demo.score_bands(scored)
    assert [b["n"] for b in bands] == [2, 1, 2, 1]
    assert [b["rate"] for b in bands] == [0.5, 0.0, 0.5, 1.0]
    assert sum(b["share"] for b in bands) == pytest.approx(1.0, abs=1e-3)


def test_path_cumulates_and_numbers_the_stop_turn_from_one():
    run = {"turn_log": [
        {"t": "a", "decisions": 2, "active_return": 0.01, "cost": 0.001, "suspended": []},
        {"t": "b", "decisions": 1, "active_return": -0.02, "cost": 0.002, "suspended": ["s"]},
    ]}  # fmt: skip
    out = demo.path(run)
    assert out["gross"] == [0.01, -0.01] and out["net"] == [0.009, -0.013]
    assert out["stop_turn"] == 2 and out["decisions"] == [2, 1]


def test_committed_demo_agrees_with_the_committed_summary():
    d = json.loads((ROOT / "reports/flywheel/demo.json").read_text())
    s = json.loads((ROOT / "reports/flywheel/summary.json").read_text())
    row = s["seeds"][d["seed"]]
    assert d["commit"] == s["commit"] and d["turns"] == s["turns"]
    assert d["live"]["net"][-1] == pytest.approx(row["net"], abs=1e-6)
    assert d["stopped"]["net"][-1] == pytest.approx(row["stop_net"], abs=1e-6)
    assert d["stopped"]["stop_turn"] == row["stop_turn"] + 1  # the summary counts from 0
    assert len(d["explore"]) == s["specs_per_family"]
    passed = [c for c in d["explore"] if c["passed"]]
    # The factor is among the passes, and every pass reads the cause (no decoy in this market).
    assert any(c["planted"] for c in passed) == row["factor_found"]
    assert all(c["caused"] for c in passed) == row["no_decoy"]
    labels = {c["label"] for c in passed}
    assert ("spread · change" in labels) == row["spread_found"]
    assert ("text · tone" in labels) == row["tone_found"]
    # The text sample: masking removes the issuer and the day and leaves the tone as it was.
    text = d["forge"]["text"]
    assert text["issuer"] in text["as_written"] and text["issuer"] not in text["masked"]
    assert text["day"] not in text["masked"] and text["tone"] == text["tone_masked"]
    assert sum(f["recipes"] for f in d["forge"]["families"].values()) == len(d["explore"])
    z = d["signal"]["zones"]
    assert z["restore"] + z["hold"] + z["underweight"] == pytest.approx(1.0, abs=1e-3)
    assert sum(b["n"] for b in d["signal"]["bands"]) == d["signal"]["scores"]
    # The PM's part of the walk-through: the market shown is one where both the factor and
    # the true skill went through, and its skills are those the summary counts.
    assert row["factor_found"] and row["true_skill"]
    # ... and where the cause stops, the leverage recipe was approved and then withdrawn.
    assert row["stopped"] and d["stopped"]["factor_stop_turn"] >= d["stopped"]["stop_turn"]
    skills = {k["id"]: k for k in d["pm"]["skills"]}
    assert set(skills) == set(s["skills"]) and skills["skill-shock"]["approved"]
    assert skills["skill-shock"]["true"] and not skills["skill-shock-decoy"]["true"]
    assert skills["skill-shock-decoy"]["approved"] is not row["no_decoy_skill"]
    for k in skills.values():
        assert 0 <= k["hits"] <= k["insights"] and 0 <= k["rate_fired"] <= 1
    path = d["pm"]["insight"]["path"]
    assert all(step["public"] <= d["pm"]["insight"]["day"] for step in path) and len(path) >= 2
    assert d["pm"]["notes"] == {"skill": 3, "link": d["params"]["theme_size"], "view": 3}


def test_committed_demo_quotes_the_flywheel_constants():
    # The stage workflows on the page quote these; a changed constant must fail here until
    # the walk-through is exported again.
    d = json.loads((ROOT / "reports/flywheel/demo.json").read_text())
    assert d["params"] == demo.params()
