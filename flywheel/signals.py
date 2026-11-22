"""Signal (stage 3): one logistic fit per passed spec, scored at t (Design 08 §4).

Each turn refits on every labelled row whose window closed by t, then scores each issuer on
its feature known at t. Downgrade only.

A spec is suspended, and scores nothing from then on, when its live record from Know holds
``SUSPEND_AFTER`` consecutive blocks whose mean loss difference is not above zero: for that
many label horizons in a row its scores did no better than the event rate. The record only
grows and a suspended spec adds nothing to it, so a suspension never lifts.
"""

from __future__ import annotations

import pandas as pd

from .contracts import PassedSpec, Score, SpecRecord
from .kernel import feature_at, fit_logit, panel, predict
from .store import PITStore

EVENT = "downgrade"
SUSPEND_AFTER = 3  # consecutive blocks at or below zero (set on development seeds, step 4e)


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


def scores(
    store: PITStore,
    t: pd.Timestamp,
    passed: list[PassedSpec],
    calendar: pd.DatetimeIndex,
    records: dict[str, SpecRecord],
) -> list[Score]:
    view = store.as_of(t)
    off = set(suspended(passed, records))
    out = []
    for spec in passed:
        if spec.spec_id in off:
            continue
        rows = panel(view, spec.field, spec.transform, t, calendar)
        beta = fit_logit(rows["x"].to_numpy(), rows["label"].to_numpy(float))
        now = feature_at(view, spec.field, spec.transform, pd.DatetimeIndex([t]))
        ps = predict(beta, now["x"])
        ref = float(rows["label"].mean())
        for issuer, p, ids in zip(now["issuer"], ps, now["fact_ids"], strict=True):
            out.append(Score(issuer, t, EVENT, float(p), ref, spec.spec_id, tuple(ids)))
    return out
