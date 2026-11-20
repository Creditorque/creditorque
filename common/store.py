"""Parquet tables under ``data/pit/`` with a required-column check and atomic replace.

The data root is ``data/`` in the repo, or ``$CREDIT_LAB_DATA`` (tests point it at a temp dir).
"""

from __future__ import annotations

import os
from pathlib import Path

import pandas as pd

from common.env import ROOT
from common.pit import AVAILABLE_AT

REQUIRED = {
    "macro_series": ["series_id", "obs_date", "value", AVAILABLE_AT],
    "prices": [
        "ticker",
        "date",
        "close",
        "close_raw",
        "adj_close",
        "volume",
        "retrieved_at",
        AVAILABLE_AT,
    ],
    "xbrl_facts": [
        "cik",
        "concept",
        "unit",
        "period_start",
        "period_end",
        "value",
        "accn",
        "form",
        "filed",
        "first_reported",
        AVAILABLE_AT,
    ],
    "security_master": ["cik", "ticker", "name", "sic", "retrieved_at"],
    "universe": ["decision_at", "cik", "total_debt", "rank", AVAILABLE_AT],
    "bond_returns": ["cusip", "issuer_cusip", "date", "ret_vw_bgn", "ig", AVAILABLE_AT],
    "issuer_cusip_map": ["cik", "issuer_cusip", "matched_name"],
}


def data_root() -> Path:
    return Path(os.environ.get("CREDIT_LAB_DATA", ROOT / "data"))


def table_path(name: str) -> Path:
    return data_root() / "pit" / f"{name}.parquet"


def write_table(name: str, df: pd.DataFrame) -> Path:
    missing = [c for c in REQUIRED[name] if c not in df.columns]
    if missing:
        raise ValueError(f"{name}: missing columns {missing}")
    if AVAILABLE_AT in df.columns and df[AVAILABLE_AT].isna().any():
        raise ValueError(f"{name}: null available_at")
    path = table_path(name)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    df.reset_index(drop=True).to_parquet(tmp, index=False)
    tmp.replace(path)
    return path


def read_table(name: str, columns: list[str] | None = None) -> pd.DataFrame:
    return pd.read_parquet(table_path(name), columns=columns)
