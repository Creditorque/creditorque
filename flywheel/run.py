"""The loop on the mock world, one turn per quarter (Design 08 §6, order of ADR-0037).

Each turn at quarter end t: Outcomes (``learn``) resolves what is due; the Knowledge Engine
(``know``) builds the contexts and each spec's live record; the Autonomous Agent Studio
(``explore``) judges new specs on the forecast history the Signal Forge (``signals``) makes
for them and withdraws a spec whose live record says stop; the Forge scores the approved
recipes; Systematic Credit (``invest``) decides; Outcomes records the new decisions. A scripted
PM's notes are in the store from the start (ADR-0038): each turn the Knowledge Engine digests
them and fires the skills' insights, the Studio audits the skills once and keeps checking the
approved ones, and an approved skill's insights reach Systematic Credit as scores. Since
ADR-0041 the Studio works as four teams: Signal Search, Skill Audit, the Event Impact Study
(whose approved rules fire insights and trade as a skill does) and one team the PM picked for
a question, whose answer is reported and not traded. Only the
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

Since ADR-0043 the loop is a core and four rings. The core is what a systematic process cannot
do without: the store that cuts at t, signals on the financial fields, the judge that counts,
the book with its position and turnover limits and its costs, and the outcomes that come back
and can withdraw a signal. A ring is a part added on top (``RINGS``); it runs only when it is
named in ``rings``, and brings its own acceptance conditions. The core is the default;
``--rings all`` is the loop as it ran at system v1.10.0.

Reproduce: ``uv run python -m flywheel.run --seeds 20`` (JSON per seed; the ledger of each
seed goes under ``--out``, with ``insights.jsonl``: every insight the PM receives);
``uv run python -m flywheel.run --seeds 20 --accept [--rings all] [--agent llm]``.
"""

from __future__ import annotations

import argparse
import json
from datetime import UTC, datetime
from functools import partial
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

from . import know, pm
from . import signals as forge
from .explore import Explore, idea_agent
from .idea import llm_idea_agent
from .invest import THEME_CAP, Invest, theme_weight
from .judge import TERMINAL, Ledger
from .kernel import HORIZON_Q, turns
from .learn import Learn, scorecard
from .pit import AVAILABLE_AT
from .store import PITStore
from .teams import PICKED
from .world import FINANCIAL_FIELDS, NO_CAUSE_A, SPREAD, TEXT, TRUTH, Truth, caused, generate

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
# No cause at all (no slope on leverage and no effect of any shock), and a leverage cause
# that stops at the first turn (step 4e; the shocks go on).
NULL_TRUTH = Truth(a=NO_CAUSE_A, b=0.0, shock_hazard=0.0)
STOP_TRUTH = Truth(stop_q=START_Q)
SUSPEND_MAX = 2  # of 20 seeds of the world that suspend the factor at any turn (false stops)
SUSPEND_MIN = 13  # of 20 seeds of the world whose cause stops that suspend the factor
# ADR-0038: the PM's true skill is approved in at least 13 of 20 seeds, the skill on the decoy
# theme in at most 2 (the bars of ADR-0034, for a real cause and for a false discovery).
TRUE_SKILL, DECOY_SKILL = "skill-shock", "skill-shock-decoy"
SKILL_MIN, SKILL_DECOY_MAX = 13, 2
# ADR-0039: the factor's own account is above zero after costs in at least 13 of 20 seeds
# (condition 5 could be met by a skill alone), and the accounts sum to the book.
FACTOR_PNL_MIN = 13
GAP_MAX = 1e-9  # floating-point room: the identity is exact
# ADR-0040: the Forge's two new inputs each give an approved recipe in at least 13 of 20
# seeds, and the tone read from a text is the same with issuer names and dates masked.
SPREAD_RECIPE, TONE_RECIPE = (SPREAD, "change"), (TEXT, "tone")
INPUT_MIN = 13
# ADR-0041: the Event Impact Study's hypothesis on the real theme whose exposures are
# published is approved in at least 13 of 20 seeds, the one on the decoy theme in at most 2,
# and no hypothesis or answer in more than 2 seeds of the world with no cause.
TRUE_EVENT, DECOY_EVENT = "event-energy", "event-trade"
EVENT_MIN, EVENT_DECOY_MAX = 13, 2
# ADR-0042: no theme's active weights sum to more than the cap at any turn of any run, read
# from the book Outcomes keeps, and the cap bound somewhere (else the check shows nothing).
CAP_ROOM = 1e-12  # floating-point room (the largest excess seen is 5e-18)

# ADR-0043: the parts of the loop that are not its core. Each runs only when named.
INPUTS = "inputs"  # the Forge's recipes on the spread series and the text (ADR-0040)
PM = "pm"  # the scripted PM's notes: skills, links, views, a question (ADR-0038, ADR-0041)
EVENTS = "events"  # the Studio's Event Impact Study and the rules it proposes (ADR-0041)
THEME_LIMIT = "theme-cap"  # the risk model's cap on a theme's active weight (ADR-0042)
RINGS = (INPUTS, PM, EVENTS, THEME_LIMIT)
CORE: frozenset[str] = frozenset()
ALL = frozenset(RINGS)


def rings_of(arg: str) -> frozenset[str]:
    """``core``, ``all`` or ring names joined by commas, as the set of rings to run."""
    if arg in ("core", "all"):
        return CORE if arg == "core" else ALL
    named = frozenset(x.strip() for x in arg.split(","))
    if named - ALL:
        raise ValueError(f"unknown rings {sorted(named - ALL)}; the rings are {list(RINGS)}")
    return named


def core_recipes(agent):
    """The agent's proposals on the financial fields only: the core's one family of signals."""
    return lambda: [s for s in agent() if s["field"] in FINANCIAL_FIELDS]


AGENTS = {"scripted": idea_agent, "llm": llm_idea_agent}


def run_seed(
    seed: int,
    out: Path,
    start_q: int = START_Q,
    truth: Truth = TRUTH,
    agent=idea_agent,
    n_quarters: int = N_QUARTERS,
    suspend: bool = True,
    rings: frozenset[str] = CORE,
) -> dict:
    """``suspend=False`` is the control arm: the Studio never sees the live record, so no
    spec is withdrawn (the record is still built and logged). ``rings``: the parts beyond the
    core that run (ADR-0043). A ring that is off leaves no trace: the PM's notes are not in
    the store, the Event Impact Study proposes nothing, the Idea agent's proposals outside
    the financial fields are dropped before they are registered, and no theme is capped."""
    if rings - ALL:
        raise ValueError(f"unknown rings {sorted(rings - ALL)}; the rings are {list(RINGS)}")
    world = generate(seed, n_quarters=n_quarters, truth=truth)
    store = PITStore()
    notes = pm.notes(world) if PM in rings else world.records.iloc[:0]
    everything = pd.concat([world.records, notes], ignore_index=True)
    if INPUTS not in rings:
        agent = core_recipes(agent)
    store.append(everything, at=everything[AVAILABLE_AT].min())
    public_at = dict(zip(everything["source_id"], everything[AVAILABLE_AT], strict=True))
    root = out / f"seed_{seed:02d}"
    if (root / "ledger.jsonl").exists():
        raise FileExistsError(f"{root} already has a ledger; use a new --out")
    calendar = world.quarter_ends
    explore = Explore(Ledger(root), f"flywheel.seed{seed}", calendar, seed, agent)
    invest, learn = Invest(), Learn()
    log, seen = [], []  # seen[k]: decision ids in the precedents Know built at turn k
    paths = {"insights": 0, "records": 0, "late": 0}  # condition 9, on every insight fired
    inbox = []  # what the PM receives: every insight, with its path and whether it may trade
    for t in turns(calendar, start_q):
        tr = learn.resolve(store, t)
        ctx = know.contexts(store, t)
        recs = know.spec_records(store, t)
        live = recs if suspend else {}
        approved = explore.run(store, t, ctx, live)
        sc = [s for p in approved for s in forge.score(store, p.recipe, t, calendar)]
        view = store.as_of(t)
        skills, _, views = know.digest(view)
        events_ok = explore.events(store, t, live) if EVENTS in rings else []
        explore.ask(store, t, know.questions(view))  # the team the PM picked, on its question
        rules = skills + explore.rules  # the playbook and the Studio's own event rules
        fired = know.insights(store, t, rules)  # of every rule: the PM sees them all
        paths["insights"] += len(fired)
        paths["records"] += sum(len(i.path) for i in fired)
        paths["late"] += late_records(fired, public_at)
        ok = explore.audit(store, t, skills, live)
        inbox += [
            {"day": str(t.date()), "issuer": i.issuer, "skill": i.skill_id, "action": i.action,
             "path": list(i.path), "approved": i.skill_id in ok + events_ok}
            for i in fired
        ]  # fmt: skip
        for sk in rules:
            mine = [i for i in fired if i.skill_id == sk.skill_id]
            if sk.skill_id in ok + events_ok:
                sc += know.insight_scores(store, t, sk, mine, calendar)
        groups = know.themes(know.layer(view)) if THEME_LIMIT in rings else {}
        dec = invest.run(t, sc, ctx, groups)
        learn.record(dec, sc, fired, views)
        held = max((theme_weight(learn.book, m) for m in groups.values()), default=0.0)
        seen.append({p.decision_id for c in ctx.values() for p in c.precedents})
        log.append({"t": str(t.date()), "contexts": len(ctx), "passed": len(explore.passed),
                    "scores": len(sc), "decisions": [d.id for d in dec],
                    "insights": len(fired), "skills_approved": ok,
                    "events_approved": events_ok,
                    "cost": sum(d.cost for d in dec), "turnover": invest.traded,
                    "turnover_scaled": invest.checks["turnover_limit"] != "pass",
                    "traces": len(tr),
                    "suspended": explore.withdrawn,
                    "theme_weight": held,
                    "theme_capped": invest.checks["theme_limit"] != "pass",
                    "live_blocks": max((len(r.blocks) for r in recs.values()), default=0),
                    "active_return": learn.gross[-1]})  # fmt: skip
    root.mkdir(parents=True, exist_ok=True)
    (root / "insights.jsonl").write_text("".join(json.dumps(i) + "\n" for i in inbox))
    check = trace_timing(log, seen)
    for r in log:
        r["decisions"] = len(r["decisions"])
    last = calendar[-1]
    # The texts are read again, masked, only when a recipe reads them.
    texts = world.records.loc[(world.records["field"] == TEXT) & (INPUTS in rings), "value"]
    extra = {
        "rings": sorted(rings),
        # Condition 12: the largest change masking makes to the tone of any text of the world.
        "texts": len(texts),
        "masked_tone_gap": max(
            (abs(forge.tone(x) - forge.tone(forge.mask(x))) for x in texts), default=0.0
        ),
        "trace_in_context": check,
        "insight_paths": paths,
        "skills": explore.skill_report,
        "skills_passed": list(explore.skills_passed),
        "events": explore.event_report,
        "events_passed": list(explore.events_passed),
        "answers": explore.answers,
        "teams": team_check(explore),
        "skill_records": know.skill_records(store, last),
        "views": know.view_records(store, last),
    }
    return summary(world, explore, learn, log) | extra


def team_check(explore: Explore) -> dict[str, dict]:
    """Condition 13: per team that judged, its agents, how many lines its report holds, and
    from the ledger how many trials its families registered, how many of those ended and
    whether every family is closed. The Evaluator registers what it judges, so the counts
    differ only if a report line is lost or a trial is left open."""
    lines = {"signal-search": explore.report, "skill-audit": explore.skill_report,
             "event-impact-study": explore.event_report, PICKED: explore.answers}  # fmt: skip
    out = {}
    for name, log in explore.team_log.items():
        fams = [f["family"] for f in log["families"]]
        trials = [tid for f in fams for tid in explore.ledger.family(f)]
        out[name] = {
            "agents": log["agents"],
            "hypotheses": len(lines[name]),
            "registered": len(trials),
            "ended": sum(explore.ledger.status(tid) in TERMINAL for tid in trials),
            "closed": all(explore.ledger.family_closed(f) for f in fams),
        }
    return out


def teams_expected(rings) -> set[str]:
    """The teams that judge when ``rings`` run: Signal Search always; the Skill Audit and
    the team the PM picked with ``pm``; the Event Impact Study with ``events``."""
    out = {"signal-search"}
    out |= {"skill-audit", PICKED} if PM in rings else set()
    return out | ({"event-impact-study"} if EVENTS in rings else set())


def teams_complete(run: dict) -> bool:
    """Every team of the run's rings judged (a run summary written before ADR-0043 names no
    rings and ran them all), and each registered every hypothesis it reports as a trial that
    ended, in families that are closed."""
    want = teams_expected(run.get("rings", RINGS))
    return set(run["teams"]) == want and all(
        t["closed"] and t["hypotheses"] == t["registered"] == t["ended"] > 0
        for t in run["teams"].values()
    )


def factor_account(run: dict) -> float | None:
    """The active return after costs of the positions opened by specs on the planted factor
    (either transform), or None where no such spec opened one."""
    mine = [a["net"] for k, a in run["attribution"].items() if k.split(":")[-1] == TRUTH.factor]
    return sum(mine) if mine else None


def late_records(insights: list, public_at: dict[str, pd.Timestamp]) -> int:
    """Condition 9: how many records on the insights' paths were not public on the insight's
    day. Checked against the world's own dates, not the store's cut, so a path the engine
    built by reading ahead is counted."""
    return sum(public_at[s] > i.as_of for i in insights for s in i.path)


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
        "noise_judged": sum(not caused(r["field"], r["transform"]) for r in rep.values()),
        "passed": passed,
        "factor_passed": any(p["field"] == TRUTH.factor for p in passed),
        # Counted over every turn: a withdrawal never lifts, and one that did would still count.
        "factor_suspended": any(
            rep[i]["field"] == TRUTH.factor for r in log for i in r["suspended"]
        ),
        "noise_passed": sum(not caused(p["field"], p["transform"]) for p in passed),
        "spread_passed": any((p["field"], p["transform"]) == SPREAD_RECIPE for p in passed),
        "tone_passed": any((p["field"], p["transform"]) == TONE_RECIPE for p in passed),
        "scores": sum(r["scores"] for r in log),
        "decisions": sum(r["decisions"] for r in log),
        "traces": len(learn.traces),
        "cost": round(sum(r["cost"] for r in log), 6),
        "active_return_gross": round(sum(learn.gross), 6),
        "active_return_net": round(learn.active_return_net(), 6),
        "realized_brier": {name.get(k, k): v for k, v in learn.realized_brier().items()},
        # One account per source that opened a position (ADR-0039); they sum to the book.
        "attribution": {
            name.get(k, k): {x: round(v, 6) for x, v in a.items()}
            for k, a in learn.attribution().items()
        },
        "attribution_gap": learn.attribution_gap(),
        # The same book in a PM's units (ADR-0044): measured, not an acceptance condition.
        "scorecard": scorecard(log),
        "turn_log": log,
    }


def scoreboard(runs: list[dict]) -> dict:
    """The scorecards of several seeds as one table: per measure the median, the lowest and
    the highest over the seeds where it is defined, and how many those are. A seed that
    approved nothing holds nothing: its returns are zeros and its ratios are undefined."""
    out = {}
    for k in runs[0]["scorecard"]:
        xs = sorted(r["scorecard"][k] for r in runs if r["scorecard"][k] is not None)
        out[k] = {"seeds": len(xs)} | (
            {"median": round(float(np.median(xs)), 6), "low": xs[0], "high": xs[-1]} if xs else {}
        )
    return out


def accept(
    runs: list[dict],
    null_runs: list[dict],
    stop_runs: list[dict],
    rings: frozenset[str] = CORE,
) -> dict:
    """The acceptance test of ADR-0034, ADR-0035 and step 4e over the seeds in ``runs`` (the
    world), ``null_runs`` (no cause) and ``stop_runs`` (the cause stops at the first turn).
    The core has nine conditions; a ring adds its own when it ran (ADR-0043), and the
    verdict is over the conditions that apply. ``rings`` must be the rings the runs ran."""
    n = len(runs)
    every = [*runs, *null_runs, *stop_runs]
    # A summary written before ADR-0043 names no rings: it ran them all.
    ran = {tuple(r.get("rings", sorted(ALL))) for r in every}
    if ran - {tuple(sorted(rings))}:
        raise ValueError(f"the runs ran the rings {sorted(ran)}, not {sorted(rings)}")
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
    true_skill = sum(TRUE_SKILL in r["skills_passed"] for r in runs)
    decoy_skill = sum(DECOY_SKILL in r["skills_passed"] for r in runs)
    own = sum((factor_account(r) or 0.0) > 0 for r in runs)
    gap = max(r["attribution_gap"] for r in [*runs, *null_runs, *stop_runs])
    spread = sum(r["spread_passed"] for r in runs)
    tone = sum(r["tone_passed"] for r in runs)
    masked = max(r["masked_tone_gap"] for r in runs)
    read = sum(r["texts"] for r in runs)
    teams_ok = sum(teams_complete(r) for r in every)
    true_event = sum(TRUE_EVENT in r["events_passed"] for r in runs)
    decoy_event = sum(DECOY_EVENT in r["events_passed"] for r in runs)
    null_event = sum(
        bool(r["events_passed"]) or any(a["approved"] for a in r["answers"].values())
        for r in null_runs
    )
    fired = sum(r["insight_paths"]["insights"] for r in runs)
    late = sum(r["insight_paths"]["late"] for r in runs)
    held = max(t["theme_weight"] for r in every for t in r["turn_log"])
    capped = sum(any(t["theme_capped"] for t in r["turn_log"]) for r in runs)
    on = rings.__contains__
    both = on(PM) and on(EVENTS)
    # (applies, condition, holds), in the order the conditions were added.
    rows = [
        (True, f"factor >= {FACTOR_MIN} / 20", factor >= FACTOR_MIN * n / 20),
        (True, f"decoys <= {DECOY_MAX:.0%} of passes", noise <= DECOY_MAX),
        (True, f"b = 0 seeds with a pass <= {NULL_SEEDS_MAX} / 20",
         null <= NULL_SEEDS_MAX * n / 20),
        (True, "traces at t+4, none at t+3", found == checked and early == 0),
        (True, f"active return after costs > 0 in >= {PNL_MIN} / 20", paid >= PNL_MIN * n / 20),
        (True, f"factor suspended in <= {SUSPEND_MAX} / 20", false_stops <= SUSPEND_MAX * n / 20),
        (True, f"cause stops: factor suspended in >= {SUSPEND_MIN} / 20",
         stops >= SUSPEND_MIN * n / 20),
        (on(PM),
         f"PM's true skill approved in >= {SKILL_MIN} / 20, decoy skill in <= {SKILL_DECOY_MAX}",
         true_skill >= SKILL_MIN * n / 20 and decoy_skill <= SKILL_DECOY_MAX * n / 20),
        # Any rule fires insights: the PM's skills or the Studio's own.
        (on(PM) or on(EVENTS), "no insight reads ahead", fired > 0 and late == 0),
        # In the core the book is the factor's alone, and condition 5 already says this.
        (bool(rings - {THEME_LIMIT}),
         f"factor's own account after costs > 0 in >= {FACTOR_PNL_MIN} / 20",
         own >= FACTOR_PNL_MIN * n / 20),
        (True, "accounts sum to the book, every seed", gap <= GAP_MAX),
        (on(INPUTS),
         f"spread and tone recipes each approved in >= {INPUT_MIN} / 20, same tone when masked",
         min(spread, tone) >= INPUT_MIN * n / 20 and read > 0 and masked == 0),
        # The four teams need both rings. With one of them or neither, the same checks are
        # made on the teams and the hypotheses that ran, as the three conditions below.
        (both,
         f"four teams, every trial registered; true event hypothesis in >= {EVENT_MIN} / 20",
         teams_ok == 3 * n
         and true_event >= EVENT_MIN * n / 20
         and decoy_event <= EVENT_DECOY_MAX * n / 20
         and null_event <= NULL_SEEDS_MAX * n / 20),
        (not both, "every team's trials registered and ended, every run", teams_ok == 3 * n),
        (on(EVENTS) and not both,
         f"true event hypothesis in >= {EVENT_MIN} / 20, decoy in <= {EVENT_DECOY_MAX}",
         true_event >= EVENT_MIN * n / 20 and decoy_event <= EVENT_DECOY_MAX * n / 20),
        ((on(PM) or on(EVENTS)) and not both,
         f"b = 0 seeds with an event hypothesis or an answer approved <= {NULL_SEEDS_MAX} / 20",
         null_event <= NULL_SEEDS_MAX * n / 20),
        (on(THEME_LIMIT),
         f"no theme above {THEME_CAP:.1%} of the book at any turn, and the cap bound",
         held <= THEME_CAP + CAP_ROOM and capped > 0),
    ]  # fmt: skip
    conditions = {name: bool(holds) for applies, name, holds in rows if applies}
    return {
        "seeds": n, "rings": sorted(rings), "factor_passed": factor,
        "decoy_share_of_passes": round(noise, 4),
        "null_seeds_with_a_pass": null, "traces": {"checked": checked, "found": found,
        "early": early}, "seeds_with_positive_active_return": paid,
        "seeds_with_factor_suspended": false_stops,
        "cause_stops_seeds_with_factor_suspended": stops,
        "seeds_with_true_skill_approved": true_skill,
        "seeds_with_decoy_skill_approved": decoy_skill,
        "null_seeds_with_a_skill_approved": sum(bool(r["skills_passed"]) for r in null_runs),
        "insights": {"fired": fired, "late_records": late},
        "seeds_with_factor_account_positive": own, "largest_attribution_gap": gap,
        "seeds_with_spread_recipe_approved": spread, "seeds_with_tone_recipe_approved": tone,
        "texts_read": read, "largest_masked_tone_gap": masked,
        "largest_theme_weight": held, "seeds_where_the_theme_cap_bound": capped,
        "runs_with_four_complete_teams": teams_ok,
        "seeds_with_true_event_hypothesis_approved": true_event,
        "seeds_with_decoy_event_hypothesis_approved": decoy_event,
        "null_seeds_with_an_event_hypothesis_or_answer_approved": null_event,
        "seeds_with_the_question_answered_yes": sum(
            any(a["approved"] for a in r["answers"].values()) for r in runs
        ),
        "conditions": conditions, "passed": all(conditions.values()),
    }  # fmt: skip


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--seeds", type=int, default=1)
    p.add_argument("--first-seed", type=int, default=0, help="100 or more: development seeds")
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S")
    p.add_argument("--out", type=Path, default=Path("data/flywheel/runs") / stamp)
    p.add_argument("--accept", action="store_true", help="also run b = 0 and print the verdict")
    p.add_argument("--agent", choices=AGENTS, default="scripted", help="the Idea agent")
    p.add_argument("--workers", type=int, default=8, help="seeds run in parallel")
    p.add_argument("--stopped", action="store_true", help="the world whose cause stops")
    p.add_argument("--no-suspend", action="store_true", help="control: no spec is suspended")
    p.add_argument("--rings", default="core", help=f"core, all, or any of {','.join(RINGS)}")
    args = p.parse_args()
    try:
        rings = rings_of(args.rings)
    except ValueError as exc:
        p.error(str(exc))
    if args.accept and args.seeds != 20:
        p.error("--accept is defined on 20 seeds (0-19, or 20 development seeds): use --seeds 20")
    if args.first_seed < 0 or 0 < args.first_seed < 100:
        p.error("--first-seed is 0 (acceptance) or at least 100 (development)")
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
            rings=rings,
        )
        seeds = range(args.first_seed, args.first_seed + args.seeds)
        runs = pool.map(one, seeds)
        null = (
            pool.map(
                partial(
                    run_seed, out=args.out / "null", truth=NULL_TRUTH, agent=agent, rings=rings
                ),
                seeds,
            )
            if args.accept
            else []
        )
        stopped = (
            pool.map(
                partial(
                    run_seed, out=args.out / "stopped", truth=STOP_TRUTH, agent=agent, rings=rings
                ),
                seeds,
            )
            if args.accept
            else []
        )
    if not args.accept:
        print(json.dumps(runs, indent=1))
        return
    verdict = accept(runs, null, stopped, rings)
    (args.out / "acceptance.json").write_text(json.dumps(verdict, indent=1))
    # Per-seed summaries, so which specs passed can be read later without rerunning a trial.
    (args.out / "runs.json").write_text(
        json.dumps({"world": runs, "b0": null, "stopped": stopped}, default=str)
    )
    (args.out / "scorecard.json").write_text(
        json.dumps({"world": scoreboard(runs), "stopped": scoreboard(stopped)}, indent=1)
    )
    print(json.dumps(verdict, indent=1))


if __name__ == "__main__":
    main()
