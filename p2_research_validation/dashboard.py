"""Build ``reports/p2_demo/dashboard.html`` from the demo's own output (summary + case reports).

The page is self-contained: the data is embedded as JSON and drawn by inline JavaScript, so it
opens from disk and needs no server. Called at the end of ``run.main``.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

TEMPLATE = Path(__file__).with_name("dashboard_template.html")


def _case_report(out: Path, case: int) -> dict:
    return json.loads(next((out / f"case{case}").glob("*.json")).read_text())


def _equity(rep: dict) -> dict:
    s = rep["series"]
    return {"dates": [d[:7] for d in s.get("dates", [])], "equity": s.get("equity_curve", [])}


def build(out: Path) -> Path:
    summary = json.loads((out / "summary.json").read_text())
    reps = {c: _case_report(out, c) for c in range(1, 6)}
    first = {r["case"]: r for r in summary["cases"] if r["seed"] == 0}
    cases = {}
    for c, rep in reps.items():
        cases[c] = {
            "name": first[c]["name"],
            "headline": first[c]["headline"],
            "verdict": rep["verdict"],
            "reasons": rep["reasons"],
            **_equity(rep),
        }
    m5 = reps[5]["metrics"]
    q = math.sqrt(12)
    data = {
        "commit": reps[4]["git_commit"][:7],
        "seeds": summary["seeds"],
        "rows": [
            {k: r[k] for k in ("seed", "case", "name", "expected", "verdict", "dsr", "pbo")}
            | {"reason": r["reasons"][-1] if r["reasons"] else ""}
            for r in summary["cases"]
        ],
        "cases": cases,
        "case5": {
            "sharpes": [f["sharpe_ann"] for f in reps[5]["family"]],
            "best": max(f["sharpe_ann"] for f in reps[5]["family"]),
            "sr0_ann": m5["sr0"] * q,
            "dsr": m5["dsr"],
        },
        "case4": {
            "family": [
                {
                    "label": f["trial_id"].split("-lb")[-1].lstrip("0") + " m",
                    "sharpe": f["sharpe_ann"],
                }
                for f in reps[4]["family"]
            ],
            "pbo": reps[4]["metrics"]["pbo"],
            "dsr": reps[4]["metrics"]["dsr"],
            "hist": reps[4]["series"].get("pbo_logit_hist"),
            "winner_oos_positive": reps[4]["series"].get("pbo_winner_oos_positive"),
        },
        "calibration": summary["calibration"]["cells"],
        "n_per_cell": summary["calibration"]["n_per_cell"],
        "families": summary["family_calibration"]["cells"],
        "n_families": summary["family_calibration"]["n_families"],
    }
    html = TEMPLATE.read_text().replace("/*DATA*/null", json.dumps(data, separators=(",", ":")))
    path = out / "dashboard.html"
    path.write_text(html)
    return path
