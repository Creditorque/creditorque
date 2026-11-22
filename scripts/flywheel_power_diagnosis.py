"""Why Explore's p2 judgement rejects the real factor (step 3, diagnosis after F68).

F68 found no setting in the grid where the real factor passes in >= 38 of 40 seeds. This
script re-judges the same worlds (seeds 100-139, judging quarter 28, n in {200, 400},
b in {2, 3}) through the unchanged Explore code path and keeps, for both factor specs
(level and change of the factor), what the ledger does not store: the two Brier skill
intervals (against the caller's reference and against p2's past base rate), the
Benjamini-Hochberg result, the check statuses and the verdict reasons.

Classification, fixed before the first run. For each seed whose factor did not pass, take
the factor spec with the smaller BH-adjusted p-value and name the first gate it fails:
1. ``check``: a bias check failed or capped the verdict;
2. ``score``: the point Brier skill is <= 0 against either reference;
3. ``interval``: both point skills are > 0 but the lower end of either 95% interval is <= 0
   (also recorded: which reference's interval binds);
4. ``bh``: both intervals exclude zero but Benjamini-Hochberg across the 22 specs does not
   reject.
Decision: the class holding the majority of failures across the b = 2 cells names the one
gate the next change targets. If no class holds a majority, report that and stop.

Known defect (F69): "smaller BH p" has no tie-break. Most failures tie at BH p = 1 and fall to
the level spec, so the decision above reads "score" where the change spec, which the world's
cause acts on, fails on interval width. Kept as run so the recorded result reproduces.

``--ceiling`` prints the in-sample ceiling that F69 sets beside the walk-forward skill (no
trials: it fits and scores outside p2, as a bound, not a judgement).

Every judgement is a new trial in its own ledger under ``--out``. Seeds are disjoint from the
acceptance seeds 0-19. Reproduce: ``uv run python scripts/flywheel_power_diagnosis.py``.
"""

from __future__ import annotations

import argparse
import json
import math
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
from flywheel_evaluator_power import intercept  # same directory

import flywheel.explore as explore
from common.pit import AVAILABLE_AT
from flywheel.kernel import fit_logit, panel, predict
from flywheel.store import PITStore
from flywheel.world import TRUTH, Truth, generate
from p2_research_validation.ledger import Ledger

SEEDS = range(100, 140)
Q = 28
NS = (200, 400)
BS = (2.0, 3.0)
B2 = Truth(a=-4.83, b=2.0)  # the world this measurement ran on, before ADR-0029 set b = 6
EVALUATE = explore.evaluate_signal  # the original, wrapped once per judgement below


def judge(args: tuple) -> dict:
    n, b, a, seed, out = args
    seen: dict[str, object] = {}

    def capture(result, trial_id, ledger, **kw):
        ev = EVALUATE(result, trial_id, ledger, **kw)
        seen[trial_id] = ev  # pass 2 overwrites pass 1: the whole-family judgement is kept
        return ev

    explore.evaluate_signal = capture
    world = generate(seed, n_issuers=n, truth=Truth(a=a, b=b))
    store = PITStore()
    store.append(world.records, at=world.records[AVAILABLE_AT].min())
    root = Path(out) / f"n{n}_b{b:g}" / f"seed_{seed}"
    if (root / "ledger.jsonl").exists():
        raise FileExistsError(f"{root} already has a ledger; use a new --out")
    ex = explore.Explore(Ledger(root), f"diag.n{n}.b{b:g}.seed{seed}", world.quarter_ends, seed)
    passed = ex.run(store, world.quarter_ends[Q], {})
    if len(ex.report) != 22:
        raise RuntimeError(f"{root}: judged {len(ex.report)} specs, expected 22")
    specs = {}
    for sid, rep in ex.report.items():
        if rep["field"] != TRUTH.factor:
            continue
        ev = seen[sid]
        m = ev.metrics
        specs[rep["transform"]] = {
            "verdict": ev.verdict.verdict,
            "bss": m["bss"], "bss_ci": m["bss_ci"],
            "bss_p2": m["bss_vs_past_base_rate"], "bss_p2_ci": m["bss_vs_past_base_rate_ci"],
            "p_value": m["p_value"], "p_value_bh": m["p_value_bh"],
            "checks": {c.name: c.status for c in ev.checks},
            "reasons": ev.verdict.reasons,
        }  # fmt: skip
    factor = any(p.field == TRUTH.factor for p in passed)
    return {"n": n, "b": b, "seed": seed, "factor": factor, "specs": specs,
            "gate": None if factor else gate(specs)}  # fmt: skip


def gate(specs: dict) -> dict:
    """The classification rule in the module docstring."""
    s = min(specs.values(), key=lambda v: v["p_value_bh"])
    if any(st == "FAIL" for st in s["checks"].values()) or any(
        r.startswith("capped") for r in s["reasons"]
    ):
        return {"class": "check"}
    vals = [s["bss"], s["bss_p2"], s["bss_ci"][0], s["bss_p2_ci"][0]]
    if not all(math.isfinite(v) for v in vals):
        return {"class": "undefined"}  # p2 rejects an undefined bound; none in the F69 run
    if s["bss"] <= 0 or s["bss_p2"] <= 0:
        return {"class": "score"}
    low, low_p2 = s["bss_ci"][0], s["bss_p2_ci"][0]
    if low <= 0 or low_p2 <= 0:
        binds = "both" if low <= 0 and low_p2 <= 0 else ("caller" if low <= 0 else "past_rate")
        return {"class": "interval", "binds": binds}
    return {"class": "bh"}


def summary(rows: list[dict]) -> dict:
    cells = []
    for n in NS:
        for b in BS:
            r = [x for x in rows if (x["n"], x["b"]) == (n, b)]
            fails = [x["gate"] for x in r if x["gate"]]
            cells.append({
                "n": n, "b": b, "factor_pass": sum(x["factor"] for x in r), "seeds": len(r),
                "gates": dict(Counter(g["class"] for g in fails)),
                "interval_binds": dict(Counter(g.get("binds") for g in fails if "binds" in g)),
            })  # fmt: skip
    b2 = Counter(x["gate"]["class"] for x in rows if x["gate"] and x["b"] == 2.0)
    total = sum(b2.values())
    top, k = b2.most_common(1)[0] if b2 else (None, 0)
    return {"cells": cells, "b2_gates": dict(b2),
            "decision": top if total and k > total / 2 else None}  # fmt: skip


def ceiling(seed: int) -> dict:
    """In-sample Brier skill of the change spec at quarter 28 (200 issuers, b = 2): a logit fit
    on every labelled row, scored on the same rows against their pooled downgrade rate. An upper
    bound on what the walk-forward test can find, set beside that test's own skill."""
    world = generate(seed, truth=B2)
    store = PITStore()
    store.append(world.records, at=world.records[AVAILABLE_AT].min())
    t = world.quarter_ends[Q]
    d = panel(store.as_of(t), TRUTH.factor, "change", t, world.quarter_ends)
    y, x = d["label"].to_numpy(float), d["x"].to_numpy()
    fit = predict(fit_logit(x, y), x)
    r = explore.signal_result(d)
    oos = r.predictions.merge(r.labels, on=["decision_at", "entity_id"])
    return {
        "seed": seed,
        "in_sample": 1 - ((fit - y) ** 2).mean() / ((y.mean() - y) ** 2).mean(),
        "walk_forward": 1 - ((oos["score"] - oos["label"]) ** 2).mean()
        / ((oos["ref"] - oos["label"]) ** 2).mean(),
        "test_dates": oos["decision_at"].nunique(),
    }  # fmt: skip


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
    p.add_argument("--out", type=Path, default=Path("data/flywheel/diagnosis") / stamp)
    p.add_argument("--workers", type=int, default=8)
    p.add_argument(
        "--ceiling", action="store_true", help="only the in-sample ceiling, seeds 100-119"
    )
    args = p.parse_args()
    if args.ceiling:
        rows = [ceiling(s) for s in range(100, 120)]
        med = {k: float(np.median([r[k] for r in rows])) for k in ("in_sample", "walk_forward")}
        print(json.dumps({"median": med, "rows": rows}, indent=1))
        return
    a = {b: (B2.a if b == B2.b else intercept(b)) for b in BS}
    jobs = [(n, b, a[b], s, str(args.out)) for n in NS for b in BS for s in SEEDS]
    with ProcessPoolExecutor(args.workers) as pool:
        rows = list(pool.map(judge, jobs))
    (args.out / "rows.json").write_text(json.dumps(rows, indent=1, default=str))
    print(json.dumps({"out": str(args.out), **summary(rows)}, indent=1))


if __name__ == "__main__":
    main()
