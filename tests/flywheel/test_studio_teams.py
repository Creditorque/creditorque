"""The Studio's catalogue, teams and hypotheses (ADR-0041): what a team must hold, what each
team registers, and what becomes of what it approves."""

import json

import pandas as pd
import pytest

from flywheel import explore as E
from flywheel import know, pm, teams
from flywheel import signals as forge
from flywheel.contracts import Question, SpecRecord
from flywheel.explore import Explore
from flywheel.judge import PASS, Judgement, Ledger
from flywheel.pit import AVAILABLE_AT
from flywheel.run import team_check, teams_complete
from flywheel.store import PITStore
from flywheel.world import TRUTH, generate

W = generate(0, n_quarters=80)
Q = W.quarter_ends
ALL = pd.concat([W.records, pm.notes(W)], ignore_index=True)


@pytest.fixture(scope="module")
def store():
    s = PITStore()
    s.append(ALL, at=ALL[AVAILABLE_AT].min())
    return s


def _studio(tmp_path):
    return Explore(Ledger(tmp_path), "fam", Q, 0, agent=list)


def _question(team, qid="q-rates"):
    return Question(qid, ("rates",), 4, None, tuple(team), "Does it matter?", f"note:{qid}")


def test_the_catalogue_has_seven_agents_each_with_code_and_the_three_teams_are_valid():
    assert len(teams.CATALOGUE) == 7 and set(teams.TEAMS) == {
        "signal-search", "event-impact-study", "skill-audit"
    }  # fmt: skip
    for name, a in teams.CATALOGUE.items():
        assert a.name == name and a.does and a.reads and a.returns
        assert callable(getattr(Explore, "_" + name.replace("-", "_")))
    for team in teams.TEAMS.values():
        teams.check(team)


@pytest.mark.parametrize(
    ("team", "why"),
    [
        (("analyst", "planner", "evaluator", "reporter"), "not in the catalogue"),
        (("analyst", "analyst", "evaluator", "reporter"), "listed twice"),
        (("knowledge-retriever", "analyst", "reporter"), "needs the evaluator"),
        (("knowledge-retriever", "analyst", "evaluator"), "needs the evaluator and the reporter"),
        (("analyst", "reporter", "evaluator"), "before the reporter"),
        ((), "needs the evaluator"),
    ],
)
def test_a_team_that_cannot_give_a_verdict_is_refused_before_anything_is_registered(
    store, tmp_path, team, why
):
    ex = _studio(tmp_path)
    with pytest.raises(ValueError, match=why):
        ex.ask(store, Q[60], [_question(team)])
    assert not ex.ledger.events() and not ex.answers and not ex.team_log


def test_the_event_reader_proposes_one_hypothesis_per_published_theme_and_not_the_pms():
    view = ALL[ALL[AVAILABLE_AT] <= Q[60]]
    hyps = teams.event_reader(view)
    published = sorted(th for th in TRUTH.themes if th != TRUTH.pm_theme)
    assert [h.id for h in hyps] == [f"event-{th}" for th in published]
    assert all(h.kind == teams.EVENT and h.statement and h.prediction and h.test for h in hyps)
    rule = teams.rule(hyps[0])
    assert rule.themes == (published[0],) and rule.within_q == 4 and rule.condition is None
    assert rule.skill_id == hyps[0].id and rule.source_id == "agent:event-reader"
    # Before any exposure is published the reader has nothing to propose.
    assert teams.event_reader(ALL[ALL[AVAILABLE_AT] < ALL[AVAILABLE_AT].min()]) == []


def test_a_skill_and_its_hypothesis_are_the_same_rule():
    sk = know.digest(ALL)[0][2]  # the skill with a condition
    assert sk.condition is not None and teams.rule(teams.of_skill(sk)) == sk


def test_the_event_impact_study_judges_its_hypotheses_once_in_a_family_of_its_own(store, tmp_path):
    ex = _studio(tmp_path)
    assert ex.events(store, Q[8]) == [] and not ex.ledger.events() and not ex.rules
    ok = ex.events(store, Q[60])
    n = len(ex.ledger.events())
    assert ex.ledger.family_closed("fam.events")
    assert set(ex.ledger.family("fam.events")) == {"event-energy", "event-trade"}
    assert {r["n_trials"] for r in ex.event_report.values()} == {2}
    assert [r.skill_id for r in ex.rules] == ["event-energy", "event-trade"]
    assert set(ok) <= set(ex.event_report) and ok == ex.events_passed
    assert all(ex.event_report[i]["approved"] == (i in ok) for i in ex.event_report)
    assert ex.events(store, Q[61]) == ok and len(ex.ledger.events()) == n  # judged once
    assert len(ex.rules) == 2 and ex.team_log["event-impact-study"]["agents"] == list(
        teams.TEAMS["event-impact-study"]
    )
    # The other teams' lists are untouched: an approved rule is not a PM's skill.
    assert not ex.skills_passed and not ex.skill_report and not ex.passed and not ex.answers


def test_an_event_hypothesis_needs_the_judge_and_a_rate_that_rises(store, tmp_path, monkeypatch):
    def passes(ledger, family, preds, *a):
        return {k: Judgement(PASS, 0.1, 0.001, 0.003, 2, 12) for k in preds}

    monkeypatch.setattr(E, "judge_family", passes)
    monkeypatch.setattr(know, "measured_rates", lambda rows: (0.30, 0.05))
    assert _studio(tmp_path / "up").events(store, Q[60]) == ["event-energy", "event-trade"]
    monkeypatch.setattr(know, "measured_rates", lambda rows: (0.02, 0.05))
    down = _studio(tmp_path / "down")
    assert down.events(store, Q[60]) == [] and len(down.event_report) == 2


def test_an_approved_rule_is_withdrawn_on_its_live_record_like_a_skill(store, tmp_path):
    ex = _studio(tmp_path)
    ex.ledger.register("fam.events", "x", "h", {})  # the study has run: nothing new to judge
    ex.ledger.register("fam.events", "event-energy", "h", {})
    ex.ledger.register("fam.events", "event-trade", "h", {})
    ex.ledger.close("fam.events")
    ex.events_passed = ["event-energy", "event-trade"]
    bad = {"event-trade": SpecRecord("event-trade", (-1.0,) * E.SUSPEND_AFTER)}
    assert ex.events(store, Q[60], bad) == ["event-energy"]
    assert ex.events_withdrawn == ["event-trade"]


def test_a_picked_team_answers_the_question_and_hands_nothing_to_the_book(store, tmp_path):
    ex = _studio(tmp_path)
    q = know.questions(store.as_of(Q[60]))
    assert [x.question_id for x in q] == ["question-rates"] and q[0].themes == ("rates",)
    assert q[0].source_id == "note:question-rates"
    ex.ask(store, Q[60], q)
    fam = "fam.ask.question-rates"
    assert ex.ledger.family_closed(fam) and list(ex.ledger.family(fam)) == ["question-rates"]
    a = ex.answers["question-rates"]
    assert a["team"] == list(q[0].team) and a["question"] == q[0].text and a["n_trials"] == 1
    assert a["approved"] == (a["verdict"] == PASS) and a["rate_fired"] > a["rate_not_fired"]
    assert not ex.passed and not ex.skills_passed and not ex.events_passed and not ex.rules
    n = len(ex.ledger.events())
    ex.ask(store, Q[61], q)  # asked again: the trial is in the ledger, nothing is added
    assert len(ex.ledger.events()) == n and ex.team_log[teams.PICKED]["families"] == [
        {"family": fam, "hypotheses": ["question-rates"]}
    ]
    assert teams_complete({"teams": team_check(ex)}) is False  # one team is not four


def test_a_hypothesis_no_agent_forecast_is_registered_and_ends_as_failed(store, tmp_path):
    ex = _studio(tmp_path)
    ex.ask(store, Q[60], [_question(("knowledge-retriever", "evaluator", "reporter"))])
    assert ex.ledger.status("q-rates") == "fail"
    a = ex.answers["q-rates"]
    assert a["verdict"] == E.NO_FORECAST and a["approved"] is False and "bss" not in a
    assert team_check(ex)[teams.PICKED] == {
        "agents": ["knowledge-retriever", "evaluator", "reporter"],
        "hypotheses": 1, "registered": 1, "ended": 1, "closed": True,
    }  # fmt: skip
    # A team with no retriever either: nothing to wait for, the trial is still counted.
    ex.ask(store, Q[8], [_question(("analyst", "evaluator", "reporter"), "q-2")])
    assert ex.ledger.status("q-2") == "fail" and "rate_fired" not in ex.answers["q-2"]


@pytest.mark.parametrize("proposer", teams.PROPOSERS)
def test_a_picked_team_that_would_propose_its_own_hypotheses_is_refused(store, tmp_path, proposer):
    # What such a team approved could trade, and its trial ids would be taken from the
    # standing teams: a question is answered, nothing more.
    ex = Explore(Ledger(tmp_path), "fam", Q, 0, agent=forge.recipes)
    team = (proposer, "signal-builder", "knowledge-retriever", "analyst", "evaluator", "reporter")
    with pytest.raises(ValueError, match="answers the question asked"):
        ex.ask(store, Q[60], [_question(team)])
    assert not ex.ledger.events() and not ex.passed and not ex.answers


def test_agents_listed_in_the_wrong_order_give_no_forecast_and_it_is_counted(store, tmp_path):
    ex = _studio(tmp_path)
    ex.ask(store, Q[60], [_question(("analyst", "knowledge-retriever", "evaluator", "reporter"))])
    assert ex.ledger.status("q-rates") == "fail" and ex.answers["q-rates"]["approved"] is False
    assert ex.answers["q-rates"]["verdict"] == E.NO_FORECAST


def test_the_same_hypothesis_twice_in_one_team_is_refused(store, tmp_path):
    ex = _studio(tmp_path)
    h = teams.event_hypothesis("event-energy", ("energy",), 4, None, "note:x")
    with pytest.raises(ValueError, match="proposed twice"):
        ex.study("picked", teams.TEAMS["event-impact-study"], store, Q[60], "fam.x", [h])
    assert not ex.ledger.events()


def test_the_pm_asks_one_question_and_the_digest_leaves_it_to_questions():
    notes = [json.loads(v) for v in pm.notes(W)["value"]]
    asked = [n for n in notes if n["kind"] == "question"]
    assert len(asked) == 1 and asked[0]["themes"] == [TRUTH.pm_theme]
    teams.check(tuple(asked[0]["team"]))
    skills, links, views = know.digest(ALL)
    assert "question-rates" not in {s.skill_id for s in skills} and len(skills) == 3
