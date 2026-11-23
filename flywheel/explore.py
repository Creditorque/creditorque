"""Autonomous Agent Studio (stage 3): agents propose, the Signal Forge makes, the judge decides.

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

from . import know
from . import signals as forge
from .contracts import Context, PassedSpec, Skill, SpecRecord
from .judge import PASS, TERMINAL, Judgement, Ledger, judge_family, walk_forward
from .kernel import HORIZON_Q, TARGET
from .store import PITStore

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
    _specs: list[dict] | None = field(default=None, repr=False)  # the agent is asked once

    def run(
        self,
        store: PITStore,
        t: pd.Timestamp,
        contexts: dict[str, Context],
        records: dict[str, SpecRecord] | None = None,
    ) -> list[PassedSpec]:
        """The specs approved at t: judge the new ones once, then drop every passed spec
        whose live record in ``records`` says stop. ``contexts`` is unused by both Idea
        agents (ADR-0030)."""
        self._judge(store, t)
        ids = [p.spec_id for p in self.passed]
        self.withdrawn = suspended(ids, {} if records is None else records)
        return [p for p in self.passed if p.spec_id not in self.withdrawn]

    def _judge(self, store: PITStore, t: pd.Timestamp) -> None:
        """Judge the specs not yet in the ledger once enough labelled history exists."""
        if self._specs is None:
            self._specs = self.agent()
        done = {e["trial_id"] for e in self.ledger.events() if "trial_id" in e}
        new = [s for s in self._specs if forge.recipe_id(s) not in done]
        if not new:
            return
        if self.ledger.family_closed(self.family):
            raise RuntimeError(f"family {self.family} is closed; new specs need a new family")
        rows = {forge.recipe_id(s): forge.labelled(store, s, t, self.calendar) for s in new}
        if len(rows) != len(new):
            raise ValueError("the Idea agent proposed the same recipe twice")
        need = forge.MIN_TRAIN_DATES + forge.TEST_DATES
        if min(r["decision_at"].nunique() for r in rows.values()) < need:
            return  # wait until every spec has the history: one whole family
        judged = self._trial_family(
            self.family,
            {
                forge.recipe_id(s): (
                    f"{s['transform']} of {s['field']} predicts {TARGET}",
                    {**s, "min_train_dates": forge.MIN_TRAIN_DATES,
                     "test_dates": forge.TEST_DATES, "seed": self.seed},
                    partial(forge.predictions, rows[forge.recipe_id(s)]),
                )
                for s in new
            },
        )  # fmt: skip
        for s in new:
            sid = forge.recipe_id(s)
            j = judged[sid]
            self.report[sid] = {
                "field": s["field"], "transform": s["transform"], "role": s.get("role"),
                "judged_at": str(t.date()), "verdict": j.verdict, "bss": round(j.bss, 4),
                "p_value": j.p_value, "p_value_bh": round(j.p_value_bh, 4),
                "n_trials": j.n_trials, "n_blocks": j.n_blocks,
            }  # fmt: skip
            if j.verdict == PASS:
                spec = PassedSpec(sid, s["field"], s["transform"], TARGET, HORIZON_Q, sid)
                # The Forge names each score by its recipe: the approved recipe must be the
                # one judged, or the live record would never find the spec's scores.
                if forge.recipe_id(spec.recipe) != sid:
                    raise ValueError(f"spec {sid} is not the recipe {spec.recipe}")
                self.passed.append(spec)

    def _trial_family(
        self, family: str, trials: dict[str, tuple[str, dict, Callable[[], pd.DataFrame]]]
    ) -> dict[str, Judgement]:
        """Register each trial before its forecasts are made, close the family, then have the
        judge decide every one against the whole family. ``trials``: id -> (hypothesis,
        params, a call that returns the trial's forecasts)."""
        registered: list[str] = []
        try:
            preds = {}
            for tid, (hypothesis, params, make) in trials.items():
                self.ledger.register(family, tid, hypothesis, params)
                registered.append(tid)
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

    def audit(
        self,
        store: PITStore,
        t: pd.Timestamp,
        skills: list[Skill],
        records: dict[str, SpecRecord] | None = None,
    ) -> list[str]:
        """The ids of the PM's skills approved at t. Each skill is one trial, judged once, in
        the family ``<family>.skills``, when every skill has the labelled history; an approved
        skill whose live record in ``records`` says stop is dropped, as a spec is. The family
        is judged whole, so a skill that turns up after it is closed is refused, as a new
        spec is. A skill has scores only on dates it fired: a block of its live record is
        four such dates, which may span more than one label horizon."""
        family = f"{self.family}.skills"
        done = {e["trial_id"] for e in self.ledger.events() if "trial_id" in e}
        new = [sk for sk in skills if sk.skill_id not in done]
        if new:
            if self.ledger.family_closed(family):
                raise RuntimeError(f"family {family} is closed; a new skill needs a new family")
            rows = {sk.skill_id: know.skill_rows(store, sk, t, self.calendar) for sk in new}
            need = forge.MIN_TRAIN_DATES + forge.TEST_DATES
            if min(r["decision_at"].nunique() for r in rows.values()) >= need:
                judged = self._trial_family(
                    family,
                    {
                        sk.skill_id: (
                            f"where {sk.skill_id} fires, {TARGET} is more frequent",
                            {"themes": list(sk.themes), "within_q": sk.within_q,
                             "condition": sk.condition, "source": sk.source_id,
                             "min_train_dates": forge.MIN_TRAIN_DATES,
                             "test_dates": forge.TEST_DATES, "seed": self.seed},
                            partial(skill_predictions, rows[sk.skill_id]),
                        )
                        for sk in new
                    },
                )  # fmt: skip
                for sk in new:
                    j, (on, off) = judged[sk.skill_id], know.measured_rates(rows[sk.skill_id])
                    self.skill_report[sk.skill_id] = {
                        "judged_at": str(t.date()), "verdict": j.verdict, "bss": round(j.bss, 4),
                        "p_value": j.p_value, "p_value_bh": round(j.p_value_bh, 4),
                        "n_trials": j.n_trials, "n_blocks": j.n_blocks,
                        "rate_fired": round(on, 4), "rate_not_fired": round(off, 4),
                        "fired_rows": int((rows[sk.skill_id]["x"] > 0).sum()),
                        # A skill suggests an underweight: it is approved only if the judge
                        # passes it and its firing raises the measured rate, not lowers it.
                        "approved": j.verdict == PASS and on > off,
                    }  # fmt: skip
                    if self.skill_report[sk.skill_id]["approved"]:
                        self.skills_passed.append(sk.skill_id)
        self.skills_withdrawn = suspended(self.skills_passed, {} if records is None else records)
        return [i for i in self.skills_passed if i not in self.skills_withdrawn]
