"""Write the committed walk-through of one market of a flywheel acceptance run for the site.

    uv run python scripts/flywheel_demo.py data/flywheel/runs/<run> --commit <hash> [--seed 0]

One simulated market, stage by stage: what the world plants, what Explore judged, how the
passed signal's scores turned out, and the book's active return with and without the cause
stopping. Explore and the per-turn numbers are read from the run's own output; the world and
the scores are regenerated from the same seed with the flywheel's own functions. The site
shows this file (``reports/flywheel/demo.json``) and recomputes nothing.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd

from flywheel.contracts import PassedSpec
from flywheel.explore import TEST_DATES
from flywheel.invest import COST, ENTER, EXIT, MAX_TURNOVER
from flywheel.judge import P_PASS, benjamini_hochberg
from flywheel.kernel import HORIZON_Q, TARGET, labels, panel, turns
from flywheel.pit import AVAILABLE_AT
from flywheel.run import N_QUARTERS, START_Q
from flywheel.signals import SUSPEND_AFTER
from flywheel.signals import scores as signal_scores
from flywheel.store import PITStore
from flywheel.world import TRUTH, generate

OUT = Path("reports/flywheel/demo.json")
BANDS = (0.0, EXIT, ENTER, 0.20, 1.0)  # score bands: the two thresholds of Invest, then 20%
GROUPS = 5  # issuers sorted into fifths by a field's 4-quarter change


def rate_by_group(rows: pd.DataFrame) -> list[float]:
    """Share of rows with the event in each fifth of ``x``, lowest fifth first, the fifths
    formed within each decision date."""
    by_date = rows.groupby("decision_at")["x"]
    position = (by_date.rank(method="first") - 1) / by_date.transform("size")  # in [0, 1)
    group = (position * GROUPS).astype(int)
    return [round(float(v), 4) for v in rows.groupby(group)["label"].mean()]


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
    reg = {e["trial_id"]: e["params"] for e in events if e["event"] == "register"}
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
                "planted": reg[i]["field"] == TRUTH.factor,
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
    return {
        "dates": [t["t"] for t in log],
        "decisions": [t["decisions"] for t in log],
        "gross": [round(float(v), 6) for v in gross],
        "net": [round(float(g - c), 6) for g, c in zip(gross, cost, strict=True)],
        "stop_turn": None if stop is None else stop + 1,  # 1-based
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
        "cost": COST,
    }


def build(run_dir: Path, seed: int, commit: str) -> dict:
    runs = json.loads((run_dir / "runs.json").read_text())
    live, stopped = runs["world"][seed], runs["stopped"][seed]
    assert live["seed"] == seed == stopped["seed"]
    world = generate(seed, n_quarters=N_QUARTERS)
    store = PITStore()
    store.append(world.records, at=world.records[AVAILABLE_AT].min())
    cal = world.quarter_ends
    end = store.as_of(cal[-1])
    decoy = TRUTH.noise_fields[0]
    cause = {f: rate_by_group(panel(end, f, "change", cal[-1], cal)) for f in (TRUTH.factor, decoy)}
    # The planted factor's scores at every turn, as Signal makes them, joined to what followed.
    spec = PassedSpec("demo", TRUTH.factor, "change", TARGET, HORIZON_Q, "demo")
    rows = [
        {"decision_at": s.as_of, "issuer": s.issuer, "p": s.p}
        for t in turns(cal, START_Q)
        for s in signal_scores(store, t, [spec], cal, {})
    ]
    scored = pd.DataFrame(rows)
    closed = scored[scored["decision_at"] + pd.offsets.QuarterEnd(HORIZON_Q) <= cal[-1]]
    scored = labels(end, closed)
    return {
        "commit": commit,
        "seed": seed,
        "issuers": int(world.records["issuer"].nunique()),
        "quarters": N_QUARTERS,
        "turns": live["turns"],
        "enter": ENTER,
        "exit": EXIT,
        "p_pass": P_PASS,
        "params": params(),
        "world": {"factor": TRUTH.factor, "decoy": decoy, "groups": GROUPS, "rate": cause},
        "explore": candidates(run_dir / f"seed_{seed:02d}" / "ledger.jsonl"),
        "signal": {
            "scores": int(len(scored)),
            "base_rate": round(float(scored["label"].mean()), 4),
            "bands": score_bands(scored),
            # Share of scores on each side of Invest's two thresholds.
            "zones": {
                "restore": round(float((scored["p"] < EXIT).mean()), 4),
                "hold": round(float(((scored["p"] >= EXIT) & (scored["p"] <= ENTER)).mean()), 4),
                "underweight": round(float((scored["p"] > ENTER).mean()), 4),
            },
        },
        "live": path(live),
        "stopped": path(stopped),
    }


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("run", type=Path)
    p.add_argument("--commit", required=True, help="commit of the code that made the run")
    p.add_argument("--seed", type=int, default=0)
    args = p.parse_args()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(build(args.run, args.seed, args.commit), indent=1) + "\n")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    main()
