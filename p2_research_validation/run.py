"""Reproduce the p2 demo: ``uv run python -m p2_research_validation.run``.

Runs demo cases 1-5 for five seeds and the referee calibration study (case 6), writes one
validation report per case (seed 0), a summary and ``dashboard.html`` (charts) to
``reports/p2_demo/``.
"""

from __future__ import annotations

import argparse
import json
import shutil
import time
from pathlib import Path

from . import dashboard, demo
from .report import write_report

OUT = Path("reports/p2_demo")


def _calibration_table(cal: dict) -> list[str]:
    lines = [
        "| Generator | Years | True Sharpe 0 (false positive) | 0.3 | 0.6 | 1.0 |",
        "|---|---|---|---|---|---|",
    ]
    cells = cal["cells"]
    for gen in dict.fromkeys(c["generator"] for c in cells):
        for years in dict.fromkeys(c["years"] for c in cells):
            rates = [
                f"{c['pass_rate']:.1%}"
                for c in cells
                if c["generator"] == gen and c["years"] == years
            ]
            lines.append(f"| {gen} | {years} | " + " | ".join(rates) + " |")
    return lines


def _met(ok: bool | None) -> str:
    return "–" if ok is None else ("yes" if ok else "**no**")


def _calibration_misses(cal: dict) -> list[str]:
    """Pre-registered bounds for case 6: noise PASS <= 7 %, power >= 80 % at Sharpe 1.0 / 20y."""
    out = []
    for c in cal["cells"]:
        if c["true_sharpe_ann"] == 0 and c["pass_rate"] > 0.07:
            known = " (accepted limit, ADR-0009 item 4)" if "smoothed" in c["generator"] else ""
            out.append(
                f"{c['generator']}, {c['years']} y: false positive {c['pass_rate']:.1%}{known}"
            )
        if c["true_sharpe_ann"] == 1.0 and c["years"] == 20 and c["pass_rate"] < 0.8:
            out.append(f"{c['generator']}, 20 y: power {c['pass_rate']:.1%}")
    return out


def main(seeds: int = 5, out: Path = OUT) -> dict:
    t0 = time.time()
    shutil.rmtree(out, ignore_errors=True)  # generated output; rebuilt in full each run
    out.mkdir(parents=True)
    rows = []
    for seed in range(seeds):
        for c in demo.run_cases(seed):
            m = c.evaluation.metrics
            rows.append(
                {
                    "seed": seed,
                    "case": c.case,
                    "name": c.name,
                    "expected": demo.EXPECTED[c.case],
                    "verdict": c.evaluation.verdict.verdict,
                    "headline": c.headline,
                    "dsr": m.get("dsr"),
                    "pbo": m.get("pbo"),
                    "pbo_status": m.get("pbo_status"),
                    "bss_ci": m.get("bss_ci"),
                    "reasons": c.evaluation.verdict.reasons,
                }
            )
            if seed == 0:
                write_report(c.evaluation, out / f"case{c.case}")
                (out / f"case{c.case}" / "headline.txt").write_text(c.headline + "\n")
    cal = demo.calibration(seed=0)
    fam = demo.family_calibration(seed=0)
    summary = {
        "seeds": seeds,
        "cases": rows,
        "all_match": all(r["verdict"] == r["expected"] for r in rows),
        "calibration": cal,
        "family_calibration": fam,
        "runtime_s": round(time.time() - t0, 1),
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=1, default=str) + "\n")

    misses = [r for r in rows if r["verdict"] != r["expected"]]
    md = [
        "# p2 demo — summary",
        "",
        f"Cases 1–5 over {seeds} seeds: "
        + (
            "**all verdicts match the pre-registered expectations**."
            if not misses
            else f"**{len(misses)} of {len(rows)} verdicts differ from the pre-registered "
            "expectations** (expectations are not changed after the fact, ADR-0006):"
        ),
        "",
        *[
            f"- seed {r['seed']}, case {r['case']} {r['name']}: expected {r['expected']}, "
            f"got {r['verdict']} — {r['reasons'][-1]}"
            for r in misses
        ],
        *([""] if misses else []),
        "| Seed | Case | Expected | Verdict | What a naive report would claim | DSR | PBO |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        pbo = f"{r['pbo']:.2f}" if r["pbo"] is not None else r["pbo_status"] or "–"
        dsr = f"{r['dsr']:.2f}" if r["dsr"] is not None else "–"
        md.append(
            f"| {r['seed']} | {r['case']} {r['name']} | {r['expected']} | {r['verdict']} "
            f"| {r['headline']} | {dsr} | {pbo} |"
        )
    md += [
        "",
        "## Case 6 — calibration of the referee",
        "",
        "Share of strategies judged PASS when each is the only trial "
        f"({cal['n_per_cell']} per cell). "
        "True Sharpe 0 is the false positive rate (target ≤ 7 % at a nominal 5 %); "
        "true Sharpe 1.0 over 20 years is the power (target ≥ 80 %).",
        "",
        *_calibration_table(cal),
        "",
        *(
            [f"**Outside the pre-registered bounds:** {'; '.join(_calibration_misses(cal))}.", ""]
            if _calibration_misses(cal)
            else ["All cells inside the pre-registered bounds.", ""]
        ),
        "## Case 6b — calibration on whole families (tests ADR-0007)",
        "",
        f"{fam['n_families']} families per cell, {fam['years']} years, the full-sample best "
        "variant judged with the family's N, DSR, PBO (S = 16) and the ADR-0007 winner condition. "
        "Criteria were fixed before the first run. *Rescued*: PBO ≥ 0.6 but the winner held up "
        "out of sample, so INCONCLUSIVE instead of REJECT.",
        "",
        "| Family | N | PASS | INCONCLUSIVE | REJECT | PBO ≥ 0.6 | Rescued | Criterion | Met |",
        "|---|---|---|---|---|---|---|---|---|",
        *[
            f"| {c['family']} | {c['n']} | {c['pass']:.1%} | {c['inconclusive']:.1%} "
            f"| {c['reject']:.1%} | {c['high_pbo']:.1%} | {c['adr7_rescued']:.1%} "
            f"| {c['criterion']} | {_met(c['met'])} |"
            for c in fam["cells"]
        ],
        "",
        f"Runtime: {summary['runtime_s']} s.",
        "",
    ]
    (out / "summary.md").write_text("\n".join(md))
    dashboard.build(out)
    for r in rows:
        if r["seed"] == 0:
            print(f"case {r['case']} {r['name']:<14} {r['verdict']:<12} {r['headline']}")
    print(
        f"all cases match across {seeds} seeds: {summary['all_match']}  ({summary['runtime_s']} s)"
    )
    return summary


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--seeds", type=int, default=5)
    main(ap.parse_args().seeds)
