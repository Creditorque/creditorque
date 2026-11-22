"""Does a longer history give Explore's p2 judgement acceptance power? (step 3, after F69)

F69 found the real factor fails p2 mostly on interval width: the Brier skill is small (an
in-sample ceiling near 0.005) and at quarter 28 the test sees 12 test dates, about 3
independent blocks of 4 (the label horizon). This script changes one lever, the history the
judgement sees, and nothing in p2 or in the world's truth: worlds of 80 quarters, Explore
judging at quarter q in {28, 44, 60, 76}, i.e. 12, 28, 44 and 60 test dates (3, 7, 11 and 15
blocks). Issuers stay 200; b in {2.0 (signed-off truth), 0.0 (no cause, intercept re-solved for
5% annual downgrades)}.

Seeds 100-139, disjoint from the acceptance seeds 0-19. Every judgement is a trial in its own
p2 ledger under ``--out``.

Decision rule, fixed before the first run:
1. A judging quarter q qualifies if at b = 2 the real factor passes in >= 38 of 40 seeds and its
   decoys pass in <= 5% of trials, and at b = 0 every spec passes in <= 5% of trials.
2. Take the smallest qualifying q (the least history the design must wait for).
3. If none qualifies, report that and stop: the next lever is the statistic (a p2 change, ADR).

Reproduce: ``uv run python scripts/flywheel_history_power.py`` (JSON to stdout).
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

from flywheel_evaluator_power import intercept  # same directory

from common.pit import AVAILABLE_AT
from flywheel.explore import Explore
from flywheel.store import PITStore
from flywheel.world import TRUTH, Truth, generate
from p2_research_validation.ledger import Ledger

SEEDS = range(100, 140)
N_QUARTERS = 80
QS = (28, 44, 60, 76)
BS = (2.0, 0.0)
B2 = Truth(a=-4.83, b=2.0)  # the world this measurement ran on, before ADR-0029 set b = 6


def judge(args: tuple) -> dict:
    q, b, a, seed, out = args
    world = generate(seed, n_quarters=N_QUARTERS, truth=Truth(a=a, b=b))
    store = PITStore()
    store.append(world.records, at=world.records[AVAILABLE_AT].min())
    root = Path(out) / f"q{q}_b{b:g}" / f"seed_{seed}"
    if (root / "ledger.jsonl").exists():
        raise FileExistsError(f"{root} already has a ledger; use a new --out")
    ex = Explore(Ledger(root), f"history.q{q}.b{b:g}.seed{seed}", world.quarter_ends, seed)
    passed = ex.run(store, world.quarter_ends[q], {})
    if len(ex.report) != 22:
        raise RuntimeError(f"{root}: judged {len(ex.report)} specs, expected 22")
    return {
        "q": q, "b": b, "seed": seed,
        "factor": any(p.field == TRUTH.factor for p in passed),
        "decoys": sum(p.field != TRUTH.factor for p in passed),
        "all": len(passed),
    }  # fmt: skip


def table(rows: list[dict]) -> list[dict]:
    out = []
    for q in QS:
        for b in BS:
            r = [x for x in rows if (x["q"], x["b"]) == (q, b)]
            k = len(r)
            out.append({
                "q": q, "b": b, "seeds": k, "factor_pass": sum(x["factor"] for x in r),
                "decoy_rate": round(sum(x["decoys"] for x in r) / (20 * k), 4),
                "all_spec_rate": round(sum(x["all"] for x in r) / (22 * k), 4),
            })  # fmt: skip
    return out


def choose(cells: list[dict]) -> int | None:
    """The decision rule in the module docstring."""
    by = {(c["q"], c["b"]): c for c in cells}
    ok = [
        q for q in QS
        if by[(q, B2.b)]["factor_pass"] >= 38 and by[(q, B2.b)]["decoy_rate"] <= 0.05
        and by[(q, 0.0)]["all_spec_rate"] <= 0.05
    ]  # fmt: skip
    return min(ok) if ok else None


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
    p.add_argument("--out", type=Path, default=Path("data/flywheel/history") / stamp)
    p.add_argument("--workers", type=int, default=8)
    args = p.parse_args()
    a = {b: (B2.a if b == B2.b else intercept(b)) for b in BS}
    jobs = [(q, b, a[b], s, str(args.out)) for q in QS for b in BS for s in SEEDS]
    with ProcessPoolExecutor(args.workers) as pool:
        rows = list(pool.map(judge, jobs))
    cells = table(rows)
    print(json.dumps({"out": str(args.out), "intercepts": a, "cells": cells,
                      "chosen_q": choose(cells)}, indent=1))  # fmt: skip


if __name__ == "__main__":
    main()
