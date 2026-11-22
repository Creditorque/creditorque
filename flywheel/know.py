"""Knowledge Engine (stage 1): what is known about each issuer at t (Design 08 §4).

v0 joins the financial facts known at t with the traces of this issuer's decisions resolved
by t. Facts keep the last HORIZON_Q + 1 known quarters per field, enough for every spec.
``spec_records`` is the other thing known at t: how each spec's live scores turned out.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .contracts import Context, SpecRecord, Trace
from .kernel import HORIZON_Q
from .store import PITStore
from .world import FINANCIAL_FIELDS

TRACE_FIELD = "trace"  # Learn stores traces in the PIT store under this field
# ... and one loss difference per resolved score under this one: ``period_end`` is the score's
# decision date, ``source_id`` is "score_outcome:<spec id>:<decision date>:<issuer>".
OUTCOME_FIELD = "score_outcome"


def spec_records(store: PITStore, t: pd.Timestamp) -> dict[str, SpecRecord]:
    """Per spec, the live record known at t: the mean loss difference of each complete block
    of HORIZON_Q resolved decision dates, oldest first. One block is one label horizon, the
    judge's unit of evidence; dates that do not fill a block yet are left out."""
    view = store.as_of(t)
    view = view[view["field"] == OUTCOME_FIELD]
    out = {}
    for spec, g in view.groupby(view["source_id"].str.split(":").str[1].to_numpy()):
        dates = np.sort(g["period_end"].unique())
        block = np.searchsorted(dates, g["period_end"].to_numpy()) // HORIZON_Q
        means = g["value"].astype(float).groupby(block).mean()
        out[spec] = SpecRecord(spec, tuple(means.iloc[: len(dates) // HORIZON_Q]))
    return out


def contexts(store: PITStore, t: pd.Timestamp) -> dict[str, Context]:
    view = store.as_of(t)
    fin = view[view["field"].isin(FINANCIAL_FIELDS)].sort_values("period_end")
    fin = fin.groupby(["issuer", "field"]).tail(HORIZON_Q + 1)
    facts: dict[str, dict] = {}
    for (issuer, field), g in fin.groupby(["issuer", "field"], sort=False):
        rows = zip(g["period_end"], g["value"], g["source_id"], strict=True)
        facts.setdefault(issuer, {})[field] = [(p, float(v), s) for p, v, s in rows]
    tr = view[view["field"] == TRACE_FIELD]
    precedents: dict[str, list[Trace]] = {}
    for issuer, did, outcome, at in zip(
        tr["issuer"], tr["source_id"], tr["value"], tr["period_end"], strict=True
    ):
        trace = Trace(did.removeprefix(f"{TRACE_FIELD}:"), int(outcome), at)
        precedents.setdefault(issuer, []).append(trace)
    issuers = sorted(set(facts) | set(precedents))
    return {i: Context(t, i, facts.get(i, {}), precedents.get(i, [])) for i in issuers}
