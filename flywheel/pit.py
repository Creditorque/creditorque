"""Point in time, the flywheel's copy: a decision at ``t`` sees only rows with
``available_at <= t``."""

from __future__ import annotations

import pandas as pd

AVAILABLE_AT = "available_at"


def as_of(df: pd.DataFrame, t: pd.Timestamp | str, col: str = AVAILABLE_AT) -> pd.DataFrame:
    """The rows of ``df`` that were available at time ``t``."""
    return df[df[col] <= pd.Timestamp(t)]
