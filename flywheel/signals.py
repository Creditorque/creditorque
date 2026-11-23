"""Signal Forge (stage 2): makes a forecast for any recipe on its list (Design 08, ADR-0037).

A recipe is a declarative signal definition: a field, a transform, a target and a horizon.
Three families (ADR-0040): a financial field (level, 4-quarter change), the spread series
(4-quarter change, one-quarter momentum, volatility of its moves) and the quarterly text
(``tone``, ``length``), which a scripted reader turns into a number. ``mask`` removes issuer
names and dates from a text; the scripted reader counts words of a fixed list, so it gives
the same tone with and without them, and the run checks that on every text.
The Forge answers three calls and gives no verdict: ``recipes`` lists what it can make,
``history`` returns a recipe's walk-forward forecasts as they were known at t, and ``score``
returns today's probability per issuer. It needs no approval to run and imports nothing from
the Studio, which calls it as a tool and alone decides what is approved or withdrawn.
"""

from __future__ import annotations

import re
from functools import lru_cache

import pandas as pd

from .contracts import Score
from .judge import config_hash, walk_forward
from .kernel import (
    HORIZON_Q,
    SERIES_TRANSFORMS,
    TARGET,
    TRANSFORMS,
    feature_at,
    fit_logit,
    labels,
    panel_dates,
    predict,
)
from .store import PITStore
from .world import FINANCIAL_FIELDS, SPREAD, TEXT, TOPICS

EVENT = "downgrade"
# 8 decision dates before the first test block. A training row whose label window is still
# open at the block's first decision is purged, so the first fold fits on the 4 oldest of them
# (one year): one quarter staler than ``score``'s fit, the conservative side (Design 08 "Why").
MIN_TRAIN_DATES = 8
TEST_DATES = 4  # decision dates per walk-forward test block (one year)
REFERENCE = "training-fold downgrade rate (no features)"


# The scripted reader's word list: the wordings a text may use, by side. A real text would
# need a real lexicon or a language model; this one is exact on the templated texts.
FAVOURABLE = frozenset(w for _, yes, _ in TOPICS for w in yes.split()[-1:])
UNFAVOURABLE = frozenset(w for _, _, no in TOPICS for w in no.split()[-1:])
_WORD = re.compile(r"[A-Za-z]+")
_NAME, _DATE = re.compile(r"\bI\d{3,}\b"), re.compile(r"\b\d{4}-\d{2}-\d{2}\b")


def mask(text: str) -> str:
    """The text with issuer names and dates removed: what a reader that might recognise the
    company or the period is given instead (the masked variant)."""
    return _DATE.sub("[DATE]", _NAME.sub("[ISSUER]", text))


@lru_cache(maxsize=65536)
def tone(text: str) -> float:
    """Unfavourable minus favourable words, as a share of both: -1 (all good) to 1 (all bad),
    0 when the text uses neither."""
    words = _WORD.findall(text)
    bad, good = sum(w in UNFAVOURABLE for w in words), sum(w in FAVOURABLE for w in words)
    return (bad - good) / (bad + good) if bad + good else 0.0


@lru_cache(maxsize=65536)
def length(text: str) -> float:
    """The number of words: a property of a text that has nothing to do with its content."""
    return float(len(_WORD.findall(text)))


READERS = {"tone": tone, "length": length}


def recipes() -> list[dict]:
    """Everything the Forge can make: every financial field x (level, change), the spread x
    (change, momentum, volatility), the text x (tone, length): 22 + 3 + 2 recipes."""
    made = [(f, tr) for f in FINANCIAL_FIELDS for tr in TRANSFORMS]
    made += [(SPREAD, tr) for tr in SERIES_TRANSFORMS] + [(TEXT, r) for r in READERS]
    return [{"field": f, "transform": tr, "target": TARGET, "horizon_q": HORIZON_Q}
            for f, tr in made]  # fmt: skip


def features(view: pd.DataFrame, recipe: dict, dates: pd.DatetimeIndex) -> pd.DataFrame:
    """The recipe's feature at each of ``dates``, from records public by then. A text recipe
    reads each text into a number first and takes the latest one."""
    field, transform = recipe["field"], recipe["transform"]
    if field == TEXT:
        if transform not in READERS:
            raise ValueError(f"a text recipe reads one of {tuple(READERS)}, got {transform!r}")
        rows = view[view["field"] == TEXT]
        view, transform = rows.assign(value=rows["value"].map(READERS[transform])), "level"
    elif transform not in (SERIES_TRANSFORMS if field == SPREAD else TRANSFORMS):
        raise ValueError(f"{transform!r} is not a transform of {field!r}")
    return feature_at(view, field, transform, dates)


def recipe_id(recipe: dict) -> str:
    """A recipe's id: its definition only, so the same recipe proposed again under another
    role is the same trial, not a new one (``role`` is the Idea agent's label, not the Forge's)."""
    return "spec-" + config_hash({k: v for k, v in recipe.items() if k != "role"})[:12]


def labelled(
    store: PITStore, recipe: dict, t: pd.Timestamp, calendar: pd.DatetimeIndex
) -> pd.DataFrame:
    """The recipe's feature and label for every decision date whose label window closed by t."""
    view = store.as_of(t)
    return labels(view, features(view, recipe, panel_dates(calendar, t)))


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
    rows = labels(view, features(view, recipe, panel_dates(calendar, t)))
    beta = fit_logit(rows["x"].to_numpy(), rows["label"].to_numpy(float))
    now = features(view, recipe, pd.DatetimeIndex([t]))
    ps = predict(beta, now["x"])
    ref = float(rows["label"].mean())
    sid = recipe_id(recipe)
    return [
        Score(issuer, t, EVENT, float(p), ref, sid, tuple(ids))
        for issuer, p, ids in zip(now["issuer"], ps, now["fact_ids"], strict=True)
    ]
