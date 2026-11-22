"""Signal (stage 3): one logistic fit per passed spec, scored at t (Design 08 §4).

Each turn refits on every labelled row whose window closed by t, then scores each issuer on
its feature known at t. Downgrade only.
"""

from __future__ import annotations

import pandas as pd

from .contracts import PassedSpec, Score
from .kernel import feature_at, fit_logit, panel, predict
from .store import PITStore

EVENT = "downgrade"


def scores(
    store: PITStore, t: pd.Timestamp, passed: list[PassedSpec], calendar: pd.DatetimeIndex
) -> list[Score]:
    view = store.as_of(t)
    out = []
    for spec in passed:
        rows = panel(view, spec.field, spec.transform, t, calendar)
        beta = fit_logit(rows["x"].to_numpy(), rows["label"].to_numpy(float))
        now = feature_at(view, spec.field, spec.transform, pd.DatetimeIndex([t]))
        ps = predict(beta, now["x"])
        for issuer, p, ids in zip(now["issuer"], ps, now["fact_ids"], strict=True):
            out.append(Score(issuer, t, EVENT, float(p), spec.spec_id, tuple(ids)))
    return out
