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
        {"t": "a", "decisions": 2, "active_return": 0.01, "cost": 0.001, "suspended": [],
         "theme_capped": True, "theme_weight": 0.01},
        {"t": "b", "decisions": 1, "active_return": -0.02, "cost": 0.002, "suspended": ["s"],
         "theme_capped": False, "theme_weight": 0.02},
    ]}  # fmt: skip
    out = demo.path(run)
    assert out["gross"] == [0.01, -0.01] and out["net"] == [0.009, -0.013]
    assert out["stop_turn"] == 2 and out["decisions"] == [2, 1]
    assert (out["capped_turns"], out["theme_weight"]) == (1, 0.02)


def test_committed_demo_agrees_with_the_committed_summary():
    d = json.loads((ROOT / "reports/flywheel/demo.json").read_text())
    s = json.loads((ROOT / "reports/flywheel/summary.json").read_text())
    row = s["seeds"][d["seed"]]
    assert d["commit"] == s["commit"] and d["turns"] == s["turns"]
    assert d["live"]["net"][-1] == pytest.approx(row["net"], abs=1e-6)
    assert d["stopped"]["net"][-1] == pytest.approx(row["stop_net"], abs=1e-6)
    assert d["stopped"]["stop_turn"] == row["stop_turn"] + 1  # the summary counts from 0
    # ADR-0042: the market's largest theme weight (rounded to 6 places) is the summary's for
    # this seed at most, and inside the cap the page quotes.
    largest = max(d["live"]["theme_weight"], d["stopped"]["theme_weight"])
    assert largest <= row["theme_weight"] + 1e-6 and largest <= d["params"]["theme_cap"] + 1e-6
    assert row["cap_ok"] and 0 < d["live"]["capped_turns"] <= d["turns"]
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
    # The Studio's teams (ADR-0041): the market shown approved the Studio's own true rule, its
    # four teams and their trials are the summary's, and the approvals are those shown.
    st = d["studio"]
    assert row["event_found"] and row["teams_complete"] and len(st["catalogue"]) == 7
    assert {t["name"]: t["trials"] for t in st["teams"]} == {
        k: t["trials"] for k, t in s["teams"].items()
    }
    names = {a["name"] for a in st["catalogue"]}
    assert all(set(t["agents"]) <= names for t in st["teams"])
    by = {t["name"]: t["approved"] for t in st["teams"]}
    assert by["signal-search"] == len(passed)
    assert by["skill-audit"] == sum(k["approved"] for k in skills.values())
    assert by["event-impact-study"] == sum(e["approved"] for e in st["events"]) >= 1
    assert by["picked"] == sum(a["approved"] for a in st["answers"])
    ev = {e["id"]: e for e in st["events"]}
    assert set(ev) == set(s["events"]) and ev["event-energy"]["true"]
    assert (
        not ev["event-trade"]["true"]
        and ev["event-trade"]["approved"] is not (row["no_decoy_event"])
    )
    # An approved rule owns positions; an answer never does.
    assert "event-energy" in d["accounts"]
    assert not {a["id"] for a in st["answers"]} & set(d["accounts"])


def test_committed_demo_quotes_the_flywheel_constants():
    # The stage workflows on the page quote these; a changed constant must fail here until
    # the walk-through is exported again.
    d = json.loads((ROOT / "reports/flywheel/demo.json").read_text())
    assert d["params"] == demo.params()


def _market(seed, factor=True, skill=True, event=True):
    return {"seed": seed, "factor_passed": factor, "skills_passed": ["skill-shock"] * skill,
            "events_passed": ["event-energy"] * event}  # fmt: skip


def test_the_market_shown_is_the_first_with_all_four_things_to_show(tmp_path):
    def pick(world, stopped):
        (tmp_path / "runs.json").write_text(json.dumps({"world": world, "stopped": stopped}))
        return demo.first_complete(tmp_path)

    ok = [_market(k) for k in range(4)]
    # Market 0 lacks the Studio's rule, 1 the PM's skill, 2 the factor where the cause stops.
    world = [_market(0, event=False), _market(1, skill=False), _market(2), _market(3)]
    stopped = [_market(0), _market(1), _market(2, factor=False), _market(3)]
    assert pick(world, stopped) == 3 and pick(ok, ok) == 0
    with pytest.raises(SystemExit, match="true event hypothesis"):
        pick([_market(k, event=False) for k in range(4)], ok)


def test_the_studio_block_counts_approvals_per_team_from_each_teams_own_report():
    team = {"agents": ["evaluator", "reporter"], "registered": 5}
    line = {"verdict": "PASS", "p_value": 0.01, "p_value_bh": 0.02, "rate_fired": 0.5,
            "rate_not_fired": 0.05, "fired_rows": 10}  # fmt: skip
    live = {
        "passed": [{}, {}, {}],
        "teams": dict.fromkeys(
            ("skill-audit", "picked", "signal-search", "event-impact-study"), team
        ),
        "skills": {"a": {"approved": True}, "b": {"approved": False}},
        "events": {"event-energy": line | {"approved": True},
                   "event-trade": line | {"approved": False}},
        "answers": {"q": line | {"approved": False, "question": "Q?", "team": ["evaluator"]}},
    }  # fmt: skip
    st = demo.studio_block(live)
    assert [(t["name"], t["approved"]) for t in st["teams"]] == [
        ("signal-search", 3), ("event-impact-study", 1), ("skill-audit", 1), ("picked", 0)
    ]  # fmt: skip
    assert [e["true"] for e in st["events"]] == [True, False] and st["answers"][0]["id"] == "q"
    assert len(st["catalogue"]) == 7 and all(t["trials"] == 5 for t in st["teams"])


def test_candidates_are_signal_searchs_family_only(tmp_path):
    rows = [
        {"event": "register", "family": "f", "trial_id": "s1",
         "params": {"field": "net_leverage", "transform": "change"}},
        {"event": "register", "family": "f.events", "trial_id": "event-energy",
         "params": {"themes": ["energy"]}},
        {"event": "register", "family": "f.ask.q", "trial_id": "q", "params": {"themes": ["r"]}},
        {"event": "register", "family": "f.skills", "trial_id": "k", "params": {"themes": ["x"]}},
        {"event": "complete", "trial_id": "s1", "metrics": {"p_value": 0.001}},
        {"event": "complete", "trial_id": "q", "metrics": {"p_value": 0.001}},
    ]  # fmt: skip
    (tmp_path / "ledger.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    out = demo.candidates(tmp_path / "ledger.jsonl")
    assert [(c["field"], c["passed"]) for c in out] == [("net_leverage", True)]
