"""Write a validation report as JSON (for the site) and Markdown (for reading) (Design 02 §6)."""

from __future__ import annotations

import json
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path

import numpy as np

from .evaluate import Evaluation
from .ledger import Ledger

SCHEMA_VERSION = 1
DEFAULT_DIR = Path("reports/validation")


def _plain(x):
    if isinstance(x, dict):
        return {str(k): _plain(v) for k, v in x.items()}
    if isinstance(x, list | tuple):
        return [_plain(v) for v in x]
    if isinstance(x, np.generic):
        x = x.item()
    if isinstance(x, float) and not np.isfinite(x):
        return None
    return x


def to_dict(ev: Evaluation) -> dict:
    t = ev.trial
    return _plain(
        {
            "schema_version": SCHEMA_VERSION,
            "trial_id": t["trial_id"],
            "family_id": t["family_id"],
            "module": t["module"],
            "hypothesis": t["hypothesis"],
            "params": t.get("params", {}),
            "registered_at": t.get("at"),
            "reported_at": datetime.now(UTC).isoformat(),
            "git_commit": t.get("git_commit"),
            "git_dirty": t.get("git_dirty"),
            "verdict": ev.verdict.verdict,
            "reasons": ev.verdict.reasons,
            "metrics": ev.metrics,
            "bias_checks": [asdict(c) for c in ev.checks],
            "family": ev.family,
            "series": ev.series,
        }
    )


def _fmt(v) -> str:
    if v is None:
        return "–"
    if isinstance(v, float):
        return f"{v:.3f}"
    return str(v)


def to_markdown(d: dict) -> str:
    m = d["metrics"]
    lines = [
        f"# Validation report — {d['trial_id']}",
        "",
        f"**Verdict: {d['verdict']}**"
        + (" (provisional: family still open)" if m.get("provisional") else ""),
        "",
        *[f"- {r}" for r in d["reasons"]],
        "",
        f"Hypothesis: {d['hypothesis']}  ",
        f"Module: `{d['module']}` · family `{d['family_id']}` · "
        f"commit `{(d['git_commit'] or '')[:7]}`" + (" (dirty)" if d.get("git_dirty") else ""),
        "",
        "## Bias checks",
        "",
        "| Check | Status | Reason |",
        "|---|---|---|",
        *[f"| {c['name']} | {c['status']} | {c['reason']} |" for c in d["bias_checks"]],
        "",
        "## Metrics",
        "",
        "| Metric | Value |",
        "|---|---|",
        *[f"| {k} | {_fmt(v)} |" for k, v in m.items() if not isinstance(v, dict | list)],
        "",
    ]
    if "p_time" in m:
        lines += [
            "The verdict uses `p_value`: the largest of the time-block and issuer p-values against "
            "both references (ADR-0033). The bootstrap interval of the skill is a description "
            "and decides nothing.",
            "",
        ]
    if m.get("waivers"):
        lines += [
            "## Waivers",
            "",
            "Checks the caller declared it could not supply inputs for, with its reasons:",
            "",
            *[f"- **{k}**: {v}" for k, v in m["waivers"].items()],
            "",
        ]
    if d["family"]:
        n = len(d["family"])
        done = sum(1 for f in d["family"] if f["status"] == "complete")
        lines += [
            "## Family",
            "",
            f"{n} trials registered, {done} completed. All registered trials count toward N.",
            "",
        ]
    return "\n".join(lines)


def write_report(ev: Evaluation, out_dir: Path | str = DEFAULT_DIR) -> tuple[Path, Path]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    d = to_dict(ev)
    jp, mp = out / f"{d['trial_id']}.json", out / f"{d['trial_id']}.md"
    jp.write_text(json.dumps(d, indent=1) + "\n")
    mp.write_text(to_markdown(d))
    return jp, mp


def is_stale(report: dict, ledger: Ledger) -> bool:
    """True when the report's family has more registered trials now than when the report was
    written: its DSR used too small an N and must be re-evaluated (ADR-0008 item 7)."""
    n_then = report["metrics"].get("n_trials")
    return n_then is not None and ledger.n_trials(report["family_id"]) > n_then
