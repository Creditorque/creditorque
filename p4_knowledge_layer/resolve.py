"""Entity resolution (Design 05 §5 step 5): facts that state the same thing get one ``entity_id``.

The store keeps every fact; resolution is a view over it, so a wrong merge is fixed by changing a
rule here, never by editing facts. Keys:

- metric: (issuer, metric name, period end). The same figure read from two sections or two
  filings is one entity; if the values differ by more than ``TOL`` it is a contradiction.
- debt instrument: (issuer, coupon, maturity year) when both are stated; otherwise the fact
  stays its own entity, because "a term loan" without terms cannot be matched safely.
- commitment: (issuer, metric, target value, deadline).
- event: (issuer, event type, event date).
"""

from __future__ import annotations

import pandas as pd

TOL = 0.05  # Design 05 §6: values more than 5 % apart are a contradiction, not rounding


def kind_of(predicate: str) -> str:
    if predicate == "outstanding":
        return "debt_instruments"
    if predicate == "commits_to":
        return "commitments"
    return "events" if predicate.startswith("event:") else "metrics"


def _day(x) -> str:
    return "" if pd.isna(x) else str(pd.Timestamp(x).date())


def entity_id(r) -> str:
    k = kind_of(r["predicate"])
    if k == "debt_instruments":
        _, _, coupon, year = r["subject"].split(":")
        return r["subject"] if "None" not in (coupon, year) else f"{r['subject']}|{r['fact_id']}"
    if k == "commitments":
        return f"{r['subject']}|commit|{r['unit']}|{r['value']}|{_day(r['valid_to'])}"
    return f"{r['subject']}|{r['predicate']}|{_day(r['valid_from'])}"


def resolve(facts: pd.DataFrame) -> pd.DataFrame:
    """Facts with ``kind``, ``issuer`` (CIK) and ``entity_id`` added."""
    out = facts.copy()
    out["kind"] = out["predicate"].map(kind_of)
    out["issuer"] = out["subject"].str.split(":").str[0].astype(int)
    out["entity_id"] = [entity_id(r) for r in out.to_dict("records")] if len(out) else []
    return out


def metric_entities(resolved: pd.DataFrame) -> pd.DataFrame:
    """One row per metric entity: the value from the latest recorded fact (a later filing
    restates an earlier one), the range of all values, and whether they disagree."""
    m = resolved[(resolved["kind"] == "metrics") & resolved["value"].notna()]
    if m.empty:
        return pd.DataFrame(columns=["entity_id", "issuer", "predicate", "period", "value",
                                     "lo", "hi", "n_facts", "n_docs", "contradiction",
                                     "fact_id", "recorded_at"])  # fmt: skip
    m = m.sort_values(["recorded_at", "fact_id"])
    g = m.groupby("entity_id")
    out = g.agg(issuer=("issuer", "first"), predicate=("predicate", "first"),
                period=("valid_from", "first"), value=("value", "last"), lo=("value", "min"),
                hi=("value", "max"), n_facts=("fact_id", "size"), n_docs=("doc_id", "nunique"),
                fact_id=("fact_id", "last"), recorded_at=("recorded_at", "last"))  # fmt: skip
    out["contradiction"] = (out["hi"] - out["lo"]) > TOL * out[["lo", "hi"]].abs().max(axis=1)
    return out.reset_index()


def summary(resolved: pd.DataFrame) -> pd.DataFrame:
    """Facts and entities per kind; ``merged`` = facts that joined an existing entity."""
    g = resolved.groupby("kind").agg(facts=("fact_id", "size"), entities=("entity_id", "nunique"))
    g["merged"] = g["facts"] - g["entities"]
    me = metric_entities(resolved)
    g["contradictions"] = 0
    g.loc["metrics", "contradictions"] = int(me["contradiction"].sum()) if len(me) else 0
    return g.reset_index()
