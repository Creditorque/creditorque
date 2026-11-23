"""Write the committed walk-through of one market of a flywheel acceptance run for the site.

    uv run python scripts/flywheel_demo.py data/flywheel/runs/<run> --commit <hash> [--seed 0]

One simulated market, stage by stage: what the world plants, what Explore judged, how the
passed signal's scores turned out, what the PM's skills did, the book's active return with
and without the leverage cause stopping, the account of each source (ADR-0039), and what the
Forge reads besides financials: one text with its tone and its masked form (ADR-0040).
Without ``--seed`` the market is the first of the run in which the factor was found and the
PM's true skill approved, and whose version with the cause switched off approved the factor
too. Explore and the
per-turn numbers are read from the run's own output; the world and the scores are regenerated
from the same seed with the flywheel's own functions. The site shows this file
(``reports/flywheel/demo.json``) and recomputes nothing.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from flywheel import know, pm
from flywheel import signals as forge
from flywheel.explore import SUSPEND_AFTER
from flywheel.invest import COST, ENTER_EDGE, EXIT_EDGE, MAX_TURNOVER, THEME_CAP
from flywheel.judge import P_PASS, benjamini_hochberg
from flywheel.kernel import HORIZON_Q, TARGET, labels, panel, turns
from flywheel.pit import AVAILABLE_AT
from flywheel.run import N_QUARTERS, START_Q, TRUE_EVENT, TRUE_SKILL
from flywheel.signals import TEST_DATES
from flywheel.store import PITStore
from flywheel.teams import CATALOGUE, PICKED, TEAMS
from flywheel.world import EVENT, SPREAD, TEXT, TRUTH, caused, generate

OUT = Path("reports/flywheel/demo.json")
BANDS = (0.0, 0.05, 0.10, 0.20, 1.0)  # score bands of the calibration chart (display only)
GROUPS = 5  # issuers sorted into fifths by a field's 4-quarter change


def rate_by_group(rows: pd.DataFrame) -> list[float]:
    """Share of rows with the event in each fifth of ``x``, lowest fifth first, the fifths
    formed within each decision date."""
    by_date = rows.groupby("decision_at")["x"]
    position = (by_date.rank(method="first") - 1) / by_date.transform("size")  # in [0, 1)
    group = (position * GROUPS).astype(int)
    return [round(float(v), 4) for v in rows.groupby(group)["label"].mean()]


def label(field: str, transform: str) -> str:
    """A recipe's name for a reader: what it reads, then how."""
    what = {TRUTH.factor: "net leverage", SPREAD: "spread", TEXT: "text"}.get(
        field, field.replace("field_", "decoy ")
    )
    return f"{what} · {transform}"


def forge_block(world, live: dict) -> dict:
    """What the Forge reads besides financials, in this market: the text with the worst tone
    at the first turn, as written and as masked, and the masked check over every text."""
    r = world.records
    first = world.quarter_ends[START_Q]
    texts = r[(r["field"] == TEXT) & (r["period_end"] == first)]
    if texts.empty:
        raise SystemExit("this market has no text at the first turn")
    row = texts.loc[texts["value"].map(forge.tone).idxmax()]
    made = forge.recipes()
    family = lambda f: "spread" if f == SPREAD else "text" if f == TEXT else "financials"  # noqa: E731
    return {
        "families": {
            k: {
                "recipes": sum(family(x["field"]) == k for x in made),
                "follow_the_cause": sum(
                    family(x["field"]) == k and caused(x["field"], x["transform"]) for x in made
                ),
            }
            for k in ("financials", "spread", "text")
        },  # fmt: skip
        "text": {
            "issuer": row["issuer"],
            "day": str(first.date()),
            "as_written": row["value"],
            "masked": forge.mask(row["value"]),
            "tone": forge.tone(row["value"]),
            "tone_masked": forge.tone(forge.mask(row["value"])),
            "words": int(forge.length(row["value"])),
        },  # fmt: skip
        "texts": live["texts"],
        "masked_tone_gap": live["masked_tone_gap"],
    }


def score_bands(scored: pd.DataFrame) -> list[dict]:
    """Per band of the score: how many scores fell in it and how many were followed by the
    event within the label window."""
    out = []
    for lo, hi in zip(BANDS, BANDS[1:], strict=False):
        g = scored[(scored["p"] >= lo) & (scored["p"] < hi)]
        out.append(
            {
                "lo": lo,
                "hi": hi,
                "n": int(len(g)),
                "share": round(len(g) / len(scored), 4),
                "rate": round(float(g["label"].mean()), 4) if len(g) else None,
            }
        )
    return out


def candidates(ledger: Path) -> list[dict]:
    """Every trial of the run's family as the judge left it, with Benjamini-Hochberg applied
    across the family again (the ledger keeps the raw p-value)."""
    events = [json.loads(x) for x in ledger.read_text().splitlines() if x.strip()]
    reg = {  # Signal Search's family only: the other teams have families of their own
        e["trial_id"]: e["params"]
        for e in events
        if e["event"] == "register" and "field" in e["params"]
    }
    met = {e["trial_id"]: e["metrics"] for e in events if e["event"] == "complete"}
    ids = list(reg)
    rejected, adjusted = benjamini_hochberg([met[i]["p_value"] if i in met else 1.0 for i in ids])
    out = []
    for k, i in enumerate(ids):
        p = met[i]["p_value"] if i in met else 1.0
        out.append(
            {
                "field": reg[i]["field"],
                "transform": reg[i]["transform"],
                "label": label(reg[i]["field"], reg[i]["transform"]),
                "planted": reg[i]["field"] == TRUTH.factor,
                # The answer key: whether the recipe's feature follows the leverage cause.
                "caused": caused(reg[i]["field"], reg[i]["transform"]),
                "p_value": round(p, 5),
                "p_adjusted": round(float(adjusted[k]), 5),
                "passed": bool(p <= P_PASS and rejected[k]),
            }
        )
    return out


def path(run: dict) -> dict:
    """Per turn: decisions, and the active return before and after costs, cumulated."""
    log = run["turn_log"]
    gross = np.cumsum([t["active_return"] for t in log])
    cost = np.cumsum([t["cost"] for t in log])
    stop = next((k for k, t in enumerate(log) if t["suspended"]), None)
    factor = forge.recipe_id(
        {"field": TRUTH.factor, "transform": "change", "target": TARGET, "horizon_q": HORIZON_Q}
    )
    own = next((k for k, t in enumerate(log) if factor in t["suspended"]), None)
    return {
        "dates": [t["t"] for t in log],
        "decisions": [t["decisions"] for t in log],
        # ADR-0042: turns in which the theme limit scaled a target, and the book's largest.
        "capped_turns": sum(t["theme_capped"] for t in log),
        "theme_weight": round(max(t["theme_weight"] for t in log), 6),
        "gross": [round(float(v), 6) for v in gross],
        "net": [round(float(g - c), 6) for g, c in zip(gross, cost, strict=True)],
        "stop_turn": None if stop is None else stop + 1,  # 1-based: any recipe withdrawn
        "factor_stop_turn": None if own is None else own + 1,  # ... the leverage recipe
    }


def params() -> dict:
    """The constants the stage workflows on the page quote, read from the flywheel itself."""
    return {
        "horizon_q": HORIZON_Q,
        "cause_q": TRUTH.horizon_q,
        "report_lag_days": TRUTH.report_lag_days,
        "decoys": len(TRUTH.noise_fields),
        "carry_q": TRUTH.carry_q,
        "downgrade_loss": TRUTH.downgrade_loss,
        "test_dates": TEST_DATES,
        "suspend_after": SUSPEND_AFTER,
        "max_turnover": MAX_TURNOVER,
        "theme_cap": THEME_CAP,
        "cost": COST,
        "themes": list(TRUTH.themes),
        "real_themes": list(TRUTH.real_themes),
        "pm_theme": TRUTH.pm_theme,
        "theme_size": TRUTH.theme_size,
        "shock_p": TRUTH.shock_p,
        "shock_lag_q": TRUTH.shock_lag_q,
        "shock_hazard": TRUTH.shock_hazard,
    }


def _withdrawn_turn(run: dict, skill: str) -> int | None:
    """The first turn (0-based) at which a skill the run approved was no longer approved
    (the same rule as in ``flywheel_report.py``)."""
    if skill not in run["skills_passed"]:
        return None
    log = run["turn_log"]
    first = next(k for k, t in enumerate(log) if skill in t["skills_approved"])
    return next((k for k in range(first, len(log)) if skill not in log[k]["skills_approved"]), None)


def _next(k: int | None) -> int | None:
    return None if k is None else k + 1


def pm_block(world, store: PITStore, live: dict) -> dict:
    """What the scripted PM provided and what became of it in this market: each skill with
    its verdict, measured rates and graded insights; the first insight of the run with its
    evidence path; the views with their grades."""
    cal = world.quarter_ends
    notes = [json.loads(v) for v in pm.notes(world)["value"]]
    text = {n["id"]: n["text"] for n in notes if n["kind"] == "skill"}
    skills, _, views = know.digest(store.as_of(cal[-1]))
    true = [s for s in skills if s.skill_id == TRUE_SKILL]
    first = next(i for t in turns(cal, START_Q) for i in know.insights(store, t, true))
    at = store.as_of(first.as_of)
    path = at[at["source_id"].isin(first.path)].set_index("source_id").loc[list(first.path)]
    return {
        "notes": {k: sum(n["kind"] == k for n in notes) for k in ("skill", "link", "view")},
        "shocks": {
            th: int(((world.records["field"] == EVENT) & (world.records["issuer"] == th)).sum())
            for th in TRUTH.themes
        },
        "skills": [
            {
                "id": s.skill_id,
                "text": text[s.skill_id],
                "true": set(s.themes) <= set(TRUTH.real_themes),
                "approved": s.skill_id in live["skills_passed"],
                # 1-based turn at which the live check withdrew the approval, if it did.
                "withdrawn_turn": _next(_withdrawn_turn(live, s.skill_id)),
                **{k: live["skills"][s.skill_id][k] for k in
                   ("verdict", "p_value", "rate_fired", "rate_not_fired", "fired_rows")},
                **live["skill_records"].get(s.skill_id, {"insights": 0, "hits": 0}),
            }
            for s in skills
        ],  # fmt: skip
        "insight": {
            "issuer": first.issuer,
            "day": str(first.as_of.date()),
            "skill": first.skill_id,
            "action": first.action,
            "path": [
                {"record": sid, "public": str(row[AVAILABLE_AT].date()),
                 "what": "market event" if row["field"] == EVENT else "link, from the PM"
                 if row["field"] == pm.NOTE else "link, published"}
                for sid, row in path.iterrows()
            ],
        },
        "views": [
            {"issuer": v.issuer, "day": str(v.as_of.date()), "reason": v.reason,
             "decoy": not v.reason.startswith(TRUTH.factor), "hit": live["views"].get(v.view_id)}
            for v in views
        ],
    }  # fmt: skip


def build(run_dir: Path, seed: int, commit: str) -> dict:
    runs = json.loads((run_dir / "runs.json").read_text())
    live, stopped = runs["world"][seed], runs["stopped"][seed]
    assert live["seed"] == seed == stopped["seed"]
    world = generate(seed, n_quarters=N_QUARTERS)
    store = PITStore()
    everything = pd.concat([world.records, pm.notes(world)], ignore_index=True)
    store.append(everything, at=everything[AVAILABLE_AT].min())
    cal = world.quarter_ends
    end = store.as_of(cal[-1])
    decoy = TRUTH.noise_fields[0]
    cause = {f: rate_by_group(panel(end, f, "change", cal[-1], cal)) for f in (TRUTH.factor, decoy)}
    # The planted factor's scores at every turn, as the Forge makes them, joined to what followed.
    recipe = {"field": TRUTH.factor, "transform": "change", "target": TARGET,
              "horizon_q": HORIZON_Q}  # fmt: skip
    rows = [
        {"decision_at": s.as_of, "issuer": s.issuer, "p": s.p, "ref": s.ref}
        for t in turns(cal, START_Q)
        for s in forge.score(store, recipe, t, cal)
    ]
    scored = pd.DataFrame(rows)
    closed = scored[scored["decision_at"] + pd.offsets.QuarterEnd(HORIZON_Q) <= cal[-1]]
    scored = labels(end, closed)
    edge = scored["p"] - scored["ref"]  # what Systematic Credit compares with its thresholds
    return {
        "commit": commit,
        "seed": seed,
        "issuers": int(world.records.loc[world.records["field"] == "return", "issuer"].nunique()),
        "quarters": N_QUARTERS,
        "turns": live["turns"],
        "enter_edge": ENTER_EDGE,
        "exit_edge": EXIT_EDGE,
        "p_pass": P_PASS,
        "params": params(),
        "world": {"factor": TRUTH.factor, "decoy": decoy, "groups": GROUPS, "rate": cause},
        "explore": candidates(run_dir / f"seed_{seed:02d}" / "ledger.jsonl"),
        "signal": {
            "scores": int(len(scored)),
            "base_rate": round(float(scored["label"].mean()), 4),
            "bands": score_bands(scored),
            # The mean reference the scores carried: the rate of someone with no signal.
            "ref": round(float(scored["ref"].mean()), 4),
            # Share of scores whose edge is on each side of Invest's two thresholds.
            "zones": {
                "restore": round(float((edge < EXIT_EDGE).mean()), 4),
                "hold": round(float(((edge >= EXIT_EDGE) & (edge <= ENTER_EDGE)).mean()), 4),
                "underweight": round(float((edge > ENTER_EDGE).mean()), 4),
            },
        },
        "live": path(live),
        "stopped": path(stopped),
        "pm": pm_block(world, store, live),
        "forge": forge_block(world, live),
        # One account per source that opened a position; they sum to the book (ADR-0039).
        "accounts": live["attribution"],
        "studio": studio_block(live),
    }


def studio_block(live: dict) -> dict:
    """The Studio's catalogue and what each of its four teams did in this market (ADR-0041)."""
    reports = {"signal-search": None, "skill-audit": live["skills"],
               "event-impact-study": live["events"], PICKED: live["answers"]}  # fmt: skip
    return {
        "catalogue": [
            {"name": a.name, "does": a.does, "reads": a.reads, "returns": a.returns}
            for a in CATALOGUE.values()
        ],
        "teams": [
            {
                "name": name,
                "agents": t["agents"],
                "trials": t["registered"],
                "approved": len(live["passed"])
                if reports[name] is None
                else sum(r["approved"] for r in reports[name].values()),
            }
            for name, t in ((n, live["teams"][n]) for n in (*TEAMS, PICKED))
        ],
        "events": [
            {"id": k, "true": k == TRUE_EVENT,
             **{x: r[x] for x in ("verdict", "p_value", "p_value_bh", "rate_fired",
                                  "rate_not_fired", "fired_rows", "approved")}}
            for k, r in live["events"].items()
        ],
        "answers": [
            {"id": k, **{x: r[x] for x in ("question", "team", "verdict", "p_value",
                                            "rate_fired", "rate_not_fired", "approved")}}
            for k, r in live["answers"].items()
        ],
    }  # fmt: skip


def first_complete(run_dir: Path) -> int:
    """The first market of the run in which the factor was found, the true skill approved and
    the Studio's true event hypothesis approved, and in whose version with the cause switched
    off the factor was approved too: the walk-through follows the leverage signal through all
    three and shows a rule the Studio proposed itself."""
    runs = json.loads((run_dir / "runs.json").read_text())
    seed = next(
        (
            w["seed"]
            for w, s in zip(runs["world"], runs["stopped"], strict=True)
            if w["factor_passed"]
            and TRUE_SKILL in w["skills_passed"]
            and s["factor_passed"]
            and TRUE_EVENT in w["events_passed"]
        ),
        None,
    )
    if seed is None:
        raise SystemExit(
            "no market of this run has the factor, the true skill, the true event hypothesis "
            "and a stop to show"
        )
    return seed


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("run", type=Path)
    p.add_argument("--commit", required=True, help="commit of the code that made the run")
    p.add_argument("--seed", type=int, default=None)
    args = p.parse_args()
    seed = first_complete(args.run) if args.seed is None else args.seed
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(build(args.run, seed, args.commit), indent=1) + "\n")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
