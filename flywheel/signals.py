"""Signal Forge (stage 2): makes a forecast for any recipe on its list (Design 08, ADR-0037).

A recipe is a declarative signal definition: a field, a transform, a target and a horizon.
The Forge answers three calls and gives no verdict: ``recipes`` lists what it can make,
``history`` returns a recipe's walk-forward forecasts as they were known at t, and ``score``
returns today's probability per issuer. It needs no approval to run and imports nothing from
the Studio, which calls it as a tool and alone decides what is approved or withdrawn.
"""

from __future__ import annotations

import pandas as pd

from .contracts import Score
from .judge import config_hash, walk_forward
from .kernel import HORIZON_Q, TARGET, TRANSFORMS, feature_at, fit_logit, panel, predict
from .store import PITStore
from .world import FINANCIAL_FIELDS

EVENT = "downgrade"
# 8 decision dates before the first test block. A training row whose label window is still
# open at the block's first decision is purged, so the first fold fits on the 4 oldest of them
# (one year): one quarter staler than ``score``'s fit, the conservative side (Design 08 "Why").
MIN_TRAIN_DATES = 8
TEST_DATES = 4  # decision dates per walk-forward test block (one year)
REFERENCE = "training-fold downgrade rate (no features)"


def recipes() -> list[dict]:
    """Everything the Forge can make: every financial field x transform, 22 recipes."""
    return [
        {"field": f, "transform": tr, "target": TARGET, "horizon_q": HORIZON_Q}
        for f in FINANCIAL_FIELDS
        for tr in TRANSFORMS
    ]


def recipe_id(recipe: dict) -> str:
    """A recipe's id: its definition only, so the same recipe proposed again under another
    role is the same trial, not a new one (``role`` is the Idea agent's label, not the Forge's)."""
    return "spec-" + config_hash({k: v for k, v in recipe.items() if k != "role"})[:12]


def labelled(
    store: PITStore, recipe: dict, t: pd.Timestamp, calendar: pd.DatetimeIndex
) -> pd.DataFrame:
    """The recipe's feature and label for every decision date whose label window closed by t."""
    return panel(store.as_of(t), recipe["field"], recipe["transform"], t, calendar)


def predictions(rows: pd.DataFrame) -> pd.DataFrame:
    """Walk-forward out-of-fold predictions for one recipe's labelled rows: ``decision_at``,
    ``entity_id``, ``label``, ``score``, ``ref`` (the training-fold downgrade rate), ``fold``.
    Every feature was public at its decision, checked here on the rows the fit uses."""
    d = rows.sort_values(["decision_at", "issuer"]).reset_index(drop=True)
    d = d.rename(columns={"issuer": "entity_id"})
    if (d["feature_available_at"] > d["decision_at"]).any():
        raise ValueError("a feature was not yet available at its decision date")
    preds = []
    for k, (tr, te) in enumerate(walk_forward(d, MIN_TRAIN_DATES, TEST_DATES)):
        train, test = d.iloc[tr], d.iloc[te]
        beta = fit_logit(train["x"].to_numpy(), train["label"].to_numpy(float))
        preds.append(
            test[["decision_at", "entity_id", "label"]].assign(
                score=predict(beta, test["x"]), ref=train["label"].mean(), fold=k
            )
        )
    return pd.concat(preds, ignore_index=True)


def history(
    store: PITStore, recipe: dict, t: pd.Timestamp, calendar: pd.DatetimeIndex
) -> pd.DataFrame:
    """How the recipe would have forecast, known at t: each block of ``TEST_DATES`` decision
    dates predicted by a fit on earlier, resolved rows only. Needs ``MIN_TRAIN_DATES +
    TEST_DATES`` labelled decision dates. The Studio calls the two halves itself
    (``labelled``, then ``predictions``) so that a trial is registered before its fits run."""
    return predictions(labelled(store, recipe, t, calendar))


def score(
    store: PITStore, recipe: dict, t: pd.Timestamp, calendar: pd.DatetimeIndex
) -> list[Score]:
    """The recipe's probability for each issuer at t: one logistic fit on every labelled row
    whose window closed by t, applied to the feature known at t."""
    view = store.as_of(t)
    rows = panel(view, recipe["field"], recipe["transform"], t, calendar)
    beta = fit_logit(rows["x"].to_numpy(), rows["label"].to_numpy(float))
    now = feature_at(view, recipe["field"], recipe["transform"], pd.DatetimeIndex([t]))
    ps = predict(beta, now["x"])
    ref = float(rows["label"].mean())
    sid = recipe_id(recipe)
    return [
        Score(issuer, t, EVENT, float(p), ref, sid, tuple(ids))
        for issuer, p, ids in zip(now["issuer"], ps, now["fact_ids"], strict=True)
    ]
