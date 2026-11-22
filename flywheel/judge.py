"""The flywheel's own judge (ADR-0034): a trial ledger, walk-forward splits and one verdict rule.

Nothing here comes from another package. A spec passes when its out-of-fold predictions beat
the training-fold event rate, in Brier score, both over time and across issuers, and the whole
family still rejects "no skill" after Benjamini-Hochberg:

- time: a sign-flip test on the mean loss difference of each block of ``block`` decision dates
  (one label horizon). Exact when a block with no skill is as likely to be +x as -x, and never
  below 1 / 2^B, so a few blocks cannot pass;
- issuers: a t-test on the mean loss difference with rows clustered by issuer;
- the larger of the two p-values must be at most ``P_PASS``, and Benjamini-Hochberg at
  ``FDR_Q`` across every trial registered in the family must reject it.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as sps

P_PASS = 0.025  # one-sided; the same condition as a two-sided 95% interval excluding zero
FDR_Q = 0.10  # exploratory research: one discovery in ten may be false (a convention)
EXACT_MAX_BLOCKS = 20  # 2^20 sign assignments are counted; beyond that they are drawn
DRAWS = 200_000
TERMINAL = ("complete", "fail")
PASS, INCONCLUSIVE, REJECT = "PASS", "INCONCLUSIVE", "REJECT"


def config_hash(params: dict) -> str:
    return hashlib.sha256(json.dumps(params, sort_keys=True, default=str).encode()).hexdigest()[:16]


# --- Ledger ----------------------------------------------------------------------------


class Ledger:
    """Append-only log of trials, one JSON line per event. A trial is registered before it
    runs and ends once, as ``complete`` or ``fail``; a closed family takes no more trials, so
    its size is final when it is judged. One process writes it (no file lock)."""

    def __init__(self, root: Path | str):
        self.path = Path(root) / "ledger.jsonl"

    def events(self) -> list[dict]:
        if not self.path.exists():
            return []
        return [json.loads(x) for x in self.path.read_text().splitlines() if x.strip()]

    def _append(self, event: dict) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with open(self.path, "a", encoding="utf-8") as f:
            f.write(json.dumps(event, sort_keys=True, default=str) + "\n")

    def status(self, trial_id: str) -> str:
        """``registered``, ``complete`` or ``fail``; KeyError for an unknown trial."""
        kinds = [e["event"] for e in self.events() if e.get("trial_id") == trial_id]
        if not kinds:
            raise KeyError(trial_id)
        return "registered" if kinds[-1] == "register" else kinds[-1]

    def family_closed(self, family: str) -> bool:
        return any(e["event"] == "close" and e["family"] == family for e in self.events())

    def register(self, family: str, trial_id: str, hypothesis: str, params: dict) -> None:
        if any(e.get("trial_id") == trial_id for e in self.events()):
            raise ValueError(f"trial {trial_id} already registered")
        if self.family_closed(family):
            raise ValueError(f"family {family} is closed; start a new family")
        self._append({"event": "register", "family": family, "trial_id": trial_id,
                      "hypothesis": hypothesis, "params": params})  # fmt: skip

    def _end(self, trial_id: str, event: dict) -> None:
        if self.status(trial_id) != "registered":
            raise ValueError(f"trial {trial_id} already ended; the ledger is append-only")
        self._append({"trial_id": trial_id, **event})

    def complete(self, trial_id: str, metrics: dict) -> None:
        self._end(trial_id, {"event": "complete", "metrics": metrics})

    def fail(self, trial_id: str, reason: str) -> None:
        self._end(trial_id, {"event": "fail", "reason": reason})

    def close(self, family: str) -> None:
        if self.family_closed(family):
            raise ValueError(f"family {family} already closed")
        self._append({"event": "close", "family": family})

    def family(self, family: str) -> dict[str, dict | None]:
        """Every trial registered in a family, in order: its metrics, or None if not complete."""
        out: dict[str, dict | None] = {}
        for e in self.events():
            if e["event"] == "register" and e["family"] == family:
                out[e["trial_id"]] = None
            elif e["event"] == "complete" and e["trial_id"] in out:
                out[e["trial_id"]] = e["metrics"]
        return out


# --- Splits ----------------------------------------------------------------------------


def walk_forward(
    rows: pd.DataFrame, min_train_dates: int, test_dates: int
) -> list[tuple[np.ndarray, np.ndarray]]:
    """Expanding-window splits over ``decision_at``: (train, test) row positions. Each test
    block is ``test_dates`` consecutive decision dates after at least ``min_train_dates``.
    A training row is purged when its label window is still open at the block's first
    decision, so nothing the fit sees was unknown then."""
    dates = np.sort(rows["decision_at"].unique())
    d = rows["decision_at"].to_numpy()
    resolved = rows["label_end"].to_numpy()
    out = []
    for start in range(min_train_dates, len(dates), test_dates):
        block = dates[start : start + test_dates]
        train = np.flatnonzero((d < block[0]) & (resolved < block[0]))
        out.append((train, np.flatnonzero(np.isin(d, block))))
    return out


# --- Tests -----------------------------------------------------------------------------


def loss_difference(pred: pd.DataFrame) -> np.ndarray:
    """Per row, reference squared error minus model squared error; its mean is positive
    exactly when the Brier skill against ``ref`` is positive."""
    y, s, r = (pred[c].to_numpy(float) for c in ("label", "score", "ref"))
    return (r - y) ** 2 - (s - y) ** 2


def brier_skill(pred: pd.DataFrame) -> float:
    y, s, r = (pred[c].to_numpy(float) for c in ("label", "score", "ref"))
    ref = float(np.mean((r - y) ** 2))
    return 1 - float(np.mean((s - y) ** 2)) / ref if ref > 0 else float("nan")


def block_means(pred: pd.DataFrame, block: int) -> np.ndarray:
    """Mean loss difference per time block: consecutive blocks of ``block`` decision dates, a
    shorter last block joining the one before it."""
    dates = pred["decision_at"].to_numpy()
    order = np.unique(dates)
    n_blocks = max(1, len(order) // max(1, block))
    block_of_date = np.minimum(np.arange(len(order)) // max(1, block), n_blocks - 1)
    by_row = block_of_date[np.searchsorted(order, dates)]
    return pd.Series(loss_difference(pred)).groupby(by_row).mean().to_numpy()


def signflip_pvalue(means: np.ndarray, seed: int = 0) -> float:
    """Share of sign assignments of the block means whose sum is at least the observed sum."""
    observed = float(np.sum(means))
    if not np.isfinite(observed):
        return 1.0
    tol = 1e-12 * float(np.abs(means).sum())  # equal sums must count as equal
    if len(means) <= EXACT_MAX_BLOCKS:
        sums = np.zeros(1)
        for x in means:
            sums = np.concatenate([sums + x, sums - x])
        return float((sums >= observed - tol).mean())
    signs = np.random.default_rng(seed).choice([-1.0, 1.0], size=(DRAWS, len(means)))
    return (1 + int(((signs @ means) >= observed - tol).sum())) / (1 + DRAWS)


def issuer_pvalue(pred: pd.DataFrame) -> float:
    """One-sided t-test of the mean loss difference with a variance clustered by issuer
    (factor G / (G - 1), G - 1 degrees of freedom). Fewer than 2 issuers or no spread: 1."""
    d = loss_difference(pred)
    mean = float(d.mean())
    sums = pd.Series(d - mean).groupby(pred["entity_id"].to_numpy(), dropna=False).sum().to_numpy()
    g = len(sums)
    if g < 2:
        return 1.0
    se = float(np.sqrt(g / (g - 1) * (sums**2).sum()) / len(d))
    return float(sps.t.sf(mean / se, g - 1)) if se > 0 and np.isfinite(mean) else 1.0


def benjamini_hochberg(pvalues, q: float = FDR_Q) -> tuple[np.ndarray, np.ndarray]:
    """(rejected mask, adjusted p-values): false discovery rate at most ``q``."""
    p = np.asarray(pvalues, dtype=float)
    m = len(p)
    order = np.argsort(p)
    ranked = p[order] * m / np.arange(1, m + 1)
    adjusted = np.empty(m)
    adjusted[order] = np.minimum(1.0, np.minimum.accumulate(ranked[::-1])[::-1])
    return adjusted <= q, adjusted


# --- Verdict ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Judgement:
    verdict: str
    bss: float
    p_value: float  # the larger of the time and issuer p-values
    p_value_bh: float
    n_trials: int  # every trial registered in the family, whatever its status
    n_blocks: int


def judge_family(
    ledger: Ledger, family: str, predictions: dict[str, pd.DataFrame], block: int, seed: int = 0
) -> dict[str, Judgement]:
    """Complete each trial in ``predictions`` and judge it against its whole, closed family.

    ``predictions[trial_id]`` holds out-of-fold rows: ``decision_at``, ``entity_id``,
    ``label``, ``score``, ``ref``. A trial of the family that is not complete (failed, or not
    in ``predictions``) enters Benjamini-Hochberg as p = 1.
    """
    if not ledger.family_closed(family):
        raise ValueError(f"family {family} is still open: close it so its size is final")
    strangers = set(predictions) - set(ledger.family(family))
    if strangers:  # checked before anything is completed, so a wrong call changes nothing
        raise ValueError(f"not registered in family {family}: {sorted(strangers)}")
    blocks = {}
    for tid, pred in predictions.items():
        means = block_means(pred, block)
        blocks[tid] = len(means)
        p = max(signflip_pvalue(means, seed), issuer_pvalue(pred))
        ledger.complete(tid, {"bss": brier_skill(pred), "p_value": p, "n": len(pred)})
    fam = ledger.family(family)
    ids = list(fam)
    rejected, adjusted = benjamini_hochberg([m["p_value"] if m else 1.0 for m in fam.values()])
    out = {}
    for tid in predictions:
        k, p = ids.index(tid), fam[tid]["p_value"]
        verdict = REJECT if p > P_PASS else (PASS if rejected[k] else INCONCLUSIVE)
        out[tid] = Judgement(verdict, fam[tid]["bss"], p, float(adjusted[k]), len(ids), blocks[tid])
    return out
