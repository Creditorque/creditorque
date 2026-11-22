"""Export committed report files into the site data (Design 07). Computes no statistics.

    uv run python -m site_export.run      # or: make site

Reads:  docs/findings.toml, docs/journal.md, docs/decisions/*.md,
        reports/<module>/validation/*.json, reports/p1/summary.csv|md, reports/p2_demo/summary.json,
        reports/p4/{full,precision,replay,confound,replay_masked}/summary.json,
        reports/p3/{labels,audit,model,diagnostics,importance}/summary.json,
        reports/p5/<run_id>/{funnel.json,hypotheses.jsonl,validation/*.json},
        reports/capability/{releases.json,runs.jsonl} (written by site_export.capability)
        reports/flywheel/summary.json (written by scripts/flywheel_report.py)
        reports/flywheel/demo.json (written by scripts/flywheel_demo.py)
Writes: web/data/site.json     read by the Next.js site in web/ at build time
        reports/index.json      latest status and verdict counts per module
        docs/findings.md        the findings register rendered for GitHub
Every number on the site comes from one of the files read here; nothing is recomputed.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
import tomllib
from collections import Counter
from datetime import UTC, datetime
from pathlib import Path

SCHEMA_VERSION = 1
OUTCOMES = {
    "worked": "Worked",
    "failed": "Did not work",
    "mixed": "Mixed",
    "caught": "Caught before it mattered",
}

# Module cards. Status text mirrors the README progress table; update both together.
MODULES = [
    {
        "id": "common",
        "name": "Point-in-time data layer",
        "milestone": "M3",
        "status": "prototype v0.3",
        "summary": "SEC company facts, FRED, public prices and real bond returns; every row "
        "is stamped with the first moment it could be known.",
        "design": "docs/design/01_common_data_layer.md",
        "reproduce": "uv run python -m common.run",
    },
    {
        "id": "p2",
        "name": "Research validation engine (the referee)",
        "milestone": "M2",
        "status": "prototype v1 (strategies validated; signal verdicts uncalibrated)",
        "summary": "Experiment ledger, bias checks, purged cross-validation, Deflated Sharpe and "
        "PBO; every trial in the project is judged here.",
        "design": "docs/design/02_p2_validation_engine.md",
        "reproduce": "uv run python -m p2_research_validation.run",
    },
    {
        "id": "p1",
        "name": "Systematic credit",
        "milestone": "M4",
        "status": "prototype v0",
        "summary": "Multi-factor scoring of bond issuers, quintile long-short with costs.",
        "design": "docs/design/03_p1_systematic_credit.md",
        "reproduce": "uv run python -m p1_systematic_credit.run",
    },
    {
        "id": "p4",
        "name": "Knowledge layer",
        "milestone": "M5",
        "status": "done (prototype v0): 4,143 facts (precision 0.94, agent-labelled); replay "
        "alerts do not separate the event issuer (22 of 28 peers also alert); masked rerun did not "
        "hide the issuers",
        "summary": "Facts extracted from filings with source spans; issuer pages and alerts.",
        "design": "docs/design/05_p4_knowledge_layer.md",
        "reproduce": "uv run python -m p4_knowledge_layer.run --step full",
    },
    {
        "id": "p3",
        "name": "Predictive signals",
        "milestone": "M6",
        "status": "done (prototype v0): GBM Brier skill 0.028 over the naive history, AUC 0.737, "
        "mostly from ranking issuers; logit 0.014, PASS by a hair; text features not built",
        "summary": "Will an issuer announce a redemption, call or tender within 182 days? "
        "Calibrated probabilities from structured features.",
        "design": "docs/design/04_p3_predictive_signals.md",
        "reproduce": "uv run python -m p3_predictive_signals.run --step model",
    },
    {
        "id": "p5",
        "name": "Autonomous research",
        "milestone": "M7",
        "status": "done (minimum run, ADR-0031): 30 LLM hypotheses, 30 parsed, 0 passed; "
        "every verdict REJECT, survivorship pre-registered as data coverage",
        "summary": "An agent that proposes hypotheses; every one is counted and judged by p2.",
        "design": "docs/design/06_p5_autonomous_research.md",
        "reproduce": "uv run python -m p5_autonomous_research.run --n 30",
    },
]
MODULE_PREFIX = {
    "p1_systematic_credit": "p1",
    "p3_predictive_signals": "p3",
    "p5_autonomous_research": "p5",
}
METRICS = [
    "sharpe_ann_sqrt_q",
    "gross_sharpe_ann",
    "dsr",
    "dsr_project",
    "pbo",
    "pbo_status",
    "turnover_ann",
    "T",
    "n_trials",
    "n_trials_project",
    "bss",
    "bss_ci",
    "auc",
    "n",
]  # fmt: skip  (the last four: signal trials)


def load_findings(root: Path) -> list[dict]:
    data = tomllib.loads((root / "docs/findings.toml").read_text())
    out = data["finding"]
    for f in out:
        if f["outcome"] not in OUTCOMES:
            raise ValueError(f"{f['id']}: unknown outcome {f['outcome']!r}")
    ids = [f["id"] for f in out]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate finding ids")
    return out


def load_trials(root: Path) -> list[dict]:
    """Research trials: every p2 report under reports/<module>/validation (demo excluded)."""
    rows = []
    paths = [
        *root.glob("reports/*/validation/*.json"),
        *root.glob("reports/p5/*/validation/*.json"),
        *root.glob("reports/p5/*/holdout/*.json"),
    ]
    for p in sorted(paths):
        d = json.loads(p.read_text())
        rows.append(
            {
                "trial_id": d["trial_id"],
                "family_id": d["family_id"],
                "module": MODULE_PREFIX.get(d["module"], d["module"]),
                "hypothesis": d["hypothesis"],
                "params": d["params"],
                "verdict": d["verdict"],
                "reasons": d["reasons"],
                "metrics": {k: d["metrics"].get(k) for k in METRICS},
                "bias_checks": [
                    {k: c[k] for k in ("name", "status", "reason")} for c in d["bias_checks"]
                ],
                "git_commit": d["git_commit"][:7],
                "git_dirty": d["git_dirty"],
                "reported_at": d["reported_at"],
                "report": str(p.relative_to(root).with_suffix(".md")),
                # A signal trial (p3) has no return series, only calibration and skill.
                "equity_curve": {
                    "dates": d["series"]["dates"],
                    "values": d["series"]["equity_curve"],
                }
                if "dates" in d["series"]
                else None,
            }
        )
    return rows


def _num(v: str):
    try:
        return float(v)
    except ValueError:
        return v


def load_p1(root: Path) -> dict | None:
    d = root / "reports/p1"
    if not (d / "summary.csv").exists():
        return None
    with (d / "summary.csv").open() as fh:
        table = [{k: _num(v) for k, v in r.items()} for r in csv.DictReader(fh)]
    quint, proxy, section = [], [], None
    for line in (d / "summary.md").read_text().splitlines():
        if line.startswith("## "):
            section = "quint" if "quintile" in line else "proxy" if "proxy" in line else None
        elif line.startswith("- ") and section == "quint":
            name, rest = line[2:].split(": ", 1)
            plan, trial = name.split(" ", 1)
            vals = dict(kv.rsplit(" ", 1) for kv in rest.split(", "))
            quint.append({"plan": plan, "trial": trial, **{k: float(v) for k, v in vals.items()}})
        elif line.startswith("- ") and section == "proxy":
            proxy.append(line[2:])
    return {"table": table, "quintiles": quint, "proxy": proxy, "source": "reports/p1/summary.md"}


P4_REPORTS = ("full", "precision", "replay", "confound", "replay_masked")
P4_KEYS = {
    "full": ("documents_by_form", "window_months", "template", "model", "calls", "calls_failed",
             "items_returned", "items_kept", "items_dropped_quote_not_found",
             "items_value_not_in_quote", "items_by_kind", "cost_usd_list_price"),
    "precision": ("labellers", "per_kind", "agreement", "table"),
    "thesis": ("thesis", "premises", "falsifiers"),
    "replay": ("expectations", "event_issuer", "control_issuer", "others", "timeline",
               "ledger_trial"),
    "masked": ("masking", "extraction", "unmasked", "verdict"),
    "confound": ("yield", "event_relevant_alerts", "event_alerts_from_tuning_documents",
                 "amendment_dates_from"),
    "confound_issuer": ("cik", "role", "pilot", "amend_sentences_in_window",
                        "covenant_amendment_facts", "falsifier_alerts"),
}  # fmt: skip


def _pick(d: dict, keys) -> dict:
    return {k: d[k] for k in keys}


def load_p4(root: Path) -> dict | None:
    """The p4 page's numbers, copied from the p4 step summaries (CIKs and counts only)."""
    d = root / "reports/p4"
    if not all((d / n / "summary.json").exists() for n in P4_REPORTS):
        return None
    full, prec, rep, con, msk = (json.loads((d / n / "summary.json").read_text())
                                 for n in P4_REPORTS)  # fmt: skip
    k = P4_KEYS
    n_docs = sum(full["documents_by_form"].values())
    extraction = {"issuers": len(full["issuers"]), "documents": n_docs, **_pick(full, k["full"])}
    confound = {**_pick(con, k["confound"]),
                "issuers": [_pick(r, k["confound_issuer"]) for r in con["issuers"]]}  # fmt: skip
    return {
        "extraction": extraction,
        "precision": _pick(prec, k["precision"]),
        "event": rep["event"],
        "thesis": _pick(rep, k["thesis"]),
        "replay": _pick(rep, k["replay"]),
        "confound": confound,
        "masked": _pick(msk, k["replay"] + k["masked"]),
        "sources": [f"reports/p4/{n}/summary.md" for n in P4_REPORTS],
    }


P3_REPORTS = ("labels", "audit", "model", "diagnostics", "importance")


def load_p3(root: Path) -> dict | None:
    """The p3 page's numbers, copied from the p3 step summaries (counts and rates only)."""
    d = root / "reports/p3"
    if not all((d / n / "summary.json").exists() for n in P3_REPORTS):
        return None
    lab, aud, mod, dia, imp = (json.loads((d / n / "summary.json").read_text())
                               for n in P3_REPORTS)  # fmt: skip
    models = ("logit", "gbm")
    cal = dia["calibration"]
    return {
        "labels": _pick(lab, ("horizon_days", "rows", "events", "rate", "issuers", "decisions",
                              "first_decision", "last_decision", "by_year")),
        "audit": {"sample": aud["sample"], "agreement": aud["agreement"],
                  "gate": aud["L2_gate_precision"], "rule": aud["L1_rule_precision"]},
        "model": {**_pick(mod, ("family", "test_rows", "test_decisions", "folds",
                                "event_rate_test", "brier", "decile_event_rate", "expectations")),
                  "skill": {m: {**mod["skill_vs_reference"][m],
                                **_pick(mod["p2"][m], ("verdict", "bss_ci"))} for m in models},
                  "reference_vs_overall": mod["reference_vs_overall"]},
        "diagnostics": {
            "matched": dia["pooled_skill_vs_mean_matched_reference"],
            "folds_auc_above_reference": dia["folds_auc_above_reference"],
            "folds": len(dia["level_vs_ranking"]),
            "calibration": {k: _pick(v, ("largest_gap", "deciles_outside", "deciles"))
                            for k, v in cal.items()},
            "regimes": dia["bss_by_regime"],
            "seed_lower": dia["bss_lower_by_seed_block2"],
            "precision_at_50pct_recall": dia["precision_at_50pct_recall"],
            "reference_noise": dia["reference_noise_free_skill"],
        },
        "importance": {m: {"gain": imp["models"][m]["brier_gain_over_reference"],
                           "groups": [_pick(u, ("unit", "d_brier", "folds_positive", "folds"))
                                      for u in imp["models"][m]["units"]
                                      if u["kind"] == "group"]} for m in models},
        "sources": [f"reports/p3/{n}/summary.json" for n in P3_REPORTS]
        + ["reports/p3/figures/README.md"],
    }  # fmt: skip


P5_ROW = ("id", "name", "rationale", "expression", "expected_sign", "stage", "stop_reason",
          "verdict", "sharpe_sqrt12", "ci95", "p_le_0", "dsr", "pbo", "critic_note")  # fmt: skip


def load_p5(root: Path) -> dict | None:
    """The p5 page: the run's funnel and one row per hypothesis, as written by the run. Run ids
    are content hashes, so they have no order: a second run needs an explicit choice here."""
    runs = sorted((root / "reports/p5").glob("*/funnel.json"))
    if not runs:
        return None
    if len(runs) > 1:
        raise ValueError(f"{len(runs)} p5 runs in reports/p5; choose which one the page shows")
    d = runs[0].parent
    rows = [json.loads(x) for x in (d / "hypotheses.jsonl").read_text().splitlines()]
    gross = {}
    for p in (d / "validation").glob("*.json"):
        r = json.loads(p.read_text())
        gross[r["trial_id"]] = r["metrics"]["gross_sharpe_ann"]
    return {
        "funnel": json.loads((d / "funnel.json").read_text()),
        "rows": [
            {k: r.get(k) for k in P5_ROW} | {"gross_sharpe_ann": gross.get(r["id"])} for r in rows
        ],  # fmt: skip
        "sources": [str((d / n).relative_to(root)) for n in ("funnel.json", "hypotheses.jsonl")],
    }


def load_p2_demo(root: Path) -> dict | None:
    p = root / "reports/p2_demo/summary.json"
    if not p.exists():
        return None
    d = json.loads(p.read_text())
    return {k: d[k] for k in ("seeds", "cases", "all_match", "calibration", "family_calibration")}


def load_flywheel(root: Path) -> dict | None:
    """The flywheel prototype's acceptance run, as scripts/flywheel_report.py summarized it."""
    p = root / "reports/flywheel/summary.json"
    if not p.exists():
        return None
    demo = root / "reports/flywheel/demo.json"  # one market stage by stage (flywheel_demo.py)
    return json.loads(p.read_text()) | {
        "source": str(p.relative_to(root)),
        "demo": json.loads(demo.read_text()) if demo.exists() else None,
    }


JOURNAL_HEAD = re.compile(r"^## (\d{8}T\d{4}[a-z]?) — (.+)$")


def load_capability(root: Path) -> dict | None:
    """Release snapshots and end-to-end runs (ADR-0032), as site_export.capability wrote them."""
    rel = root / "reports/capability/releases.json"
    if not rel.exists():
        return None
    runs = root / "reports/capability/runs.jsonl"
    return {
        "releases": json.loads(rel.read_text())["releases"],
        "runs": [json.loads(x) for x in runs.read_text().splitlines()] if runs.exists() else [],
    }


def load_journal(root: Path) -> list[dict]:
    entries, cur = [], None
    for line in (root / "docs/journal.md").read_text().splitlines():
        m = JOURNAL_HEAD.match(line)
        if m:
            cur = {"date": m[1], "title": m[2], "body": []}
            entries.append(cur)
        elif cur is not None:
            cur["body"].append(line)
    for e in entries:
        body = "\n".join(e.pop("body")).strip()
        tags = re.search(r"^Tags:\s*(.+)$", body, re.M)
        names = tags[1].split("—")[0].split(",") if tags else []
        e["tags"] = [t.strip() for t in names if t.strip()]
        e["html"] = md_to_html(body)
    return entries


def load_decisions(root: Path) -> list[dict]:
    out = []
    for p in sorted((root / "docs/decisions").glob("[0-9][0-9][0-9][0-9]-*.md")):
        text = p.read_text()
        title = text.splitlines()[0].lstrip("# ").strip()
        status = re.search(r"^Status:\s*(.+?)(?:\s{2,}|$)", text, re.M)
        date = re.search(r"Date:\s*(\S+)", text)
        out.append(
            {
                "id": p.name[:4],
                "title": title.split("—", 1)[-1].strip(),
                "status": status[1].strip() if status else "",
                "date": date[1] if date else "",
                "path": str(p.relative_to(root)),
                "html": md_to_html(text.split("\n", 1)[1]),
            }
        )
    return out


# --- minimal Markdown → HTML (paragraphs, lists, tables, emphasis, code, links) ----------------


def _esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")


def _inline(s: str) -> str:
    codes: list[str] = []

    def keep(m):
        codes.append(f"<code>{_esc(m[1])}</code>")
        return f"\x00{len(codes) - 1}\x00"

    s = re.sub(r"`([^`]+)`", keep, s)
    s = _esc(s).replace("\\$", "$")
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    # Repository links do not resolve on the site (the repository is private): keep the text.
    s = re.sub(r"\[([^\]]+)\]\(([^)]+)\)", r'<span class="ref" title="\2">\1</span>', s)
    return re.sub(r"\x00(\d+)\x00", lambda m: codes[int(m[1])], s)


def md_to_html(md: str) -> str:
    out: list[str] = []
    lines = md.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
        elif line.startswith("```"):
            j = i + 1
            while j < len(lines) and not lines[j].startswith("```"):
                j += 1
            out.append(f"<pre>{_esc(chr(10).join(lines[i + 1 : j]))}</pre>")
            i = j + 1
        elif line.startswith("#"):
            level = min(len(line) - len(line.lstrip("#")) + 2, 6)
            out.append(f"<h{level}>{_inline(line.lstrip('# '))}</h{level}>")
            i += 1
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                cells = [c.strip() for c in lines[i].strip().strip("|").split("|")]
                if not all(set(c) <= set("-: ") for c in cells):
                    rows.append(cells)
                i += 1
            head, *body = rows
            th = "".join(f"<th>{_inline(c)}</th>" for c in head)
            trs = "".join(
                "<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in r) + "</tr>" for r in body
            )
            out.append(f'<div class="tw"><table><tr>{th}</tr>{trs}</table></div>')
        elif re.match(r"^\s*([-*]|\d+\.) ", line):
            tag = "ol" if re.match(r"^\s*\d+\. ", line) else "ul"
            items: list[str] = []
            while i < len(lines) and lines[i].strip():
                m = re.match(r"^\s*(?:[-*]|\d+\.) (.*)$", lines[i])
                if m and not lines[i].startswith("   "):
                    items.append(m[1])
                elif m:  # nested item: flatten into the list
                    items.append(m[1])
                elif items:
                    items[-1] += " " + lines[i].strip()
                i += 1
            out.append(f"<{tag}>" + "".join(f"<li>{_inline(t)}</li>" for t in items) + f"</{tag}>")
        else:
            para = []
            while (
                i < len(lines)
                and lines[i].strip()
                and not re.match(r"^(\||#|```|\s*[-*] |\s*\d+\. )", lines[i])
            ):
                para.append(lines[i].strip())
                i += 1
            text = " ".join(_inline(p) for p in para)
            out.append(f"<p>{text}</p>")
    return "\n".join(out)


# --- outputs --------------------------------------------------------------------------------


def findings_md(findings: list[dict]) -> str:
    counts = Counter(f["outcome"] for f in findings)
    lines = [
        "# Findings: what we tried, what worked, what did not",
        "",
        "<!-- Generated from docs/findings.toml by `make site`. Edit the TOML, not this file. -->",
        "",
        "Every idea tried in this project, including the ones that failed. Failures are kept: they",
        "are as much a result as the successes. Full narrative: [journal](journal.md); decisions:",
        "[decision records](decisions/README.md).",
        "",
        " · ".join(f"{OUTCOMES[k]}: {counts.get(k, 0)}" for k in OUTCOMES),
        "",
    ]
    for key in ("worked", "failed"):
        lines += [f"## Gist: {OUTCOMES[key].lower()}", ""]
        lines += [f"- **{f['id']}** {f['gist']}" for f in findings if f["outcome"] == key]
        lines.append("")
    lines += ["## All findings", ""]
    for f in findings:
        lines += [
            f"### {f['id']} · {f['date']} · {f['area']} — {f['title']}",
            "",
            f"**Outcome: {OUTCOMES[f['outcome']]}.** {f['gist']}",
            "",
            f"- Tried: {f['tried']}",
            f"- Result: {f['result']}",
            "- Evidence: " + ", ".join(f"`{e}`" for e in f["evidence"]),
            "",
        ]
    return "\n".join(lines)


def _git_head(root: Path) -> str:
    try:
        r = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=root, capture_output=True,
                           text=True, check=True)  # fmt: skip
        return r.stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def build(root: Path) -> dict:
    trials = load_trials(root)
    findings = load_findings(root)
    modules = []
    for m in MODULES:
        mine = [t for t in trials if t["module"] == m["id"]]
        modules.append({**m, "verdicts": dict(Counter(t["verdict"] for t in mine))})
    return {
        "schema_version": SCHEMA_VERSION,
        "built_at": datetime.now(UTC).isoformat(timespec="seconds"),
        "git_commit": _git_head(root),
        "modules": modules,
        "outcomes": OUTCOMES,
        "findings": findings,
        "finding_counts": dict(Counter(f["outcome"] for f in findings)),
        "trials": trials,
        "verdict_counts": dict(Counter(t["verdict"] for t in trials)),
        "p1": load_p1(root),
        "p2_demo": load_p2_demo(root),
        "p3": load_p3(root),
        "p4": load_p4(root),
        "p5": load_p5(root),
        "capability": load_capability(root),
        "flywheel": load_flywheel(root),
        "journal": load_journal(root),
        "decisions": load_decisions(root),
    }


def index_json(site: dict) -> dict:
    return {
        "schema_version": SCHEMA_VERSION,
        "git_commit": site["git_commit"],
        "modules": [
            {k: m[k] for k in ("id", "name", "milestone", "status", "verdicts", "reproduce")}
            for m in site["modules"]
        ],
        "findings": site["finding_counts"],
        "reports": sorted({t["report"].rsplit("/", 2)[0] for t in site["trials"]}),
    }


def write(root: Path, site: dict) -> None:
    data = root / "web/data"
    data.mkdir(parents=True, exist_ok=True)
    (data / "site.json").write_text(
        json.dumps(site, ensure_ascii=False, separators=(",", ":")) + "\n"
    )
    (root / "reports/index.json").write_text(json.dumps(index_json(site), indent=1) + "\n")
    (root / "docs/findings.md").write_text(findings_md(site["findings"]))


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=Path("."))
    args = ap.parse_args(argv)
    site = build(args.root)
    write(args.root, site)
    print(
        f"web/data/site.json: {len(site['trials'])} trials, {len(site['findings'])} findings, "
        f"{len(site['journal'])} journal entries, {len(site['decisions'])} decisions"
    )


if __name__ == "__main__":
    main()
