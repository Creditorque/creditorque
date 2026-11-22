"""The loop on the mock world, one turn per quarter (Design 08 §6, order of ADR-0037).

Each turn at quarter end t: Outcomes (``learn``) resolves what is due; the Knowledge Engine
(``know``) builds the contexts and each spec's live record; the Autonomous Agent Studio
(``explore``) judges new specs on the forecast history the Signal Forge (``signals``) makes
for them and withdraws a spec whose live record says stop; the Forge scores the approved
recipes; Systematic Credit (``invest``) decides; Outcomes records the new decisions. Only the
clock (``kernel.turns``) moves t, and every stage reads the world through the PIT store at t.
Per seed the run prints what each stage produced and one acceptance check on the Contexts the
loop actually built: a decision made at turn k is in its issuer's precedents at turn k + 4
and not at k + 3.

``--accept`` runs the acceptance test (ADR-0034, ADR-0035, step 4e): the same seeds on the
world, on a world with no cause (b = 0, intercept re-solved for 5% annual downgrades) and on a
world whose cause stops at the first turn, and prints the verdict.
``--agent llm`` swaps the scripted Idea agent for the ``claude -p`` one (ADR-0030).
``--stopped`` runs only the world whose cause stops and ``--no-suspend`` switches the
withdrawal off: together they are the control arm that measures what withdrawing saves.

Reproduce: ``uv run python -m flywheel.run --seeds 20`` (JSON per seed; the ledger of each
seed goes under ``--out``); ``uv run python -m flywheel.run --seeds 20 --accept [--agent llm]``.
"""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from functools import partial
from multiprocessing import Pool
from pathlib import Path

from . import know
from . import signals as forge
from .explore import Explore, idea_agent
from .idea import llm_idea_agent
from .invest import Invest
from .judge import Ledger
from .kernel import HORIZON_Q, turns
from .learn import Learn
from .pit import AVAILABLE_AT
from .store import PITStore
from .world import NO_CAUSE_A, TRUTH, Truth, generate

# ADR-0034: the judge counts evidence in blocks of one label horizon and cannot pass a spec
# with fewer than 6, so the first turn is quarter 68: 13 or 14 blocks at the first judgement.
# The world is 112 quarters (80 until step 4e): 44 turns, so the scores of 40 decision dates
# resolve inside the run and a spec's live record reaches 10 blocks.
N_QUARTERS = 112
START_Q = 68
FACTOR_MIN = 13  # of 20 seeds: a demonstration bar, kept from the first acceptance record
DECOY_MAX = 0.10  # decoys as a share of all passes: the rate Benjamini-Hochberg controls
NULL_SEEDS_MAX = 2  # of 20 seeds of the b = 0 world that pass any spec
PNL_MIN = 13  # of 20 seeds whose active return after costs is above zero (ADR-0035)
# No cause at all, and a cause that stops at the first turn (step 4e).
NULL_TRUTH = Truth(a=NO_CAUSE_A, b=0.0)
STOP_TRUTH = Truth(stop_q=START_Q)
SUSPEND_MAX = 2  # of 20 seeds of the world that suspend the factor at any turn (false stops)
SUSPEND_MIN = 13  # of 20 seeds of the world whose cause stops that suspend the factor


AGENTS = {"scripted": idea_agent, "llm": llm_idea_agent}


def run_seed(
    seed: int,
    out: Path,
    start_q: int = START_Q,
    truth: Truth = TRUTH,
    agent=idea_agent,
    n_quarters: int = N_QUARTERS,
    suspend: bool = True,
) -> dict:
    """``suspend=False`` is the control arm: the Studio never sees the live record, so no
    spec is withdrawn (the record is still built and logged)."""
    world = generate(seed, n_quarters=n_quarters, truth=truth)
    store = PITStore()
    store.append(world.records, at=world.records[AVAILABLE_AT].min())
    root = out / f"seed_{seed:02d}"
    if (root / "ledger.jsonl").exists():
        raise FileExistsError(f"{root} already has a ledger; use a new --out")
    calendar = world.quarter_ends
    explore = Explore(Ledger(root), f"flywheel.seed{seed}", calendar, seed, agent)
    invest, learn = Invest(), Learn()
    log, seen = [], []  # seen[k]: decision ids in the precedents Know built at turn k
    for t in turns(calendar, start_q):
        tr = learn.resolve(store, t)
        ctx = know.contexts(store, t)
        recs = know.spec_records(store, t)
        approved = explore.run(store, t, ctx, recs if suspend else {})
        sc = [s for p in approved for s in forge.score(store, p.recipe, t, calendar)]
        dec = invest.run(t, sc, ctx)
        learn.record(dec, sc)
        seen.append({p.decision_id for c in ctx.values() for p in c.precedents})
        log.append({"t": str(t.date()), "contexts": len(ctx), "passed": len(explore.passed),
                    "scores": len(sc), "decisions": [d.id for d in dec],
                    "cost": sum(d.cost for d in dec), "traces": len(tr),
                    "suspended": explore.withdrawn,
                    "live_blocks": max((len(r.blocks) for r in recs.values()), default=0),
                    "active_return": learn.gross[-1]})  # fmt: skip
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
        "noise_judged": sum(r["field"] != TRUTH.factor for r in rep.values()),
        "passed": passed,
        "factor_passed": any(p["field"] == TRUTH.factor for p in passed),
        # Counted over every turn: a withdrawal never lifts, and one that did would still count.
        "factor_suspended": any(
            rep[i]["field"] == TRUTH.factor for r in log for i in r["suspended"]
        ),
        "noise_passed": sum(p["field"] != TRUTH.factor for p in passed),
        "scores": sum(r["scores"] for r in log),
        "decisions": sum(r["decisions"] for r in log),
        "traces": len(learn.traces),
        "cost": round(sum(r["cost"] for r in log), 6),
        "active_return_gross": round(sum(learn.gross), 6),
        "active_return_net": round(learn.active_return_net(), 6),
        "realized_brier": {name[k]: v for k, v in learn.realized_brier().items()},
        "turn_log": log,
    }


def accept(runs: list[dict], null_runs: list[dict], stop_runs: list[dict]) -> dict:
    """The acceptance test of ADR-0034, ADR-0035 and step 4e over the seeds in ``runs`` (the
    world), ``null_runs`` (no cause) and ``stop_runs`` (the cause stops at the first turn)."""
    n = len(runs)
    factor = sum(r["factor_passed"] for r in runs)
    passes = sum(len(r["passed"]) for r in runs)
    # Decoys among everything that passed (0 when nothing passed), counted per family result.
    noise = sum(r["noise_passed"] for r in runs) / passes if passes else 0.0
    null = sum(bool(r["passed"]) for r in null_runs)
    found = sum(r["trace_in_context"]["found"] for r in runs)
    checked = sum(r["trace_in_context"]["checked"] for r in runs)
    early = sum(r["trace_in_context"]["early"] for r in runs)
    paid = sum(r["active_return_net"] > 0 for r in runs)
    false_stops = sum(r["factor_suspended"] for r in runs)
    stops = sum(r["factor_suspended"] for r in stop_runs)
    conditions = {
        f"factor >= {FACTOR_MIN} / 20": factor >= FACTOR_MIN * n / 20,
        f"decoys <= {DECOY_MAX:.0%} of passes": noise <= DECOY_MAX,
        f"b = 0 seeds with a pass <= {NULL_SEEDS_MAX} / 20": null <= NULL_SEEDS_MAX * n / 20,
        "traces at t+4, none at t+3": found == checked and early == 0,
        f"active return after costs > 0 in >= {PNL_MIN} / 20": paid >= PNL_MIN * n / 20,
        f"factor suspended in <= {SUSPEND_MAX} / 20": false_stops <= SUSPEND_MAX * n / 20,
        f"cause stops: factor suspended in >= {SUSPEND_MIN} / 20": stops >= SUSPEND_MIN * n / 20,
    }
    return {
        "seeds": n, "factor_passed": factor, "decoy_share_of_passes": round(noise, 4),
        "null_seeds_with_a_pass": null, "traces": {"checked": checked, "found": found,
        "early": early}, "seeds_with_positive_active_return": paid,
        "seeds_with_factor_suspended": false_stops,
        "cause_stops_seeds_with_factor_suspended": stops,
        "conditions": conditions, "passed": all(conditions.values()),
    }  # fmt: skip


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--seeds", type=int, default=1)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
    p.add_argument("--out", type=Path, default=Path("data/flywheel/runs") / stamp)
    p.add_argument("--accept", action="store_true", help="also run b = 0 and print the verdict")
    p.add_argument("--agent", choices=AGENTS, default="scripted", help="the Idea agent")
    p.add_argument("--workers", type=int, default=8, help="seeds run in parallel")
    p.add_argument("--stopped", action="store_true", help="the world whose cause stops")
    p.add_argument("--no-suspend", action="store_true", help="control: no spec is suspended")
    args = p.parse_args()
    if args.accept and args.seeds != 20:
        p.error("--accept is defined on seeds 0-19: use --seeds 20")
    if args.accept and (args.stopped or args.no_suspend):
        p.error("--accept runs its own three worlds with suspension on")
    # The agent is asked once, here: every seed and both worlds judge the same family, also
    # when the LLM agent's cache is cold and the seeds run in parallel.
    agent = partial(list, AGENTS[args.agent]())
    with Pool(args.workers) as pool:  # seeds are independent worlds
        one = partial(
            run_seed,
            out=args.out,
            agent=agent,
            truth=STOP_TRUTH if args.stopped else TRUTH,
            suspend=not args.no_suspend,
        )
        runs = pool.map(one, range(args.seeds))
        null = (
            pool.map(
                partial(run_seed, out=args.out / "null", truth=NULL_TRUTH, agent=agent),
                range(args.seeds),
            )
            if args.accept
            else []
        )
        stopped = (
            pool.map(
                partial(run_seed, out=args.out / "stopped", truth=STOP_TRUTH, agent=agent),
                range(args.seeds),
            )
            if args.accept
            else []
        )
    if not args.accept:
        print(json.dumps(runs, indent=1))
        return
    verdict = accept(runs, null, stopped)
    (args.out / "acceptance.json").write_text(json.dumps(verdict, indent=1))
    # Per-seed summaries, so which specs passed can be read later without rerunning a trial.
    (args.out / "runs.json").write_text(
        json.dumps({"world": runs, "b0": null, "stopped": stopped}, default=str)
    )
    print(json.dumps(verdict, indent=1))


if __name__ == "__main__":
    main()
