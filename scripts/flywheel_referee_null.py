"""The referee's signal test on a known null: the calibration bench of ADR-0033.

For each seed, the unchanged flywheel ``Explore`` judges its 22 specs once at quarter 28 with
p2 ``evaluate_signal`` (Benjamini-Hochberg across the family). Three worlds:

- ``b0``: no cause. Every PASS is false. Condition: at most 10% of seeds pass any spec.
- ``b6``: the planted cause. Condition: decoys are at most 10% of all passes, pooled.
  How often the factor's change spec passes is reported as power, not required.
- ``b0_issuer``: no cause, plus a persistent issuer effect on the hazard (log-odds sd 1.0,
  intercept solved for 5% downgrades a year). The same condition as ``b0``.

Stage 1 of ADR-0033 is the time test alone (``--time-only`` switches the issuer test off for
the bench; p2 itself has no such switch) on ``b0`` and ``b6``; stage 2 is both tests on all
three worlds. Seeds are fixed by ADR-0033: development 200-503, confirmation 1000-1303 (run
once).

Reproduce: ``uv run python scripts/flywheel_referee_null.py --seeds 1000 1304`` (about
10 minutes on 8 cores); prints a JSON summary and writes it with ``--out``.
"""

from __future__ import annotations

import argparse
import json
import math
import tempfile
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from scipy.special import expit

from common.pit import AVAILABLE_AT
from flywheel import explore as explore_module
from flywheel.explore import Explore
from flywheel.run import NULL_TRUTH, START_Q
from flywheel.store import PITStore
from flywheel.world import TRUTH, Truth, generate
from p2_research_validation import stats as p2_stats
from p2_research_validation.ledger import Ledger

EVALUATE = explore_module.evaluate_signal  # the original, wrapped once per judgement below
MAX_RATE = 0.10  # both conditions (ADR-0033)
ISSUER_SD = 1.0  # a convention (ADR-0033)


def issuer_null(sd: float = ISSUER_SD) -> Truth:
    """b = 0 with an issuer effect; the intercept gives 5% downgrades a year on average."""
    u = sd * np.sqrt(2) * np.polynomial.hermite.hermgauss(80)[0]
    w = np.polynomial.hermite.hermgauss(80)[1] / np.sqrt(np.pi)
    target = 1 - 0.95**0.25  # quarterly, as NULL_TRUTH
    a = brentq(lambda a: float(w @ expit(a + u)) - target, -15.0, 0.0)
    return Truth(a=a, b=0.0, issuer_sd=sd)


def worlds() -> dict[str, Truth]:
    return {"b0": NULL_TRUTH, "b6": TRUTH, "b0_issuer": issuer_null()}


def one(job: tuple[int, str, str, bool, str]) -> list[dict]:
    seed, kind, root, time_only, time_test = job
    if time_only:  # in this worker only: the issuer test never binds
        p2_stats.cluster_t_pvalue = lambda df, *a, **k: (0.0, 0)
    if time_test == "t":  # the rejected option 3, to reproduce F78
        p2_stats.block_signflip_pvalue = lambda df, block, **k: p2_stats.block_t_pvalue(df, block)
    world = generate(seed, truth=worlds()[kind])
    store = PITStore()
    store.append(world.records, at=world.records[AVAILABLE_AT].min())
    seen: dict[str, dict] = {}  # each spec's p2 metrics, read as Explore judges it

    def capture(result, trial_id, ledger, **kw):
        ev = EVALUATE(result, trial_id, ledger, **kw)
        seen[trial_id] = ev.metrics
        return ev

    explore_module.evaluate_signal = capture
    family = f"bench.{kind}.{seed}"
    explore = Explore(Ledger(Path(root) / kind / f"seed_{seed}"), family, world.quarter_ends, seed)
    explore.run(store, world.quarter_ends[START_Q], {})
    return [
        {"seed": seed, "kind": kind, "field": r["field"], "transform": r["transform"],
         "passed": r["verdict"] == "PASS", "p_raw": seen[sid]["p_value"],
         "p_time": max(seen[sid]["p_time"], seen[sid]["p_time_vs_past_base_rate"]),
         "p_issuer": max(seen[sid]["p_issuer"], seen[sid]["p_issuer_vs_past_base_rate"])}
        for sid, r in explore.report.items()
    ]  # fmt: skip


def _wilson(k: int, n: int) -> list[float]:
    z, p = 1.96, k / n
    mid, half = p + z * z / (2 * n), z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return [round((mid - half) / (1 + z * z / n), 4), round((mid + half) / (1 + z * z / n), 4)]


def summarize(rows: list[dict], kind: str) -> dict:
    r = [x for x in rows if x["kind"] == kind]
    seeds = sorted({x["seed"] for x in r})
    passes = [x for x in r if x["passed"]]
    any_pass = len({x["seed"] for x in passes})
    levels = (0.05, 0.025, 0.0045)

    def tail(key: str) -> dict:
        p = np.array([x[key] for x in r], float)
        return {str(a): round(float((p <= a).mean()), 5) for a in levels}

    out = {
        "seeds": len(seeds), "specs": len(r),
        "seeds_with_any_pass": any_pass, "share": round(any_pass / len(seeds), 4),
        "share_ci95": _wilson(any_pass, len(seeds)),
        "spec_passes": len(passes),
        # Share of specs at or below each level: the verdict's p-value (largest of four), and
        # each test alone (the larger of its two references). With 3 or 4 blocks the time test
        # cannot go below 1/8 or 1/16, so the issuer test's own rate is the informative one.
        "raw_p_le": tail("p_raw"), "time_p_le": tail("p_time"), "issuer_p_le": tail("p_issuer"),
    }  # fmt: skip
    if kind == "b6":
        factor = [x for x in passes if x["field"] == TRUTH.factor]
        decoys = len(passes) - len(factor)
        change = {x["seed"] for x in factor if x["transform"] == "change"}
        out |= {
            "decoy_passes": decoys,
            "decoy_share_of_passes": round(decoys / len(passes), 4) if passes else 0.0,
            "seeds_factor_any_spec": len({x["seed"] for x in factor}),
            "power_change_spec": round(len(change) / len(seeds), 4),
            "condition_met": (decoys / len(passes) if passes else 0.0) <= MAX_RATE,
        }  # fmt: skip
    else:
        out["condition_met"] = any_pass / len(seeds) <= MAX_RATE
    return out


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--seeds", type=int, nargs=2, default=(1000, 1304), metavar=("LO", "HI"))
    p.add_argument("--worlds", nargs="+", default=list(worlds()), choices=list(worlds()))
    p.add_argument("--workers", type=int, default=8)
    p.add_argument("--time-only", action="store_true", help="stage 1: issuer test off")
    p.add_argument("--time-test", choices=("signflip", "t"), default="signflip",
                   help="signflip is what p2 uses; t is the rejected option 3")  # fmt: skip
    p.add_argument("--out", type=Path, help="write the JSON summary here")
    args = p.parse_args()
    lo, hi = args.seeds
    with tempfile.TemporaryDirectory() as root:  # bench ledgers are scratch, never the project's
        jobs = [
            (s, k, root, args.time_only, args.time_test) for s in range(lo, hi) for k in args.worlds
        ]
        with Pool(args.workers) as pool:
            rows = [r for part in pool.imap_unordered(one, jobs, chunksize=4) for r in part]
    out = {"seeds": [lo, hi], "start_q": START_Q, "issuer_test": not args.time_only,
           "time_test": args.time_test,
           "worlds": {k: summarize(rows, k) for k in args.worlds}}  # fmt: skip
    out["all_conditions_met"] = all(w["condition_met"] for w in out["worlds"].values())
    text = json.dumps(out, indent=1)
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(text + "\n")
    print(text)


if __name__ == "__main__":
    main()
