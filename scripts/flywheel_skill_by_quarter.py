"""Why does a longer history not give Explore's p2 judgement power? (step 3, diagnosis after F70)

F70 judged 80-quarter worlds at quarters 28, 44, 60 and 76 (12 to 60 test dates) and the real
factor passed in 17, 11, 14 and 26 of 40 seeds at b = 2: more test dates did not buy power, and
not monotonically. This script re-judges the same worlds (seeds 100-139, b = 2, 200 issuers,
the unchanged Explore code path) and keeps, for the change spec of the factor (the transform
the world's cause acts on), the walk-forward Brier skill against both references, their 95%
intervals, the raw and BH p-values and the verdict. Beside each judgement it computes the
in-sample ceiling at that quarter: a logit fit on every labelled change-spec row, scored on the
same rows against their pooled rate (outside p2, no trial: a bound, not a judgement).

Decision rule, fixed before the first run. Per judging quarter take the medians over seeds of
the change spec's walk-forward skill ``bss``, of its interval width (high minus low, caller's
reference), and of the ceiling.
1. ``skill erodes``: median ``bss`` at q76 is below 0.75 x its median at q28, or the median
   ceiling at q76 is below 0.75 x its q28 value. The signal itself weakens with history; the
   next step looks for why in the world or the kernel.
2. ``width does not shrink``: not 1, and the median width at q76 is above 0.75 x its q28 value
   (pure sampling error predicts sqrt(12/60) = 0.45). The interval does not use the extra test
   dates; the next lever is p2's interval (an ADR).
3. ``noise``: neither. Skill is stable and the interval narrows as sampling error predicts, so
   the gap to 38 of 40 is the size of the effect against the precision of a Brier-skill test,
   and the non-monotone pass counts are read against their binomial spread. The next decision
   is between a world revision and a p2 statistic change, argued in an ADR.

Seeds are disjoint from the acceptance seeds 0-19. Every judgement is a new trial in its own
ledger under ``--out``. Reproduce: ``uv run python scripts/flywheel_skill_by_quarter.py``.
"""

from __future__ import annotations

import argparse
import json
from concurrent.futures import ProcessPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

import flywheel.explore as explore
from common.pit import AVAILABLE_AT
from flywheel.kernel import fit_logit, panel, predict
from flywheel.store import PITStore
from flywheel.world import TRUTH, Truth, generate
from p2_research_validation.ledger import Ledger

SEEDS = range(100, 140)
N_QUARTERS = 80
QS = (28, 44, 60, 76)
B2 = Truth(a=-4.83, b=2.0)  # the world this measurement ran on, before ADR-0029 set b = 6
EVALUATE = explore.evaluate_signal  # the original, wrapped once per judgement below


def ceiling(store: PITStore, t, calendar) -> float:
    """In-sample Brier skill of the change spec on every row labelled by ``t``."""
    d = panel(store.as_of(t), TRUTH.factor, "change", t, calendar)
    y, x = d["label"].to_numpy(float), d["x"].to_numpy()
    fit = predict(fit_logit(x, y), x)
    return float(1 - ((fit - y) ** 2).mean() / ((y.mean() - y) ** 2).mean())


def judge(args: tuple) -> dict:
    q, seed, out = args
    seen: dict[str, object] = {}

    def capture(result, trial_id, ledger, **kw):
        ev = EVALUATE(result, trial_id, ledger, **kw)
        seen[trial_id] = ev  # pass 2 overwrites pass 1: the whole-family judgement is kept
        return ev

    explore.evaluate_signal = capture
    world = generate(seed, n_quarters=N_QUARTERS, truth=B2)
    store = PITStore()
    store.append(world.records, at=world.records[AVAILABLE_AT].min())
    root = Path(out) / f"q{q}" / f"seed_{seed}"
    if (root / "ledger.jsonl").exists():
        raise FileExistsError(f"{root} already has a ledger; use a new --out")
    t = world.quarter_ends[q]
    ex = explore.Explore(Ledger(root), f"skillq.q{q}.seed{seed}", world.quarter_ends, seed)
    passed = ex.run(store, t, {})
    if len(ex.report) != 22:
        raise RuntimeError(f"{root}: judged {len(ex.report)} specs, expected 22")
    sid = next(
        k for k, r in ex.report.items()
        if r["field"] == TRUTH.factor and r["transform"] == "change"
    )  # fmt: skip
    m, v = seen[sid].metrics, seen[sid].verdict
    return {
        "q": q, "seed": seed,
        "factor": any(p.field == TRUTH.factor for p in passed),
        "change_pass": v.verdict == "PASS",
        "bss": m["bss"], "bss_ci": m["bss_ci"],
        "bss_p2": m["bss_vs_past_base_rate"], "bss_p2_ci": m["bss_vs_past_base_rate_ci"],
        "p_value": m["p_value"], "p_value_bh": m["p_value_bh"], "reasons": v.reasons,
        "ceiling": ceiling(store, t, world.quarter_ends),
    }  # fmt: skip


def summary(rows: list[dict]) -> dict:
    cells = []
    for q in QS:
        r = [x for x in rows if x["q"] == q]
        bss = np.array([x["bss"] for x in r])
        width = np.array([x["bss_ci"][1] - x["bss_ci"][0] for x in r])
        k, n = sum(x["factor"] for x in r), len(r)
        cells.append({
            "q": q, "test_dates": q - 16, "seeds": n, "factor_pass": k,
            "change_pass": sum(x["change_pass"] for x in r),
            "pass_sd": round(float(np.sqrt(k * (n - k) / n)), 2),  # binomial sd of the count
            "bss_median": float(np.median(bss)), "bss_mean": float(bss.mean()),
            "bss_sd": float(bss.std(ddof=1)), "width_median": float(np.median(width)),
            "ceiling_median": float(np.median([x["ceiling"] for x in r])),
            "low_le_0": sum(x["bss_ci"][0] <= 0 or x["bss_p2_ci"][0] <= 0 for x in r),
            "bh_ge_05": sum(x["p_value_bh"] >= 0.05 for x in r),
        })  # fmt: skip
    first, last = cells[0], cells[-1]
    if (
        last["bss_median"] < 0.75 * first["bss_median"]
        or last["ceiling_median"] < 0.75 * first["ceiling_median"]
    ):
        decision = "skill erodes"
    elif last["width_median"] > 0.75 * first["width_median"]:
        decision = "width does not shrink"
    else:
        decision = "noise"
    return {"cells": cells, "decision": decision}


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
    p.add_argument("--out", type=Path, default=Path("data/flywheel/skillq") / stamp)
    p.add_argument("--workers", type=int, default=8)
    args = p.parse_args()
    jobs = [(q, s, str(args.out)) for q in QS for s in SEEDS]
    with ProcessPoolExecutor(args.workers) as pool:
        rows = list(pool.map(judge, jobs))
    result = {"out": str(args.out), **summary(rows)}
    (args.out / "rows.json").write_text(json.dumps(rows, indent=1, default=str))
    (args.out / "result.json").write_text(json.dumps(result, indent=1))
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
