"""The ``claude -p`` Idea agent (Explore, step 4, ADR-0030), with the model call faked."""

import inspect

import pytest

from flywheel import idea
from flywheel.explore import Explore, idea_agent
from flywheel.judge import Ledger
from flywheel.llm import Result
from flywheel.pit import AVAILABLE_AT
from flywheel.run import ALL, run_seed
from flywheel.store import PITStore
from flywheel.world import FACTOR, generate


def _spec(field, transform="change", role="hypothesis"):
    return {"field": field, "transform": transform, "role": role, "reason": "r"}


GOOD = [_spec(FACTOR), _spec(FACTOR, "level"), _spec("field_01", role="control"),
        _spec("field_02", "level", role="control")]  # fmt: skip


def _call(specs, ok=True):
    def call(task, version, system, prompt, schema, input_ref):
        assert task == idea.TASK and schema == idea.SCHEMA
        return Result("k", ok, {"specs": specs} if ok else None, None if ok else "boom", True, 0.0)

    return call


def test_valid_proposal_becomes_explore_specs_with_roles():
    out = idea.llm_idea_agent(_call(GOOD))
    assert [(s["field"], s["transform"], s["role"]) for s in out] == [
        (s["field"], s["transform"], s["role"]) for s in GOOD
    ]
    assert all(s["target"] == "downgrade_4q" and s["horizon_q"] == 4 for s in out)


@pytest.mark.parametrize(
    "specs",
    [
        GOOD + [_spec(FACTOR)],  # a repeat
        [_spec(FACTOR), _spec("field_01", role="control")],  # one control
        [_spec(FACTOR), _spec(FACTOR, "level", "control"), _spec("field_01", role="control")],
        GOOD + [_spec("leverage_ratio")],  # off the menu
        GOOD + [_spec("field_03", "ratio")],
    ],
)
def test_a_proposal_that_breaks_a_rule_is_rejected_not_repaired(specs):
    with pytest.raises(ValueError):
        idea.llm_idea_agent(_call(specs))


def test_a_failed_call_fails_the_run():
    with pytest.raises(RuntimeError):
        idea.llm_idea_agent(_call(GOOD, ok=False))


def test_prompt_holds_no_world_data_and_names_the_rules():
    p = idea.prompt()
    assert all(f in p for f in idea.CATALOG) and "Benjamini-Hochberg" in p and "control" in p
    assert idea.SCHEMA["properties"]["specs"]["maxItems"] == 22
    assert not inspect.signature(idea.prompt).parameters  # nothing from a world can reach it


def test_explore_asks_the_agent_once(tmp_path):
    calls = []

    def agent():
        calls.append(1)
        return idea_agent()

    w = generate(0)
    ex = Explore(Ledger(tmp_path), "f", w.quarter_ends, 0, agent)

    s = PITStore()
    s.append(w.records, at=w.records[AVAILABLE_AT].min())
    for q in (10, 11):  # too little history: nothing judged, still asked once
        ex.run(s, w.quarter_ends[q], {})
    assert calls == [1] and not ex.report


def test_run_counts_only_the_decoys_the_agent_proposed(tmp_path):
    out = idea.llm_idea_agent(_call(GOOD))
    r = run_seed(200, tmp_path, agent=lambda: out, rings=ALL)  # a development seed (ADR-0034)
    assert r["specs_judged"] == 4 and r["noise_judged"] == 2
