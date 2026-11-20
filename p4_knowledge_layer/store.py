"""Bitemporal fact store, ``data/p4/facts.parquet`` (Design 05 §4, L08). Append-only."""

from __future__ import annotations

import pandas as pd

from common.store import data_root

COLUMNS = [
    "fact_id", "subject", "predicate", "object", "value", "unit", "valid_from", "valid_to",
    "recorded_at", "doc_id", "char_start", "char_end", "quote", "extractor",
    "template_version", "call_id", "supersedes",
]  # fmt: skip


def facts_path(name: str = "facts"):
    return data_root() / "p4" / f"{name}.parquet"


def read_facts(name: str = "facts") -> pd.DataFrame:
    p = facts_path(name)
    return pd.read_parquet(p) if p.exists() else pd.DataFrame(columns=COLUMNS)


def append_facts(new: pd.DataFrame, name: str = "facts") -> int:
    """Add rows whose ``fact_id`` is not stored yet; existing rows are never changed."""
    missing = [c for c in COLUMNS if c not in new.columns]
    if missing:
        raise ValueError(f"facts: missing columns {missing}")
    if new["recorded_at"].isna().any():
        raise ValueError("facts: null recorded_at")
    old = read_facts(name)
    add = new[~new["fact_id"].isin(old["fact_id"])].drop_duplicates("fact_id")
    if add.empty:
        return 0
    out = pd.concat([old, add[COLUMNS]], ignore_index=True) if len(old) else add[COLUMNS]
    p = facts_path(name)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    out.reset_index(drop=True).to_parquet(tmp, index=False)
    tmp.replace(p)
    return len(add)


def _utc(t) -> pd.Timestamp:
    t = pd.Timestamp(t)
    return t.tz_localize("UTC") if t.tzinfo is None else t


def facts_known_at(facts: pd.DataFrame, t) -> pd.DataFrame:
    """Rows recorded by ``t``, minus rows superseded by a row also recorded by ``t``.
    A naive ``t`` is read as UTC."""
    t = _utc(t)
    known = facts[facts["recorded_at"] <= t]
    gone = set(known["supersedes"].dropna())
    return known[~known["fact_id"].isin(gone)]


def facts_true_at(facts: pd.DataFrame, v, known_at) -> pd.DataFrame:
    """Of the facts known at ``known_at``, those valid at ``v`` (``valid_to`` null = open)."""
    k, v = facts_known_at(facts, known_at), pd.Timestamp(v)
    return k[(k["valid_from"] <= v) & (k["valid_to"].isna() | (v < k["valid_to"]))]
