"""Walking skeleton: the five stages on the mock world, one turn per quarter (Design 08 §6).

Each turn at quarter end t: Learn resolves what is due, then Know, Explore, Signal, Invest,
and Learn records the new decisions; only the clock (``kernel.turns``) moves t. Every stage
reads the world through the PIT store at t. Per seed the run prints what each stage produced
and one acceptance check on the Contexts the loop actually built: a decision made at turn k is
in its issuer's precedents at turn k + 4 and not at k + 3.

Reproduce: ``uv run python -m flywheel.run --seeds 20`` (JSON per seed; the p2 ledger of each
seed goes under ``--out``).
"""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

from common.pit import AVAILABLE_AT
from p2_research_validation.ledger import Ledger

from . import know
from .explore import Explore
from .invest import Invest
from .kernel import HORIZON_Q, turns
from .learn import Learn
from .signals import scores as signal_scores
from .store import PITStore
from .world import TRUTH, generate

START_Q = 28  # first turn: 7 years in, so Explore has 20 labelled decision dates (convention)


def run_seed(seed: int, out: Path, start_q: int = START_Q) -> dict:
    world = generate(seed)
    store = PITStore()
    store.append(world.records, at=world.records[AVAILABLE_AT].min())
    root = out / f"seed_{seed:02d}"
    if (root / "ledger.jsonl").exists():
        raise FileExistsError(f"{root} already has a ledger; use a new --out")
    calendar = world.quarter_ends
    explore = Explore(Ledger(root), f"flywheel.seed{seed}", calendar, seed)
    invest, learn = Invest(), Learn()
    log, seen = [], []  # seen[k]: decision ids in the precedents Know built at turn k
    for t in turns(calendar, start_q):
        tr = learn.resolve(store, t)
        ctx = know.contexts(store, t)
        passed = explore.run(store, t, ctx)
        sc = signal_scores(store, t, passed, calendar)
        dec = invest.run(t, sc, ctx)
        learn.record(dec, sc)
        seen.append({p.decision_id for c in ctx.values() for p in c.precedents})
        log.append({"t": str(t.date()), "contexts": len(ctx), "passed": len(passed),
                    "scores": len(sc), "decisions": [d.id for d in dec],
                    "cost": sum(d.cost for d in dec), "traces": len(tr)})  # fmt: skip
    check = trace_timing(log, seen)
    for r in log:
        r["decisions"] = len(r["decisions"])
    return summary(world, explore, learn, log) | {"trace_in_context": check}


def trace_timing(log: list[dict], seen: list[set[str]]) -> dict:
    """Acceptance: each decision of turn k whose turn k + 4 ran is in Know's precedents at turn
    k + 4 (``found``) and was not at turn k + 3 (``early``)."""
    h = HORIZON_Q
    due = [(k, d) for k, r in enumerate(log[:-h]) for d in r["decisions"]]
    return {
        "checked": len(due),
        "found": sum(d in seen[k + h] for k, d in due),
        "early": sum(d in seen[k + h - 1] for k, d in due),
    }


def summary(world, explore: Explore, learn: Learn, log: list) -> dict:
    rep = explore.report
    passed = [{"field": s.field, "transform": s.transform} for s in explore.passed]
    name = {sid: f"{r['transform']}:{r['field']}" for sid, r in rep.items()}
    return {
        "seed": world.seed,
        "turns": len(log),
        "specs_judged": len(rep),
        "passed": passed,
        "factor_passed": any(p["field"] == TRUTH.factor for p in passed),
        "noise_passed": sum(p["field"] != TRUTH.factor for p in passed),
        "scores": sum(r["scores"] for r in log),
        "decisions": sum(r["decisions"] for r in log),
        "traces": len(learn.traces),
        "cost": round(sum(r["cost"] for r in log), 6),
        "realized_brier": {name[k]: v for k, v in learn.realized_brier().items()},
        "turn_log": log,
    }


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--seeds", type=int, default=1)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
    p.add_argument("--out", type=Path, default=Path("data/flywheel/runs") / stamp)
    args = p.parse_args()
    print(json.dumps([run_seed(s, args.out) for s in range(args.seeds)], indent=1))


if __name__ == "__main__":
    main()
