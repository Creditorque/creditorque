"""Autonomous Agent Studio (stage 3): agents propose, the Signal Forge makes, the judge decides.

Design 08, ADR-0037. The Idea agent proposes specs, each a recipe of the Signal Forge put on
trial: the scripted agent proposes every recipe (22), ``flywheel.idea`` holds the ``claude -p``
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
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

import pandas as pd

from . import signals as forge
from .contracts import Context, PassedSpec, SpecRecord
from .judge import PASS, TERMINAL, Ledger, judge_family
from .kernel import HORIZON_Q, TARGET
from .store import PITStore

SUSPEND_AFTER = 3  # consecutive blocks at or below zero (set on development seeds, step 4e)


def idea_agent() -> list[dict]:
    """The scripted Idea agent: every recipe of the Forge. Same interface an LLM agent fills."""
    return forge.recipes()


def suspended(passed: list[PassedSpec], records: dict[str, SpecRecord]) -> list[str]:
    """Ids of the passed specs whose live record says stop."""
    out = []
    for spec in passed:
        run = 0
        for x in records[spec.spec_id].blocks if spec.spec_id in records else ():
            run = run + 1 if x <= 0 else 0
            if run >= SUSPEND_AFTER:
                out.append(spec.spec_id)
                break
    return out


@dataclass
class Explore:
    ledger: Ledger
    family: str
    calendar: pd.DatetimeIndex
    seed: int
    agent: Callable[[], list[dict]] = idea_agent
    passed: list[PassedSpec] = field(default_factory=list)  # every spec ever passed
    withdrawn: list[str] = field(default_factory=list)  # ids the live check stops, this turn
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
        self.withdrawn = suspended(self.passed, {} if records is None else records)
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
        need = forge.MIN_TRAIN_DATES + forge.TEST_DATES
        if min(r["decision_at"].nunique() for r in rows.values()) < need:
            return  # wait until every spec has the history: one whole family
        registered: list[str] = []
        try:
            preds = {}
            for s in new:
                sid = forge.recipe_id(s)
                self.ledger.register(
                    self.family, sid, f"{s['transform']} of {s['field']} predicts {TARGET}",
                    {**s, "min_train_dates": forge.MIN_TRAIN_DATES,
                     "test_dates": forge.TEST_DATES, "seed": self.seed},
                )  # fmt: skip
                registered.append(sid)
                preds[sid] = forge.predictions(rows[sid])
            self.ledger.close(self.family)
            # One block per label horizon. Labels of neighbouring blocks still overlap at the
            # boundary; the sign-flip test treats blocks as independent (Design 08 "Why").
            judged = judge_family(self.ledger, self.family, preds, HORIZON_Q, self.seed)
        except Exception as exc:  # a crash still counts: every registered trial ends as failed
            for sid in registered:
                if self.ledger.status(sid) not in TERMINAL:
                    self.ledger.fail(sid, f"Explore crashed: {exc!r}")
            if not self.ledger.family_closed(self.family):
                self.ledger.close(self.family)
            raise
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
