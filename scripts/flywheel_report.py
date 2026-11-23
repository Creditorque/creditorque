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

from flywheel import signals as forge
from flywheel.invest import THEME_CAP
from flywheel.run import (
    CAP_ROOM,
    DECOY_EVENT,
    DECOY_SKILL,
    GAP_MAX,
    TRUE_EVENT,
    TRUE_SKILL,
    factor_account,
    teams_complete,
)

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


def theme_weight(run: dict) -> float:
    """The largest theme weight the run's book held at any turn."""
    return max((t["theme_weight"] for t in run["turn_log"]), default=0.0)


def capped_share(run: dict) -> float:
    """The share of the run's turns in which the theme limit scaled a target."""
    log = run["turn_log"]
    return sum(t["theme_capped"] for t in log) / len(log)


def names(run: dict) -> set[str]:
    """The recipes the run approved, as ``transform:field``."""
    return {f"{p['transform']}:{p['field']}" for p in run["passed"]}


def dropped(run: dict) -> set[str]:
    """The approved recipes the live check withdrew at any turn, as ``transform:field``."""
    ids = {i for t in run["turn_log"] for i in t["suspended"]}
    return {f"{r['transform']}:{r['field']}" for r in forge.recipes() if forge.recipe_id(r) in ids}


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
                # ADR-0040: the spread-change and the tone recipe both approved in this seed.
                "spread_found": w["spread_passed"],
                "tone_found": w["tone_passed"],
                "inputs_found": w["spread_passed"] and w["tone_passed"],
                # ADR-0041: the four teams complete in all three worlds of this seed; the
                # Studio's hypothesis on the real published theme approved, the decoy not.
                "teams_complete": (whole := all(teams_complete(x) for x in (w, n, s))),
                "event_found": TRUE_EVENT in w["events_passed"],
                "no_decoy_event": DECOY_EVENT not in w["events_passed"],
                "studio_ok": whole and TRUE_EVENT in w["events_passed"],
                # ADR-0042: the largest theme weight over the three worlds of this seed is
                # inside the cap; and whether the limit scaled a target in the world's run
                # (the condition asks that of at least one seed, not of each).
                "theme_weight": (held := max(theme_weight(x) for x in (w, n, s))),
                "cap_ok": held <= THEME_CAP + CAP_ROOM,
                "cap_bound": capped_share(w) > 0,
            }
        )
    gross = sum(w["active_return_gross"] for w in world)
    return {
        "commit": commit,
        "turns": world[0]["turns"],
        "specs_per_family": world[0]["specs_judged"],
        "acceptance": acceptance,
        "gross": gross,  # the book's active return before costs, summed over the seeds
        "median_net": median(w["active_return_net"] for w in world),
        "median_gross": median(w["active_return_gross"] for w in world),
        "cost_share_of_gross": sum(w["cost"] for w in world) / gross if gross else None,
        "median_net_cause_stops": median(s["active_return_net"] for s in stopped),
        "decisions": sum(w["decisions"] for w in world),
        # ADR-0042: the cap, and the share of turns in which the limit scaled a target
        # (median over the seeds; also where the leverage cause stops).
        "theme_cap": THEME_CAP,
        "capped_turns": median(capped_share(w) for w in world),
        "capped_turns_cause_stops": median(capped_share(s) for s in stopped),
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
        # Every recipe approved in any seed: in how many seeds, and in how many of those the
        # live check later withdrew it although its cause held (ADR-0040).
        "recipes": {
            k: {
                "approved": sum(k in names(w) for w in world),
                "withdrawn": sum(k in dropped(w) for w in world),
                "withdrawn_cause_stops": sum(k in dropped(s) for s in stopped),
                "approved_cause_stops": sum(k in names(s) for s in stopped),
            }
            for k in sorted({k for w in world for k in names(w)})
        },  # fmt: skip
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
        # The Studio's teams (ADR-0041): trials a seed, and per event hypothesis and per
        # question, how many seeds approved it (also where the leverage cause stops).
        "teams": {
            k: {"agents": t["agents"], "trials": t["registered"]}
            for k, t in world[0]["teams"].items()
        },
        "events": {
            k: {
                "approved": sum(k in w["events_passed"] for w in world),
                "approved_cause_stops": sum(k in s["events_passed"] for s in stopped),
                "approved_no_cause": sum(k in n["events_passed"] for n in null),
            }
            for k in world[0]["events"]
        },
        "answers": {
            k: {
                "question": world[0]["answers"][k]["question"],
                "yes": sum(w["answers"][k]["approved"] for w in world),
                "yes_cause_stops": sum(s["answers"][k]["approved"] for s in stopped),
                "yes_no_cause": sum(n["answers"][k]["approved"] for n in null),
            }
            for k in world[0]["answers"]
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
