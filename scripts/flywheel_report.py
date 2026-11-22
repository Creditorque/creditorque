"""Write the committed summary of one flywheel acceptance run for the site.

    uv run python scripts/flywheel_report.py data/flywheel/runs/<run> --commit <hash>

Reads ``acceptance.json`` and ``runs.json`` as ``flywheel.run --accept`` wrote them and writes
``reports/flywheel/summary.json``: the verdict as it was written, one row per seed (a flag is
null where there was nothing to check), and the medians the records quote. The site shows this
file and recomputes nothing.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import median

from flywheel.run import DECOY_SKILL, GAP_MAX, TRUE_SKILL, factor_account

OUT = Path("reports/flywheel/summary.json")


def _stop_turn(run: dict) -> int | None:
    """The first turn (0-based) at which the run suspended any spec, or None."""
    return next((k for k, t in enumerate(run["turn_log"]) if t["suspended"]), None)


def _withdrawn_turn(run: dict, skill: str) -> int | None:
    """The first turn (0-based) at which a skill the run approved was no longer approved."""
    if skill not in run["skills_passed"]:
        return None
    log = run["turn_log"]
    first = next(k for k, t in enumerate(log) if skill in t["skills_approved"])
    return next((k for k in range(first, len(log)) if skill not in log[k]["skills_approved"]), None)


def summarize(acceptance: dict, runs: dict, commit: str) -> dict:
    world, null, stopped = runs["world"], runs["b0"], runs["stopped"]
    seeds = []
    for w, n, s in zip(world, null, stopped, strict=True):
        tr = w["trace_in_context"]
        seeds.append(
            {
                "seed": w["seed"],
                "factor_found": w["factor_passed"],
                "no_decoy": w["noise_passed"] == 0,
                "null_clean": not n["passed"],
                # None: nothing to check (no decision resolved; no factor to keep).
                "traces_on_time": (tr["found"] == tr["checked"] and tr["early"] == 0)
                if tr["checked"]
                else None,
                "net_positive": w["active_return_net"] > 0,
                "kept": not w["factor_suspended"] if w["factor_passed"] else None,
                "stopped": s["factor_suspended"],
                "true_skill": TRUE_SKILL in w["skills_passed"],
                "no_decoy_skill": DECOY_SKILL not in w["skills_passed"],
                # None: no insight fired, so no path was checked.
                "no_look_ahead": w["insight_paths"]["late"] == 0
                if w["insight_paths"]["insights"]
                else None,
                "net": w["active_return_net"],
                "gross": w["active_return_gross"],
                "cost": w["cost"],
                "false_stop_turn": _stop_turn(w) if w["factor_suspended"] else None,
                "stop_turn": _stop_turn(s) if s["factor_suspended"] else None,
                "stop_net": s["active_return_net"],
                # None: the factor opened no position in this seed, so it has no account.
                "factor_account": (own := factor_account(w)),
                "own_positive": None if own is None else own > 0,
                # In all three worlds of this seed.
                "accounts_sum": all(x["attribution_gap"] <= GAP_MAX for x in (w, n, s)),
            }
        )
    gross = sum(w["active_return_gross"] for w in world)
    return {
        "commit": commit,
        "turns": world[0]["turns"],
        "specs_per_family": world[0]["specs_judged"],
        "acceptance": acceptance,
        "median_net": median(w["active_return_net"] for w in world),
        "median_gross": median(w["active_return_gross"] for w in world),
        "cost_share_of_gross": sum(w["cost"] for w in world) / gross if gross else None,
        "median_net_cause_stops": median(s["active_return_net"] for s in stopped),
        "decisions": sum(w["decisions"] for w in world),
        # The PM's skills over all seeds: insights graded a year later and how many of them
        # were followed by a downgrade, for every skill whether approved or not.
        "skills": {
            k: {
                "approved": sum(k in w["skills_passed"] for w in world),
                # Approved, then dropped by the live check at some later turn.
                "withdrawn": sum(_withdrawn_turn(w, k) is not None for w in world),
                "insights": sum(w["skill_records"].get(k, {}).get("insights", 0) for w in world),
                "hits": sum(w["skill_records"].get(k, {}).get("hits", 0) for w in world),
            }
            for k in world[0]["skills"]
        },
        # One account per source over all seeds (ADR-0039): how many seeds it opened a
        # position in, in how many its account ended above zero after costs, and its sums.
        "accounts": {
            k: {
                "seeds": len(acc),
                "positive": sum(a["net"] > 0 for a in acc),
                "median_net": median(a["net"] for a in acc),
                "gross": sum(a["gross"] for a in acc),
                "cost": sum(a["cost"] for a in acc),
            }
            for k in sorted({k for w in world for k in w["attribution"]})
            for acc in [[w["attribution"][k] for w in world if k in w["attribution"]]]
        },
        "views": {
            "graded": sum(len(w["views"]) for w in world),
            "hits": sum(sum(w["views"].values()) for w in world),
        },
        # 1-based: the earliest turn at which any seed of the stopping world suspended.
        "earliest_stop": min(
            (k + 1 for s in stopped if (k := _stop_turn(s)) is not None), default=None
        ),
        "seeds": seeds,
    }


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("run", type=Path)
    p.add_argument("--commit", required=True, help="the commit whose code produced the run")
    args = p.parse_args()
    out = summarize(
        json.loads((args.run / "acceptance.json").read_text()),
        json.loads((args.run / "runs.json").read_text()),
        args.commit,
    )
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1) + "\n")
    print(f"{OUT}: {len(out['seeds'])} seeds, passed = {out['acceptance']['passed']}")


if __name__ == "__main__":
    main()
