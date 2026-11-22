"""Power and null rate of the flywheel's Explore judgement before the acceptance run (step 3).

Step 2 found the real factor passed in 6 of 20 seeds against the 18 acceptance needs. This
script measures, before anything changes, how often Explore's p2 judgement passes the real
factor and the decoys in each cell of a fixed grid:

- judging quarter q in {28, 32} (when Explore judges; 28 is the step 2 convention),
- issuers n in {200, 400} (world size),
- cause strength b in {2.0, 3.0, 0.0}, with the intercept re-solved so downgrades stay 5% a year
  (b = 0 is the world without a cause: every spec is null).

Seeds 100-139, disjoint from the acceptance seeds 0-19, so the choice below is not fitted to
the seeds acceptance is judged on. Every judgement is a trial in its own p2 ledger (one family
per cell and seed) under ``--out``.

Decision rule, fixed before the first run:
1. A setting (q, n, b > 0) qualifies if the real factor passes in >= 38 of 40 seeds, its
   decoys pass in <= 5% of trials, and in the b = 0 world with the same (q, n) every spec,
   the factor's included, passes in <= 5% of trials.
2. Among qualifying settings take the smallest change from the signed-off design, counting a
   change of q as 1, of n as 2 and of b as 3 (when to look < how much data < how strong the
   cause); ties go to the higher factor pass rate.
3. If none qualifies, report that and stop: a wider grid is a new recorded measurement.

Reproduce: ``uv run python scripts/flywheel_evaluator_power.py`` (JSON to stdout).
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
from scipy.optimize import brentq
from scipy.special import expit

from common.pit import AVAILABLE_AT
from flywheel.explore import Explore
from flywheel.store import PITStore
from flywheel.world import TRUTH, Truth, generate
from p2_research_validation.ledger import Ledger

SEEDS = range(100, 140)
QS = (28, 32)
NS = (200, 400)
BS = (2.0, 3.0, 0.0)
ANNUAL_RATE = 0.05
B2 = Truth(a=-4.83, b=2.0)  # the world this measurement ran on, before ADR-0029 set b = 6


def intercept(b: float) -> float:
    """The a that gives 5% annual downgrades at slope b (driver sd = 2 x step sd)."""
    z = np.random.default_rng(0).normal(0.0, 2 * TRUTH.step_sd, 1_000_000)
    return brentq(lambda a: 1 - (1 - expit(a + b * z).mean()) ** 4 - ANNUAL_RATE, -12, 0)


def judge(args: tuple) -> dict:
    q, n, b, a, seed, out = args
    world = generate(seed, n_issuers=n, truth=Truth(a=a, b=b))
    store = PITStore()
    store.append(world.records, at=world.records[AVAILABLE_AT].min())
    root = Path(out) / f"q{q}_n{n}_b{b:g}" / f"seed_{seed}"
    if (root / "ledger.jsonl").exists():
        raise FileExistsError(f"{root} already has a ledger; use a new --out")
    ex = Explore(Ledger(root), f"power.q{q}.n{n}.b{b:g}.seed{seed}", world.quarter_ends, seed)
    passed = ex.run(store, world.quarter_ends[q], {})
    if len(ex.report) != 22:
        raise RuntimeError(f"{root}: judged {len(ex.report)} specs, expected 22")
    on_factor = [p for p in passed if p.field == TRUTH.factor]
    return {
        "q": q, "n": n, "b": b, "seed": seed,
        "factor": bool(on_factor),
        "factor_change": any(p.transform == "change" for p in on_factor),
        "decoys": sum(p.field != TRUTH.factor for p in passed),
        "all": len(passed),
    }  # fmt: skip


def table(rows: list[dict]) -> list[dict]:
    out = []
    for q in QS:
        for n in NS:
            for b in BS:
                r = [x for x in rows if (x["q"], x["n"], x["b"]) == (q, n, b)]
                k = len(r)
                out.append({
                    "q": q, "n": n, "b": b, "seeds": k,
                    "factor_pass": sum(x["factor"] for x in r),
                    "factor_change_pass": sum(x["factor_change"] for x in r),
                    "decoy_rate": round(sum(x["decoys"] for x in r) / (20 * k), 4),
                    "all_spec_rate": round(sum(x["all"] for x in r) / (22 * k), 4),
                })  # fmt: skip
    return out


def choose(cells: list[dict]) -> dict | None:
    """The decision rule in the module docstring."""
    null = {(c["q"], c["n"]): c["all_spec_rate"] for c in cells if c["b"] == 0}
    ok = [
        c for c in cells
        if c["b"] > 0 and c["factor_pass"] >= 38 and c["decoy_rate"] <= 0.05
        and null[(c["q"], c["n"])] <= 0.05
    ]  # fmt: skip

    def cost(c: dict) -> int:
        return (c["q"] != 28) + 2 * (c["n"] != 200) + 3 * (c["b"] != B2.b)

    return min(ok, key=lambda c: (cost(c), -c["factor_pass"])) if ok else None


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
    p.add_argument("--out", type=Path, default=Path("data/flywheel/power") / stamp)
    p.add_argument("--workers", type=int, default=8)
    args = p.parse_args()
    a = {b: (B2.a if b == B2.b else intercept(b)) for b in BS}
    jobs = [(q, n, b, a[b], s, str(args.out)) for q in QS for n in NS for b in BS for s in SEEDS]
    with ProcessPoolExecutor(args.workers) as pool:
        rows = list(pool.map(judge, jobs))
    cells = table(rows)
    result = {"out": str(args.out), "intercepts": a, "cells": cells, "chosen": choose(cells)}
    (args.out / "rows.json").write_text(json.dumps(rows, indent=1))
    (args.out / "result.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
