"""Review gate: a commit that stages code needs a self-critique and three review rounds.

The record lives in ``.local/reviews/<hash>.md`` (untracked), where ``<hash>`` is the SHA-256 of
the staged diff (first 16 hex digits), so the last round saw exactly what is committed. Required:

    ## Self-critique      the author's own list of the likeliest ways the change is wrong
    ## Round 1            correctness and bugs
    ## Round 2            tests and research rules
    ## Round 3            a fresh review of the final staged diff; ends "Verdict: clean"

Usage:
    python3 scripts/review_gate.py path    # print the record path for the current staged diff
    python3 scripts/review_gate.py check   # exit 1 unless the record is complete (pre-commit)

Procedure: `.claude/skills/self-review/SKILL.md`.
"""

from __future__ import annotations

import hashlib
import re
import subprocess
import sys
from pathlib import Path

CODE = re.compile(
    r"(\.(py|sh|ts|tsx|js|mjs|ipynb|yml|yaml)$"
    r"|(^|/)(Makefile|pyproject\.toml|uv\.lock)$"
    r"|^\.githooks/)"
)
SECTIONS = ("## Self-critique", "## Round 1", "## Round 2", "## Round 3")


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


def record_path() -> Path:
    root = Path(_git("rev-parse", "--show-toplevel").strip())
    diff = subprocess.run(
        ["git", "diff", "--cached", "--binary", "--no-color", "--no-ext-diff"],
        capture_output=True,
        check=True,
    ).stdout
    return root / ".local" / "reviews" / f"{hashlib.sha256(diff).hexdigest()[:16]}.md"


def _section(text: str, head: str) -> str | None:
    """Body under ``head`` up to the next ``## `` heading, or None if the heading is absent."""
    m = re.search(rf"^{re.escape(head)}\b[^\n]*\n?(.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL)
    return m.group(1) if m else None


def problems(text: str) -> list[str]:
    """What is missing from a review record (empty list = complete)."""
    out = []
    for head in SECTIONS:
        body = _section(text, head)
        if body is None:
            out.append(f"missing section '{head}'")
        elif not body.strip():
            out.append(f"section '{head}' is empty")
    round3 = _section(text, "## Round 3")
    if round3 and round3.strip():
        last = round3.strip().splitlines()[-1].strip()
        if not re.fullmatch(r"Verdict:\s*clean", last, re.IGNORECASE):
            out.append("Round 3 does not end with 'Verdict: clean'")
    return out


def check() -> int:
    # -z: no path quoting; --no-renames: a code file renamed away still counts as code removed
    names = _git("diff", "--cached", "--name-only", "--no-renames", "-z").split("\0")
    staged = [f for f in names if f and CODE.search(f)]
    if not staged:
        return 0
    path = record_path()
    if not path.exists():
        print(
            f"review gate: code staged ({', '.join(staged[:3])}{' ...' if len(staged) > 3 else ''})"
            f" but no review record for this exact diff.\n  expected: {path}\n"
            "  run the self-review skill (self-critique + 3 rounds), then write the record.",
            file=sys.stderr,
        )
        return 1
    missing = problems(path.read_text(encoding="utf-8"))
    if missing:
        print(f"review gate: {path} is incomplete: " + "; ".join(missing), file=sys.stderr)
        return 1
    return 0


def main(argv: list[str]) -> int:
    if argv[1:] == ["path"]:
        print(record_path())
        return 0
    if argv[1:] == ["check"]:
        return check()
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
