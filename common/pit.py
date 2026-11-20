"""Point-in-time helpers.

Every record in the data layer carries an ``available_at`` timestamp: the moment the
information could first have been known (filing acceptance time, data release time, ...).
A decision made at time ``t`` may only use records with ``available_at <= t``.
"""

from __future__ import annotations

import pandas as pd

AVAILABLE_AT = "available_at"


class LookAheadError(ValueError):
    """Raised when data that was not yet available is used for a decision."""


def as_of(df: pd.DataFrame, t: pd.Timestamp | str, col: str = AVAILABLE_AT) -> pd.DataFrame:
    """Return the rows of ``df`` that were available at time ``t``."""
    return df[df[col] <= pd.Timestamp(t)]


def latest_as_of(
    df: pd.DataFrame,
    t: pd.Timestamp | str,
    key: str | list[str],
    col: str = AVAILABLE_AT,
) -> pd.DataFrame:
    """Latest available row per ``key`` as of ``t`` (e.g. most recent filing per issuer)."""
    return as_of(df, t, col).sort_values(col).groupby(key, sort=False).tail(1)


def assert_no_look_ahead(
    features: pd.DataFrame,
    decision_col: str = "decision_at",
    col: str = AVAILABLE_AT,
) -> None:
    """Raise ``LookAheadError`` if any feature became available after its decision time."""
    leaked = features[features[col] > features[decision_col]]
    if not leaked.empty:
        raise LookAheadError(
            f"{len(leaked)} row(s) use data available after the decision time; "
            f"first offending index: {leaked.index[0]!r}"
        )
