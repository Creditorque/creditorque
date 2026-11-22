"""Explore (stage 2): an Idea agent proposes specs; the p2 Evaluator judges them.

Design 08 §4. The default, scripted Idea agent proposes every financial field x transform
(level, 4-quarter change): 22 declarative specs, target ``downgrade_4q``; ``flywheel.idea``
holds the ``claude -p`` agent (ADR-0030), asked once per Explore. A spec whose id is already in the
ledger is skipped, so each spec is one trial. Explore waits until every new spec has enough
labelled history, then registers them all and closes their family, so the Benjamini-Hochberg
step of ``p2_research_validation.evaluate_signal`` judges the whole family. Each spec is
judged on expanding-window walk-forward predictions. The template Reporter keeps one line per spec.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field

import pandas as pd

from p2_research_validation.contracts import SignalResult
from p2_research_validation.evaluate import evaluate_signal
from p2_research_validation.ledger import TERMINAL, Ledger, config_hash
from p2_research_validation.splits import WalkForward

from .contracts import Context, PassedSpec
from .kernel import HORIZON_Q, TARGET, TRANSFORMS, fit_logit, panel, predict
from .store import PITStore
from .world import FINANCIAL_FIELDS

# 8 decision dates before the first test block. p2 purges a training row whose closed label
# interval [d, d + 4Q] touches the test span, so the first fold fits on the 4 oldest of them
# (one year): one quarter staler than Signal's fit, the conservative side (Design 08 "Why").
MIN_TRAIN_DATES = 8
TEST_DATES = 4  # decision dates per walk-forward test block (one year)
SPLITTER = WalkForward(
    label_horizon=pd.DateOffset(months=3 * HORIZON_Q),
    test_periods=TEST_DATES,
    min_train_periods=MIN_TRAIN_DATES,
)
REFERENCE = "training-fold downgrade rate (no features)"


def idea_agent() -> list[dict]:
    """The scripted Idea agent: every field x transform. Same interface an LLM agent will fill."""
    return [
        {"field": f, "transform": tr, "target": TARGET, "horizon_q": HORIZON_Q}
        for f in FINANCIAL_FIELDS
        for tr in TRANSFORMS
    ]


def spec_id(spec: dict) -> str:
    """The trial id of a feature: its definition only, so the same feature proposed again
    under another role is the same trial, not a new one (``role`` is kept in the params)."""
    return "spec-" + config_hash({k: v for k, v in spec.items() if k != "role"})[:12]


def signal_result(rows: pd.DataFrame) -> SignalResult:
    """Walk-forward out-of-fold predictions for one spec's labelled rows, as p2 expects."""
    d = rows.sort_values(["decision_at", "issuer"]).reset_index(drop=True)
    d = d.rename(columns={"issuer": "entity_id"})
    splits = list(SPLITTER.split(d))
    preds = []
    for k, (tr, te) in enumerate(splits):
        train, test = d.iloc[tr], d.iloc[te]
        beta = fit_logit(train["x"].to_numpy(), train["label"].to_numpy(float))
        preds.append(
            test[["decision_at", "entity_id"]].assign(
                score=predict(beta, test["x"]), ref=train["label"].mean(), fold=k
            )
        )
    return SignalResult(
        predictions=pd.concat(preds, ignore_index=True),
        labels=d[["decision_at", "entity_id", "label", "label_start", "label_end"]],
        features=d[["decision_at", "entity_id", "feature_available_at", "x"]],
        task="binary",
        reference_model=REFERENCE,
        splits=splits,
        label_horizon=SPLITTER.label_horizon,
    )


@dataclass
class Explore:
    ledger: Ledger
    family: str
    calendar: pd.DatetimeIndex
    seed: int
    agent: Callable[[], list[dict]] = idea_agent
    passed: list[PassedSpec] = field(default_factory=list)
    report: dict[str, dict] = field(default_factory=dict)  # the template Reporter
    _specs: list[dict] | None = field(default=None, repr=False)  # the agent is asked once

    def run(
        self, store: PITStore, t: pd.Timestamp, contexts: dict[str, Context]
    ) -> list[PassedSpec]:
        """Judge the specs not yet in the ledger once enough labelled history exists; return
        every spec passed so far. ``contexts`` is unused by both agents (ADR-0030)."""
        if self._specs is None:
            self._specs = self.agent()
        done = {e["trial_id"] for e in self.ledger.events()}
        new = [s for s in self._specs if spec_id(s) not in done]
        if not new:
            return list(self.passed)
        if self.ledger.family_closed(self.family):
            raise RuntimeError(f"family {self.family} is closed; new specs need a new family")
        view = store.as_of(t)
        rows = {spec_id(s): panel(view, s["field"], s["transform"], t, self.calendar) for s in new}
        if min(r["decision_at"].nunique() for r in rows.values()) < MIN_TRAIN_DATES + TEST_DATES:
            return list(self.passed)  # wait until every spec has the history: one whole family
        registered: list[str] = []
        try:
            results = {}
            for s in new:
                sid = spec_id(s)
                d = rows[sid]["decision_at"]
                self.ledger.register(
                    self.family, "flywheel", f"{s['transform']} of {s['field']} predicts {TARGET}",
                    params={**s, "min_train_dates": MIN_TRAIN_DATES, "test_dates": TEST_DATES},
                    data_range=(str(d.min().date()), str(d.max().date())), seed=self.seed,
                    trial_id=sid,
                )  # fmt: skip
                registered.append(sid)
                results[sid] = (s, signal_result(rows[sid]))
            self.ledger.close_family(self.family)
            for _ in (1, 2):  # pass 1 completes every trial; pass 2 judges with the whole family
                evs = {sid: evaluate_signal(r, sid, self.ledger, seed=self.seed)
                       for sid, (_, r) in results.items()}  # fmt: skip
        except Exception as exc:  # a crash still counts: every registered trial ends as failed
            for sid in registered:
                if self.ledger.trial(sid)["status"] not in TERMINAL:
                    self.ledger.fail(sid, f"Explore crashed: {exc!r}")
            if not self.ledger.family_closed(self.family):
                self.ledger.close_family(self.family)
            raise
        for sid, (s, _) in results.items():
            ev = evs[sid]
            self.report[sid] = {
                "field": s["field"], "transform": s["transform"], "role": s.get("role"),
                "judged_at": str(t.date()),
                "verdict": ev.verdict.verdict, "bss": round(ev.metrics["bss"], 4),
                "p_value_bh": round(ev.metrics["p_value_bh"], 4),
                "n_trials": ev.metrics["n_trials"], "provisional": ev.metrics["provisional"],
            }  # fmt: skip
            if ev.verdict.verdict == "PASS":
                self.passed.append(
                    PassedSpec(sid, s["field"], s["transform"], TARGET, HORIZON_Q, sid)
                )
        return list(self.passed)
