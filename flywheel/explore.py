"""Autonomous Agent Studio (stage 3): agents propose, the Signal Forge makes, the judge decides.

Since ADR-0041 the unit of work is a hypothesis and the work is done by a team: an ordered
list of entries of the agent catalogue (``flywheel.teams``), checked before it runs. Each
agent is a method here that reads and adds to one ``Work``; the Evaluator registers every
hypothesis of the team as one family of trials, and the Reporter writes a line for each.
Three teams are predefined: Signal Search (``run``), Skill Audit (``audit``) and Event Impact
Study (``events``); ``ask`` runs a team the PM picked on the PM's question. What they return
differs: an approved signal, an approved skill, an approved rule (traded as a skill is), and
an answer that is reported and never traded.

Design 08, ADR-0037. The Idea agent proposes specs, each a recipe of the Signal Forge put on
trial: the scripted agent proposes every recipe (27), ``flywheel.idea`` holds the ``claude -p``
agent (ADR-0030), asked once per Studio. A spec whose id is already in the ledger is skipped,
so each spec is one trial. The Studio waits until every new spec has enough labelled history,
then registers them all and closes their family, so the Benjamini-Hochberg step of
``flywheel.judge.judge_family`` sees the whole family. Each spec is judged on the forecast
history the Forge returns for it. The template Reporter keeps one line per spec.

The Studio owns every verdict, after go-live too (ADR-0036): approval is withdrawn, and the
spec is never handed on again, when its live record from the Knowledge Engine holds
``SUSPEND_AFTER`` consecutive blocks whose mean loss difference is not above zero: for that
many label horizons in a row its scores did no better than the event rate. The record only
grows and a withdrawn spec adds nothing to it, so a withdrawal never lifts.

A PM's skill is judged the same way (ADR-0038), in a family of its own: ``audit`` registers
every skill of the playbook, forecasts each walk-forward from its own measured rates, and has
the same judge decide. An approved skill is withdrawn by the same live check.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from functools import partial

import pandas as pd

from . import know, teams
from . import signals as forge
from .contracts import Context, Hypothesis, PassedSpec, Question, Skill, SpecRecord
from .judge import PASS, TERMINAL, Judgement, Ledger, judge_family, walk_forward
from .kernel import HORIZON_Q, TARGET
from .store import PITStore

NO_FORECAST = "NO FORECAST"  # the line of a hypothesis the team made no forecast for
SUSPEND_AFTER = 3  # consecutive blocks at or below zero (set on development seeds, step 4e)


def idea_agent() -> list[dict]:
    """The scripted Idea agent: every recipe of the Forge. Same interface an LLM agent fills."""
    return forge.recipes()


def suspended(ids: list[str], records: dict[str, SpecRecord]) -> list[str]:
    """Those of ``ids`` (approved specs or skills) whose live record says stop."""
    out = []
    for i in ids:
        run = 0
        for x in records[i].blocks if i in records else ():
            run = run + 1 if x <= 0 else 0
            if run >= SUSPEND_AFTER:
                out.append(i)
                break
    return out


def skill_predictions(rows: pd.DataFrame) -> pd.DataFrame:
    """Walk-forward forecasts of one skill, in the judge's columns. Where the skill fired the
    score is the downgrade rate measured, in the training fold, where it fired; the reference
    is the rate of the same issuers where it did not. A skill says nothing about a row on
    which it did not fire: there the score is the reference and the row is no evidence. A
    skill claims that firing raises the rate, so a fold whose training rows say it lowers it
    makes no forecast either: without this the judge would pass a skill for being reliably
    wrong about the direction."""
    d = rows.sort_values(["decision_at", "issuer"]).reset_index(drop=True)
    d = d.rename(columns={"issuer": "entity_id"})
    if (d["feature_available_at"] > d["decision_at"]).any():
        raise ValueError("a record on a skill's path was not yet available at its decision date")
    preds = []
    for k, (tr, te) in enumerate(walk_forward(d, forge.MIN_TRAIN_DATES, forge.TEST_DATES)):
        on, off = know.measured_rates(d.iloc[tr])
        on = max(on, off)  # no claim where the training fold contradicts the skill
        test = d.iloc[te]
        preds.append(
            test[["decision_at", "entity_id", "label"]].assign(
                score=test["x"].gt(0).map({True: on, False: off}), ref=off, fold=k
            )
        )
    return pd.concat(preds, ignore_index=True)


@dataclass
class Work:
    """What a team's agents hand from one to the next, for one run of the team at ``t``."""

    store: PITStore
    t: pd.Timestamp
    family: str
    done: frozenset[str]  # trial ids already in the ledger: a hypothesis is one trial
    hyps: dict[str, Hypothesis] = field(default_factory=dict)
    rows: dict[str, pd.DataFrame] = field(default_factory=dict)  # labelled history
    make: dict[str, Callable[[], pd.DataFrame]] = field(default_factory=dict)  # forecasts
    judged: dict[str, Judgement] | None = None  # None: the Evaluator has not judged
    approved: list[str] = field(default_factory=list)
    lines: dict[str, dict] = field(default_factory=dict)  # the Reporter's, per hypothesis

    def add(self, hyps) -> None:
        for h in hyps:
            if h.id in self.hyps:
                raise ValueError(f"the hypothesis {h.id} was proposed twice")
            if h.id not in self.done:
                self.hyps[h.id] = h

    def of(self, kind: str) -> list[Hypothesis]:
        return [h for h in self.hyps.values() if h.kind == kind]


@dataclass
class Explore:
    ledger: Ledger
    family: str
    calendar: pd.DatetimeIndex
    seed: int
    agent: Callable[[], list[dict]] = idea_agent
    passed: list[PassedSpec] = field(default_factory=list)  # every spec ever passed
    withdrawn: list[str] = field(default_factory=list)  # ids the live check stops, this turn
    skills_passed: list[str] = field(default_factory=list)  # every skill ever passed
    skills_withdrawn: list[str] = field(default_factory=list)
    skill_report: dict[str, dict] = field(default_factory=dict)
    report: dict[str, dict] = field(default_factory=dict)  # the template Reporter
    # Event Impact Study: every rule it proposed, those approved, those the live check stops.
    rules: list[Skill] = field(default_factory=list)
    events_passed: list[str] = field(default_factory=list)
    events_withdrawn: list[str] = field(default_factory=list)
    event_report: dict[str, dict] = field(default_factory=dict)
    answers: dict[str, dict] = field(default_factory=dict)  # per question of the PM
    # team name -> its agents, its family and the hypotheses it judged, once it has judged.
    team_log: dict[str, dict] = field(default_factory=dict)
    _specs: list[dict] | None = field(default=None, repr=False)  # the agent is asked once

    def run(
        self,
        store: PITStore,
        t: pd.Timestamp,
        contexts: dict[str, Context],
        records: dict[str, SpecRecord] | None = None,
    ) -> list[PassedSpec]:
        """Signal Search. The specs approved at t: judge the new ones once, then drop every
        passed spec whose live record in ``records`` says stop. ``contexts`` is unused by both
        Idea agents (ADR-0030)."""
        self.study("signal-search", teams.TEAMS["signal-search"], store, t, self.family)
        ids = [p.spec_id for p in self.passed]
        self.withdrawn = suspended(ids, {} if records is None else records)
        return [p for p in self.passed if p.spec_id not in self.withdrawn]

    def audit(
        self,
        store: PITStore,
        t: pd.Timestamp,
        skills: list[Skill],
        records: dict[str, SpecRecord] | None = None,
    ) -> list[str]:
        """Skill Audit. The ids of the PM's skills approved at t. Each skill is one trial,
        judged once, in the family ``<family>.skills``, when every skill has the labelled
        history; an approved skill whose live record in ``records`` says stop is dropped, as a
        spec is. The family is judged whole, so a skill that turns up after it is closed is
        refused, as a new spec is. A skill has scores only on dates it fired: a block of its
        live record is four such dates, which may span more than one label horizon."""
        w = self.study("skill-audit", teams.TEAMS["skill-audit"], store, t,
                       f"{self.family}.skills", [teams.of_skill(sk) for sk in skills])  # fmt: skip
        self.skill_report |= w.lines
        self.skills_passed += w.approved
        self.skills_withdrawn = suspended(self.skills_passed, {} if records is None else records)
        return [i for i in self.skills_passed if i not in self.skills_withdrawn]

    def events(
        self, store: PITStore, t: pd.Timestamp, records: dict[str, SpecRecord] | None = None
    ) -> list[str]:
        """Event Impact Study. The ids of the event hypotheses approved at t, in the family
        ``<family>.events``; ``rules`` holds every one it proposed, as a rule the Knowledge
        Engine can run. An approved rule is traded and withdrawn as an approved skill is."""
        w = self.study("event-impact-study", teams.TEAMS["event-impact-study"], store, t,
                       f"{self.family}.events")  # fmt: skip
        self.rules += [teams.rule(w.hyps[i]) for i in w.lines]
        self.event_report |= w.lines
        self.events_passed += w.approved
        self.events_withdrawn = suspended(self.events_passed, {} if records is None else records)
        return [i for i in self.events_passed if i not in self.events_withdrawn]

    def ask(self, store: PITStore, t: pd.Timestamp, questions: list[Question]) -> None:
        """Run each question of the PM once with the team the PM picked, in a family of its
        own (``<family>.ask.<question id>``). The answer goes to ``answers``: nothing here is
        handed to Systematic Credit. A picked team that holds an agent proposing hypotheses
        of its own is refused: what it approved could trade, and it would take trial ids from
        the standing teams. One family per question, so k questions are k uncorrected tests."""
        for q in questions:
            mine = [a for a in q.team if a in teams.PROPOSERS]
            if mine:
                raise ValueError(f"a picked team answers the question asked; drop {mine}")
            h = teams.event_hypothesis(q.question_id, q.themes, q.within_q, q.condition,
                                       q.source_id)  # fmt: skip
            w = self.study(teams.PICKED, q.team, store, t,
                           f"{self.family}.ask.{q.question_id}", [h])  # fmt: skip
            for i, line in w.lines.items():
                self.answers[i] = {"question": q.text, "team": list(q.team), **line}

    def study(
        self,
        name: str,
        team: tuple[str, ...],
        store: PITStore,
        t: pd.Timestamp,
        family: str,
        asked: list[Hypothesis] = (),
    ) -> Work:
        """Run one team at t on the hypotheses ``asked`` and on those its own agents propose.
        A hypothesis whose id is already in the ledger is not taken up again. The team is
        checked first; each agent then acts once, in the order listed."""
        teams.check(tuple(team))
        done = frozenset(e["trial_id"] for e in self.ledger.events() if "trial_id" in e)
        w = Work(store, t, family, done)
        w.add(asked)
        for a in team:
            getattr(self, "_" + a.replace("-", "_"))(w)
        if w.judged is not None:
            log = self.team_log.setdefault(name, {"agents": list(team), "families": []})
            log["families"].append({"family": family, "hypotheses": list(w.hyps)})
        return w

    # --- the catalogue's agents: each reads the Work and adds to it ---------------------

    def _idea(self, w: Work) -> None:
        if self._specs is None:
            self._specs = self.agent()
        hyps = [teams.signal_hypothesis(s) for s in self._specs]
        if len({h.id for h in hyps}) != len(hyps):
            raise ValueError("the Idea agent proposed the same recipe twice")
        w.add(hyps)

    def _event_reader(self, w: Work) -> None:
        w.add(teams.event_reader(w.store.as_of(w.t)))

    def _knowledge_retriever(self, w: Work) -> None:
        for h in w.of(teams.EVENT):
            w.rows[h.id] = know.skill_rows(w.store, teams.rule(h), w.t, self.calendar)

    def _signal_builder(self, w: Work) -> None:
        for h in w.of(teams.SIGNAL):
            w.rows[h.id] = forge.labelled(w.store, h.params, w.t, self.calendar)
            w.make[h.id] = partial(forge.predictions, w.rows[h.id])

    def _analyst(self, w: Work) -> None:
        for h in w.of(teams.EVENT):
            if h.id in w.rows:
                w.make[h.id] = partial(skill_predictions, w.rows[h.id])

    def _evaluator(self, w: Work) -> None:
        """Wait until every hypothesis with a history has enough of it, then register them
        all, close the family and judge it whole. A hypothesis no agent of the team made a
        forecast for is still registered, and ends as failed."""
        if not w.hyps:
            return
        if self.ledger.family_closed(w.family):
            raise RuntimeError(f"family {w.family} is closed; a new hypothesis needs a new one")
        need = forge.MIN_TRAIN_DATES + forge.TEST_DATES
        if any(r["decision_at"].nunique() < need for r in w.rows.values()):
            return  # one whole family: nothing is registered until all can be judged
        setup = {"min_train_dates": forge.MIN_TRAIN_DATES, "test_dates": forge.TEST_DATES,
                 "seed": self.seed}  # fmt: skip
        w.judged = self._trial_family(
            w.family,
            {h.id: (h.statement, {**h.params, **setup}, w.make.get(h.id))
             for h in w.hyps.values()},
        )  # fmt: skip
        for h in w.hyps.values():
            j = w.judged.get(h.id)
            if j is None or j.verdict != PASS:
                continue
            if h.kind == teams.SIGNAL:
                s = h.params
                spec = PassedSpec(h.id, s["field"], s["transform"], TARGET, HORIZON_Q, h.id)
                # The Forge names each score by its recipe: the approved recipe must be the
                # one judged, or the live record would never find the spec's scores.
                if forge.recipe_id(spec.recipe) != h.id:
                    raise ValueError(f"spec {h.id} is not the recipe {spec.recipe}")
                self.passed.append(spec)
                w.approved.append(h.id)
            else:
                # An event hypothesis suggests an underweight: it is approved only if the
                # judge passes it and its firing raises the measured rate, not lowers it.
                on, off = know.measured_rates(w.rows[h.id])
                if on > off:
                    w.approved.append(h.id)

    def _reporter(self, w: Work) -> None:
        """One line per hypothesis the Evaluator took up. Lines on signals are also kept in
        ``report``; the caller files the others."""
        if w.judged is None:
            return
        for h in w.hyps.values():
            j = w.judged.get(h.id)
            line = {"judged_at": str(w.t.date())}
            if h.kind == teams.SIGNAL:
                s = h.params
                line = {"field": s["field"], "transform": s["transform"], "role": s.get("role"),
                        **line}  # fmt: skip
            if j is None:
                line |= {"verdict": NO_FORECAST}
            else:
                line |= {"verdict": j.verdict, "bss": round(j.bss, 4), "p_value": j.p_value,
                         "p_value_bh": round(j.p_value_bh, 4), "n_trials": j.n_trials,
                         "n_blocks": j.n_blocks}  # fmt: skip
            if h.kind == teams.EVENT:
                if h.id in w.rows:
                    on, off = know.measured_rates(w.rows[h.id])
                    line |= {"rate_fired": round(on, 4), "rate_not_fired": round(off, 4),
                             "fired_rows": int((w.rows[h.id]["x"] > 0).sum())}  # fmt: skip
                line["approved"] = h.id in w.approved
            w.lines[h.id] = line
            if h.kind == teams.SIGNAL:
                self.report[h.id] = line

    def _trial_family(
        self, family: str, trials: dict[str, tuple[str, dict, Callable[[], pd.DataFrame] | None]]
    ) -> dict[str, Judgement]:
        """Register each trial before its forecasts are made, close the family, then have the
        judge decide every one against the whole family. ``trials``: id -> (hypothesis,
        params, a call that returns the trial's forecasts, or None: the trial fails)."""
        registered: list[str] = []
        try:
            preds = {}
            for tid, (hypothesis, params, make) in trials.items():
                self.ledger.register(family, tid, hypothesis, params)
                registered.append(tid)
                if make is None:
                    self.ledger.fail(tid, "the team made no forecast for it")
                else:
                    preds[tid] = make()
            self.ledger.close(family)
            # One block per label horizon. Labels of neighbouring blocks still overlap at the
            # boundary; the sign-flip test treats blocks as independent (Design 08 "Why").
            return judge_family(self.ledger, family, preds, HORIZON_Q, self.seed)
        except Exception as exc:  # a crash still counts: every registered trial ends as failed
            for tid in registered:
                if self.ledger.status(tid) not in TERMINAL:
                    self.ledger.fail(tid, f"Explore crashed: {exc!r}")
            if not self.ledger.family_closed(family):
                self.ledger.close(family)
            raise
