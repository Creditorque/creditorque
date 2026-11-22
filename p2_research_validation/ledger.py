"""Experiment ledger (Design 02 §5.1, learning note L02).

Append-only JSONL. A trial is registered *before* it runs, so crashed and abandoned trials
still count toward N. Returns of completed trials are kept as parquet next to the ledger;
they feed the variance of Sharpe ratios (DSR) and the trial matrix (PBO).

A trial ends exactly once (complete, fail or abandon); the complete event stores a hash of
the returns so a later evaluation can prove it judges the same series.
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
    # Generated reports are outputs: a run that rewrites them must not mark itself dirty.
    status = _git("status", "--porcelain", "--untracked-files=no", "--", ".", ":(exclude)reports")
    dirty = bool(status) if commit else False
    return commit, dirty


def config_hash(params: dict) -> str:
    return hashlib.sha256(json.dumps(params, sort_keys=True, default=str).encode()).hexdigest()[:16]


TERMINAL = ("complete", "fail", "abandon")


def _family_key(family_id: str) -> str:
    return f"family:{family_id}"


def returns_hash(returns: pd.Series) -> str:
    """Content hash of a return series (index and values)."""
    r = returns.sort_index()
    h = hashlib.sha256(pd.util.hash_pandas_object(r, index=True).to_numpy().tobytes())
    return h.hexdigest()[:16]


def _last_state(events: list[dict]) -> dict:
    """A trial's latest event that changes its status; a rejudge does not."""
    return next(e for e in reversed(events) if e["event"] != "rejudge")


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
        """Append one event. The state check runs under the same lock as the write, so two
        processes cannot both register an id or both end a trial."""
        self.root.mkdir(parents=True, exist_ok=True)
        event = {"at": datetime.now(UTC).isoformat(), **event}
        line = json.dumps(event, sort_keys=True, default=str) + "\n"
        with open(self.path, "a+", encoding="utf-8") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            try:
                f.seek(0)
                evs = [json.loads(x) for x in f if x.strip()]
                self._check_transition(event, evs)
                f.seek(0, 2)
                f.write(line)
            finally:
                fcntl.flock(f, fcntl.LOCK_UN)

    @staticmethod
    def _check_transition(event: dict, all_events: list[dict]) -> None:
        tid, kind = event["trial_id"], event["event"]
        history = [e for e in all_events if e["trial_id"] == tid]
        if kind == "close_family":
            if history:
                raise ValueError(f"family {event['family_id']} already closed")
            return
        if kind == "register":
            if history:
                raise ValueError(f"trial {tid} already registered")
            if any(e["trial_id"] == _family_key(event["family_id"]) for e in all_events):
                raise ValueError(f"family {event['family_id']} is closed; start a new family")
            return
        if not any(e["event"] == "register" for e in history):
            raise KeyError(f"trial {tid} was not registered before running")
        if kind == "rejudge":
            if not any(e["event"] == "complete" for e in history):
                raise ValueError(f"trial {tid} is not complete; only a completed trial is rejudged")
            return
        ended = [e["event"] for e in history if e["event"] in TERMINAL]
        if ended:
            raise ValueError(f"trial {tid} already ended ({ended[0]}); the ledger is append-only")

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
        if trial_id.startswith("family:"):
            raise ValueError("trial ids starting with 'family:' are reserved")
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
        self,
        trial_id: str,
        returns: pd.Series | None = None,
        metrics: dict | None = None,
        inputs_hash: str | None = None,
    ) -> None:
        """Record a finished trial. ``returns`` (per period) are stored for DSR and PBO;
        signal trials without a return series pass None."""
        self._check_transition({"trial_id": trial_id, "event": "complete"}, self.events())
        path, digest = None, inputs_hash
        if returns is not None:
            digest = returns_hash(returns)
            self.returns_dir.mkdir(parents=True, exist_ok=True)
            path = self.returns_dir / f"{trial_id}-{digest}.parquet"  # content-addressed
            returns.rename("returns").to_frame().to_parquet(path)
        self._append(
            {
                "event": "complete",
                "trial_id": trial_id,
                "metrics": metrics or {},
                "returns_path": str(path) if path else None,
                "inputs_hash": digest,
            }
        )

    def rejudge(self, trial_id: str, metrics: dict, reason: str) -> None:
        """Record that a completed trial was judged again on the same inputs and some stored
        metrics changed (the referee's test changed, not the trial). The complete event stays
        in the log; ``family`` shows the latest values."""
        self._append(
            {"event": "rejudge", "trial_id": trial_id, "metrics": metrics, "reason": reason}
        )

    def fail(self, trial_id: str, reason: str) -> None:
        self._append({"event": "fail", "trial_id": trial_id, "reason": reason})

    def abandon(self, trial_id: str, reason: str) -> None:
        self._append({"event": "abandon", "trial_id": trial_id, "reason": reason})

    def close_family(self, family_id: str) -> None:
        """No more trials will join this family: its N is final, so reports evaluated after
        this are no longer provisional (ADR-0008 item 7)."""
        self._append(
            {"event": "close_family", "trial_id": _family_key(family_id), "family_id": family_id}
        )

    def family_closed(self, family_id: str) -> bool:
        return _family_key(family_id) in self._events_by_trial()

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

    def _history(self, trial_id: str) -> list[dict]:
        return self._events_by_trial().get(trial_id, [])

    def stored_inputs_hash(self, trial_id: str) -> str | None:
        done = [e for e in self._history(trial_id) if e["event"] == "complete"]
        return done[-1].get("inputs_hash") if done else None

    def trial(self, trial_id: str) -> dict:
        """The register event of a trial, merged with its latest status."""
        evs = self._events_by_trial().get(trial_id)
        if not evs:
            raise KeyError(trial_id)
        reg = next(e for e in evs if e["event"] == "register")
        return {**reg, "status": _last_state(evs)["event"]}

    def family(self, family_id: str) -> list[FamilyTrial]:
        """Every trial registered in a family, in registration order, with its status."""
        out = []
        for tid, evs in self._events_by_trial().items():
            reg = next((e for e in evs if e["event"] == "register"), None)
            if reg is None or reg["family_id"] != family_id:
                continue
            last = _last_state(evs)
            done = next((e for e in reversed(evs) if e["event"] == "complete"), None)
            metrics = dict(done["metrics"]) if done else {}
            for e in evs:
                if e["event"] == "rejudge":
                    metrics |= e["metrics"]
            out.append(
                FamilyTrial(
                    trial_id=tid,
                    status="registered" if last["event"] == "register" else last["event"],
                    hypothesis=reg["hypothesis"],
                    metrics=metrics,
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
