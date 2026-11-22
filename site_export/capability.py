"""Capability history (ADR-0032): one snapshot per release tag and a log of end-to-end runs.

    uv run python -m site_export.capability releases          # or: make capability
    uv run python -m site_export.capability e2e [--offline]   # or: make e2e

releases  For every `<stamp>_v<semver>` tag, counts read from that tag's tracked files with git
          (nothing is checked out or run). Writes reports/capability/releases.json.
e2e       Runs every module's reproduce command, the site export, then the tests, on the tree;
          appends one row to reports/capability/runs.jsonl. A failing command is recorded as
          failed and the run goes on; the command exits 1 if anything failed. `--offline`
          skips `common.run` (it fetches SEC and FRED).

A snapshot counts what was committed (modules with a reproduce command, referee trials and
their verdicts, test functions, findings by outcome, decision records); it is a proxy for
capability, not a measure of research quality.
"""

from __future__ import annotations

import argparse
import json
import re
import shlex
import subprocess
import time
import tomllib
from collections import Counter
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from site_export.run import MODULES

# Research packages in build order; a package counts once its reproduce entry point is committed.
PACKAGES = (
    ("common", "common"),
    ("p2", "p2_research_validation"),
    ("p1", "p1_systematic_credit"),
    ("p4", "p4_knowledge_layer"),
    ("p3", "p3_predictive_signals"),
    ("p5", "p5_autonomous_research"),
    ("flywheel", "flywheel"),
)
# The same p2 reports the site's Trials page reads (site_export.run.load_trials).
TRIAL = re.compile(r"^reports/([^/]+/validation|p5/[^/]+/(validation|holdout))/[^/]+\.json$")
DECISION = re.compile(r"^docs/decisions/\d{4}-[^/]+\.md$")
RELEASE_TAG = re.compile(r"^\d{8}T\d{4}_v\d+\.\d+\.\d+$")
TEST_DEF = r"^[[:space:]]*(async[[:space:]]+)?def test_"
HEADING = re.compile(r"^## (\S+) — (.+)$", re.M)

COMMANDS = [(m["id"], m["reproduce"]) for m in MODULES] + [
    ("flywheel", "uv run python -m flywheel.run --seeds 20"),
]
NETWORK = {"common"}
TESTS = "uv run pytest -q"
# The reproduce commands rewrite reports (new provenance stamps), so the site data is exported
# again before the tests, which check that it is current.
SITE = "uv run python -m site_export.run"
RELEASES = Path("reports/capability/releases.json")
RUNS = Path("reports/capability/runs.jsonl")
ET = ZoneInfo("America/New_York")


def _git(root: Path, *args: str, ok=(0,)) -> str:
    r = subprocess.run(["git", *args], cwd=root, capture_output=True, text=True)
    if r.returncode not in ok:
        raise RuntimeError(f"git {' '.join(args)}: {r.stderr.strip()}")
    return r.stdout


def snapshot(root: Path, ref: str) -> dict:
    """Counts read from the tracked files at `ref`."""
    names = set(_git(root, "ls-tree", "-r", "--name-only", ref).splitlines())
    trials = sorted(n for n in names if TRIAL.match(n))
    verdicts = Counter(json.loads(_git(root, "show", f"{ref}:{n}"))["verdict"] for n in trials)
    grep = _git(root, "grep", "-c", "-E", TEST_DEF, ref, "--", "tests", ok=(0, 1))
    tests = sum(int(line.rsplit(":", 1)[1]) for line in grep.splitlines())
    findings: Counter = Counter()
    if "docs/findings.toml" in names:
        toml = tomllib.loads(_git(root, "show", f"{ref}:docs/findings.toml"))
        findings = Counter(f["outcome"] for f in toml.get("finding", []))
    return {
        "commit": _git(root, "rev-parse", f"{ref}^{{commit}}")[:7],
        "committed_at": _git(root, "log", "-1", "--format=%cI", ref).strip(),
        "modules": [mid for mid, pkg in PACKAGES if f"{pkg}/run.py" in names],
        "trials": len(trials),
        "verdicts": dict(sorted(verdicts.items())),
        "test_functions": tests,
        "findings": dict(sorted(findings.items())),
        "decisions": sum(1 for n in names if DECISION.match(n)),
    }


def releases(root: Path) -> list[dict]:
    """One snapshot per release tag, oldest first, titled from the CHANGELOG heading."""
    titles = dict(HEADING.findall((root / "CHANGELOG.md").read_text()))
    tags = sorted(t for t in _git(root, "tag", "-l").split() if RELEASE_TAG.match(t))
    return [{"version": t, "title": titles.get(t, ""), **snapshot(root, t)} for t in tags]


def write_releases(root: Path) -> list[dict]:
    rows = releases(root)
    path = root / RELEASES
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"schema_version": 1, "releases": rows}, indent=1) + "\n")
    return rows


def _changed(root: Path) -> set[str]:
    out = _git(root, "status", "--porcelain", "--untracked-files=no")
    return {line[3:] for line in out.splitlines()}


def _run(root: Path, cmd: str) -> tuple[int, float, str]:
    t0 = time.monotonic()
    r = subprocess.run(shlex.split(cmd), cwd=root, capture_output=True, text=True)
    tail = [line for line in r.stdout.splitlines() if line.strip()]
    return r.returncode, round(time.monotonic() - t0, 1), tail[-1] if tail else ""


def e2e(root: Path, offline: bool = False, commands=None, tests=None, site=None, now=None) -> dict:
    """Run every reproduce command, the site export and the tests; return the log row."""
    tests, site = tests or TESTS, site or SITE
    before = _changed(root)
    ran_at = (now or datetime.now(ET)).astimezone(ET).strftime("%Y%m%dT%H%M")
    steps = []
    for mid, cmd in commands if commands is not None else COMMANDS:
        if offline and mid in NETWORK:
            steps.append({"id": mid, "command": cmd, "skipped": "offline (fetches public data)"})
            continue
        code, secs, _ = _run(root, cmd)
        steps.append({"id": mid, "command": cmd, "exit": code, "seconds": secs})
    code, secs, _ = _run(root, site)
    steps.append({"id": "site", "command": site, "exit": code, "seconds": secs})
    code, secs, summary = _run(root, tests)
    return {
        "ran_at": ran_at,
        "offline": offline,
        "dirty_before": sorted(before),
        "steps": steps,
        "tests": {"command": tests, "exit": code, "seconds": secs, "summary": summary},
        "changed_files": sorted(_changed(root) - before - {str(RUNS)}),
        **snapshot(root, "HEAD"),
    }


def append_run(root: Path, row: dict) -> None:
    path = root / RUNS
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a") as f:
        f.write(json.dumps(row, separators=(",", ":")) + "\n")


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("what", choices=["releases", "e2e"])
    ap.add_argument("--offline", action="store_true", help="skip commands that fetch public data")
    ap.add_argument("--root", type=Path, default=Path("."))
    args = ap.parse_args(argv)
    if args.what == "releases":
        rows = write_releases(args.root)
        print(f"{RELEASES}: {len(rows)} releases")
        return
    row = e2e(args.root, offline=args.offline)
    append_run(args.root, row)
    failed = [s["id"] for s in row["steps"] if s.get("exit")]
    print(f"{RUNS}: run {row['ran_at']} at {row['commit']}; failed: {failed or 'none'}; "
          f"tests: {row['tests']['summary']}")  # fmt: skip
    if row["changed_files"]:
        print("tracked files changed by the run:", *row["changed_files"], sep="\n  ")
    if failed or row["tests"]["exit"]:
        raise SystemExit(1)  # logged above; a release check must still see the failure


if __name__ == "__main__":
    main()
