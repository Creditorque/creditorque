"""L1 PIT event store: one append-only table, read only through ``as_of(t)``.

Design 08 §4. Every stage reads the world through this store, so the one point-in-time rule
(``available_at <= t``, via ``flywheel.pit.as_of``) is enforced in one place. Appends are
checked; nothing is ever updated, removed or back-dated; reads return copies.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from .pit import AVAILABLE_AT, as_of
from .world import COLUMNS


class PITStore:
    """Append-only. Each append happens at a clock time ``at``; no record may be dated before
    it, and ``at`` never moves back. So for any ``t`` earlier than the latest append time,
    ``as_of(t)`` can never change; a read at or after it can still gain records appended later
    (at a time <= t), which is what the loop expects of the present."""

    def __init__(self) -> None:
        self._rows = pd.DataFrame({c: pd.Series(dtype=object) for c in COLUMNS})
        self._seen: set[str] = set()
        self._clock: pd.Timestamp | None = None

    def append(self, records: pd.DataFrame, at: pd.Timestamp | str) -> None:
        """Add records at clock time ``at``. Rejects: missing columns; non-datetime or missing
        times; a record dated before ``at`` (back-dating) or known before its period ended; a
        source id already stored (a correction is a new record with a new id); an ``at``
        earlier than a previous append's."""
        at = pd.Timestamp(at)
        if pd.isna(at):
            raise ValueError("append time must be set")
        if self._clock is not None and at < self._clock:
            raise ValueError(f"append at {at} is earlier than the previous append at {self._clock}")
        missing = set(COLUMNS) - set(records.columns)
        if missing:
            raise ValueError(f"missing columns: {sorted(missing)}")
        new = records[list(COLUMNS)].copy()
        for c in ("period_end", AVAILABLE_AT):
            if not pd.api.types.is_datetime64_any_dtype(new[c]):
                raise ValueError(f"{c} must be a datetime column, got {new[c].dtype}")
        if new["source_id"].isna().any():
            raise ValueError("source_id must be set on every record")
        if new[["period_end", AVAILABLE_AT]].isna().any().any():
            raise ValueError("period_end and available_at must be set on every record")
        _reject(new[new[AVAILABLE_AT] < at], f"dated before the append time {at}")
        _reject(new[new[AVAILABLE_AT] < new["period_end"]], "available before its period ended")
        ids = new["source_id"]
        # A set lookup per new id: ``isin`` would rebuild the whole set on every append.
        stored = np.fromiter((i in self._seen for i in ids), bool, len(ids))
        _reject(new[ids.duplicated() | stored], "source id already stored")
        self._rows = new if self._rows.empty else pd.concat([self._rows, new], ignore_index=True)
        self._seen.update(ids)
        self._clock = at

    def as_of(self, t: pd.Timestamp | str) -> pd.DataFrame:
        """Every record available at ``t`` (inclusive). A copy: callers cannot alter the store.
        There is deliberately no ``len``: a count of all rows would reveal future records."""
        return as_of(self._rows, t).copy()


def _reject(bad: pd.DataFrame, why: str) -> None:
    if not bad.empty:
        raise ValueError(f"{why}: {bad['source_id'].iloc[0]} ({len(bad)} record(s))")
