"""Experiment ledger (Design 02 §5.1, learning note L02).

Append-only JSONL. A trial is registered *before* it runs, so crashed and abandoned trials
still count toward N. Returns of completed trials are kept as parquet next to the ledger;
they feed the variance of Sharpe ratios (DSR) and the trial matrix (PBO).
"""

from __future__ import annotations

import fcntl
import hashlib
import json
import subprocess
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

import pandas as pd

DEFAULT_ROOT = Path("data/ledger")


def _git(*args: str) -> str:
    try:
        return subprocess.run(
            ["git", *args], capture_output=True, text=True, check=True, timeout=10
        ).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def git_state() -> tuple[str, bool]:
    """(commit hash, dirty flag) of the working tree, or ("", False) outside git."""
    commit = _git("rev-parse", "HEAD")
    dirty = bool(_git("status", "--porcelain", "--untracked-files=no")) if commit else False
    return commit, dirty


def config_hash(params: dict) -> str:
    return hashlib.sha256(json.dumps(params, sort_keys=True, default=str).encode()).hexdigest()[:16]


@dataclass(frozen=True)
class FamilyTrial:
    trial_id: str
    status: str  # registered, complete, fail, abandon
    hypothesis: str
    metrics: dict
    returns_path: str | None


class Ledger:
    def __init__(self, root: Path | str = DEFAULT_ROOT):
        self.root = Path(root)
        self.path = self.root / "ledger.jsonl"
        self.returns_dir = self.root / "returns"

    # -- writing ------------------------------------------------------------------------

    def _append(self, event: dict) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        event = {"at": datetime.now(UTC).isoformat(), **event}
        line = json.dumps(event, sort_keys=True, default=str) + "\n"
        with open(self.path, "a", encoding="utf-8") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            try:
                f.write(line)
            finally:
                fcntl.flock(f, fcntl.LOCK_UN)

    def register(
        self,
        family_id: str,
        module: str,
        hypothesis: str,
        params: dict | None = None,
        data_range: tuple[str, str] | None = None,
        seed: int | None = None,
        trial_id: str | None = None,
    ) -> str:
        """Record a trial before it runs. Returns its id."""
        trial_id = trial_id or uuid.uuid4().hex[:12]
        if trial_id in self._events_by_trial():
            raise ValueError(f"trial {trial_id} already registered")
        commit, dirty = git_state()
        params = params or {}
        self._append(
            {
                "event": "register",
                "trial_id": trial_id,
                "family_id": family_id,
                "module": module,
                "hypothesis": hypothesis,
                "params": params,
                "config_hash": config_hash(params),
                "data_range": data_range,
                "seed": seed,
                "git_commit": commit,
                "git_dirty": dirty,
            }
        )
        return trial_id

    def complete(
        self, trial_id: str, returns: pd.Series | None = None, metrics: dict | None = None
    ) -> None:
        """Record a finished trial. ``returns`` (per period) are stored for DSR and PBO;
        signal trials without a return series pass None."""
        self._require_registered(trial_id)
        path = None
        if returns is not None:
            self.returns_dir.mkdir(parents=True, exist_ok=True)
            path = self.returns_dir / f"{trial_id}.parquet"
            returns.rename("returns").to_frame().to_parquet(path)
        self._append(
            {
                "event": "complete",
                "trial_id": trial_id,
                "metrics": metrics or {},
                "returns_path": str(path) if path else None,
            }
        )

    def fail(self, trial_id: str, reason: str) -> None:
        self._require_registered(trial_id)
        self._append({"event": "fail", "trial_id": trial_id, "reason": reason})

    def abandon(self, trial_id: str, reason: str) -> None:
        self._require_registered(trial_id)
        self._append({"event": "abandon", "trial_id": trial_id, "reason": reason})

    # -- reading ------------------------------------------------------------------------

    def events(self) -> list[dict]:
        if not self.path.exists():
            return []
        with open(self.path, encoding="utf-8") as f:
            return [json.loads(line) for line in f if line.strip()]

    def _events_by_trial(self) -> dict[str, list[dict]]:
        out: dict[str, list[dict]] = {}
        for e in self.events():
            out.setdefault(e["trial_id"], []).append(e)
        return out

    def _require_registered(self, trial_id: str) -> None:
        evs = self._events_by_trial().get(trial_id, [])
        if not any(e["event"] == "register" for e in evs):
            raise KeyError(f"trial {trial_id} was not registered before running")

    def trial(self, trial_id: str) -> dict:
        """The register event of a trial, merged with its latest status."""
        evs = self._events_by_trial().get(trial_id)
        if not evs:
            raise KeyError(trial_id)
        reg = next(e for e in evs if e["event"] == "register")
        return {**reg, "status": evs[-1]["event"]}

    def family(self, family_id: str) -> list[FamilyTrial]:
        """Every trial registered in a family, in registration order, with its status."""
        out = []
        for tid, evs in self._events_by_trial().items():
            reg = next((e for e in evs if e["event"] == "register"), None)
            if reg is None or reg["family_id"] != family_id:
                continue
            last = evs[-1]
            done = next((e for e in reversed(evs) if e["event"] == "complete"), None)
            out.append(
                FamilyTrial(
                    trial_id=tid,
                    status="registered" if last["event"] == "register" else last["event"],
                    hypothesis=reg["hypothesis"],
                    metrics=done["metrics"] if done else {},
                    returns_path=done["returns_path"] if done else None,
                )
            )
        return out

    def n_trials(self, family_id: str | None = None) -> int:
        """Registered trials of any status, in one family or (None) in the whole ledger."""
        regs = [e for e in self.events() if e["event"] == "register"]
        if family_id is not None:
            regs = [e for e in regs if e["family_id"] == family_id]
        return len(regs)

    def family_returns(self, family_id: str) -> pd.DataFrame:
        """Returns of the family's completed trials, one column per trial, aligned on dates."""
        cols = {
            t.trial_id: pd.read_parquet(t.returns_path)["returns"]
            for t in self.family(family_id)
            if t.status == "complete" and t.returns_path
        }
        return pd.DataFrame(cols)
