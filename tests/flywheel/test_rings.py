"""The core and its rings (ADR-0043): what runs when a ring is off, and when only one is on."""

import json

import pytest

from flywheel.explore import idea_agent
from flywheel.run import (
    ALL,
    CORE,
    EVENTS,
    INPUTS,
    PM,
    RINGS,
    THEME_LIMIT,
    core_recipes,
    rings_of,
    run_seed,
)
from flywheel.world import FINANCIAL_FIELDS, SPREAD, TEXT


def test_rings_are_named_on_the_command_line():
    assert rings_of("core") == CORE == frozenset() and rings_of("all") == ALL == set(RINGS)
    assert rings_of("pm,events") == {PM, EVENTS} == rings_of("pm, events")
    with pytest.raises(ValueError, match="unknown rings"):
        rings_of("pm,teams")


def test_the_core_proposes_only_recipes_on_the_financial_fields():
    every, core = idea_agent(), core_recipes(idea_agent)()
    assert {s["field"] for s in every} - set(FINANCIAL_FIELDS) == {SPREAD, TEXT}
    assert {s["field"] for s in core} == set(FINANCIAL_FIELDS) and len(core) == 22 < len(every)


def test_an_unknown_ring_is_refused_and_nothing_is_written(tmp_path):
    with pytest.raises(ValueError, match="unknown rings"):
        run_seed(200, tmp_path, rings=frozenset({"teams"}))
    assert not list(tmp_path.iterdir())


@pytest.fixture(scope="module")
def runs(tmp_path_factory):
    """Seed 200 (a development seed), 12 turns, once per set of rings."""
    root = tmp_path_factory.mktemp("rings")
    sets = {"core": CORE, **{r: frozenset({r}) for r in RINGS}}
    out = {k: run_seed(200, root / k, n_quarters=80, rings=v) for k, v in sets.items()}
    return out | {"root": root}


def _families(root, name) -> dict[str, int]:
    """Trials registered per family in the ledger of one run of the fixture."""
    rows = (root / name / "seed_200" / "ledger.jsonl").read_text().splitlines()
    fams = [e["family"] for e in map(json.loads, rows) if e.get("event") == "register"]
    return {f.removeprefix("flywheel.seed200"): fams.count(f) for f in sorted(set(fams))}


def test_a_ring_that_is_off_registers_no_trial_and_sends_no_insight(runs):
    # Read from what the run wrote, not from its summary: the ledger and the PM's inbox.
    root = runs["root"]
    assert _families(root, "core") == {"": 22} == _families(root, THEME_LIMIT)
    assert _families(root, INPUTS) == {"": 27}
    assert _families(root, EVENTS) == {"": 22, ".events": 2}
    assert _families(root, PM) == {"": 22, ".ask.question-rates": 1, ".skills": 3}
    inbox = lambda k: (root / k / "seed_200" / "insights.jsonl").read_text()  # noqa: E731
    assert inbox("core") == "" == inbox(INPUTS) and inbox(PM) and inbox(EVENTS)
    assert runs["core"]["texts"] == 0 and runs[INPUTS]["texts"] > 0  # no text is read again


def test_the_core_runs_one_team_on_one_family_and_nothing_of_any_ring(runs):
    out = runs["core"]
    assert out["rings"] == [] and out["turns"] == 12
    assert out["specs_judged"] == 22 and not out["spread_passed"] and not out["tone_passed"]
    assert list(out["teams"]) == ["signal-search"] and out["teams"]["signal-search"]["closed"]
    assert out["skills"] == {} and out["events"] == {} and out["answers"] == {}
    assert out["insight_paths"]["insights"] == 0 and out["views"] == {}
    log = out["turn_log"]
    assert all(r["insights"] == 0 and not r["theme_capped"] for r in log)
    assert all(r["theme_weight"] == 0.0 for r in log)  # no theme is read, so none is measured
    # The loop itself is whole: something passed, traded, and its accounts sum to the book.
    assert out["factor_passed"] and out["decisions"] > 0 and out["attribution_gap"] <= 1e-12
    assert all(":" in k for k in out["attribution"])  # every account is a signal's


def test_each_ring_alone_adds_its_own_part_and_no_other(runs):
    core = runs["core"]
    inputs, pm, events, cap = (runs[r] for r in (INPUTS, PM, EVENTS, THEME_LIMIT))
    assert inputs["specs_judged"] == 27 and inputs["skills"] == {} and inputs["events"] == {}
    # The PM's ring: the skills are audited and the question is answered; no event study.
    assert set(pm["teams"]) == {"signal-search", "skill-audit", "picked"}
    assert len(pm["skills"]) == 3 and pm["answers"] and pm["events"] == {}
    assert pm["insight_paths"]["insights"] > 0 and pm["specs_judged"] == 22
    # The Event Impact Study alone: its rules fire without any note of a PM.
    assert set(events["teams"]) == {"signal-search", "event-impact-study"}
    assert len(events["events"]) == 2 and events["skills"] == {} and events["answers"] == {}
    assert events["insight_paths"]["insights"] > 0
    # The theme limit alone reads the published links; the judgements are the core's.
    assert cap["passed"] == core["passed"] and cap["skills"] == {}
    assert any(r["theme_weight"] > 0 for r in cap["turn_log"])
