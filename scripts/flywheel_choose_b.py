"""Choose the mock world's cause strength b so the planted cause is plainly detectable (step 3).

F68-F71 showed that at b = 2 Explore's p2 judgement finds the real factor in well under 38 of
40 seeds, and that the limit is the size of the effect against a strict test, not a bug. The
mock world's job is to be a detectable answer key for a demonstration, so the fix is a world
revision, not a change to p2. Seeds 100-139 (disjoint from the acceptance seeds 0-19), judging
quarter 28, 200 issuers, the intercept re-solved at each b for 5% annual downgrades.

Decision rule, fixed before the run: the smallest b in {4, 5, 6} where the real factor passes in
>= 38 of 40 seeds and decoys in <= 5% of trials. None: report and stop.

Reproduce: ``uv run python scripts/flywheel_choose_b.py`` (JSON to stdout and result.json).
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

from flywheel_evaluator_power import intercept, judge  # same directory

SEEDS = range(100, 140)
BS = (4.0, 5.0, 6.0)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
    p.add_argument("--out", type=Path, default=Path("data/flywheel/choose_b") / stamp)
    p.add_argument("--workers", type=int, default=8)
    args = p.parse_args()
    a = {b: intercept(b) for b in BS}
    jobs = [(28, 200, b, a[b], s, str(args.out)) for b in BS for s in SEEDS]
    with ProcessPoolExecutor(args.workers) as pool:
        rows = list(pool.map(judge, jobs))
    cells = []
    for b in BS:
        r = [x for x in rows if x["b"] == b]
        cells.append({
            "b": b, "a": a[b], "seeds": len(r), "factor_pass": sum(x["factor"] for x in r),
            "decoy_rate": round(sum(x["decoys"] for x in r) / (20 * len(r)), 4),
        })  # fmt: skip
    ok = [c["b"] for c in cells if c["factor_pass"] >= 38 and c["decoy_rate"] <= 0.05]
    result = {"out": str(args.out), "cells": cells, "chosen_b": min(ok) if ok else None}
    (args.out / "result.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
