"""The review gate blocks a code commit unless a complete record exists for the exact staged
diff (scripts/review_gate.py, run by .githooks/pre-commit)."""

import subprocess
import sys
from pathlib import Path

import pytest

GATE = Path(__file__).resolve().parents[1] / "scripts" / "review_gate.py"
sys.path.insert(0, str(GATE.parent))
from review_gate import problems  # noqa: E402

COMPLETE = """# Review
## Self-critique
- the timing could be off by a quarter; checked with a mutation test
## Round 1 — correctness
fixed: off-by-one in burn-in
## Round 2 — tests
added a back-dating test
## Round 3 — fresh review of the final diff
no findings
Verdict: clean
"""


def _run(repo, *args):
    return subprocess.run(
        [sys.executable, str(GATE), *args], cwd=repo, capture_output=True, text=True
    )


class Repo(type(Path())):
    def git(self, *a):
        subprocess.run(["git", *a], cwd=self, check=True, capture_output=True)


@pytest.fixture
def repo(tmp_path):
    r = Repo(tmp_path)
    r.git("init", "-q")
    r.git("config", "user.email", "t@example.com")
    r.git("config", "user.name", "t")
    (r / "notes.md").write_text("x\n")
    r.git("add", "notes.md")
    r.git("commit", "-qm", "init")
    return r


def _record(repo, text):
    path = Path(_run(repo, "path").stdout.strip())
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def test_docs_only_commit_needs_no_record(repo):
    (repo / "notes.md").write_text("y\n")
    repo.git("add", "notes.md")
    assert _run(repo, "check").returncode == 0


def test_code_without_a_record_is_blocked(repo):
    (repo / "a.py").write_text("x = 1\n")
    repo.git("add", "a.py")
    r = _run(repo, "check")
    assert r.returncode == 1 and "no review record" in r.stderr


def test_complete_record_for_this_diff_passes(repo):
    (repo / "a.py").write_text("x = 1\n")
    repo.git("add", "a.py")
    _record(repo, COMPLETE)
    assert _run(repo, "check").returncode == 0


def test_changing_the_staged_code_after_review_is_blocked(repo):
    (repo / "a.py").write_text("x = 1\n")
    repo.git("add", "a.py")
    _record(repo, COMPLETE)
    (repo / "a.py").write_text("x = 2\n")
    repo.git("add", "a.py")
    r = _run(repo, "check")
    assert r.returncode == 1 and "no review record" in r.stderr


@pytest.mark.parametrize(
    "path",
    [
        "Makefile",
        ".githooks/pre-commit",
        "web/x.tsx",
        "s/run.sh",
        "é.py",
        "a b.py",
        "pyproject.toml",
        ".github/workflows/ci.yml",
    ],
)
def test_other_code_files_are_gated(repo, path):
    f = repo / path
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("x\n")
    repo.git("add", path)
    r = _run(repo, "check")
    assert r.returncode == 1 and "no review record" in r.stderr


def test_incomplete_record_is_blocked_with_the_reason(repo):
    (repo / "a.py").write_text("x = 1\n")
    repo.git("add", "a.py")
    _record(repo, COMPLETE.replace("Verdict: clean", "Verdict: 1 open finding"))
    r = _run(repo, "check")
    assert r.returncode == 1 and "Verdict: clean" in r.stderr


def test_problems_lists_each_gap():
    assert problems(COMPLETE) == []
    assert problems(COMPLETE.replace("## Self-critique", "## Notes")) == [
        "missing section '## Self-critique'"
    ]
    empty_round2 = COMPLETE.replace("added a back-dating test\n", "")
    assert problems(empty_round2) == ["section '## Round 2' is empty"]
    # Verdict must be the last line of Round 3, not anywhere earlier.
    late = COMPLETE.replace("no findings\nVerdict: clean", "Verdict: clean\nbut one more finding")
    assert problems(late) == ["Round 3 does not end with 'Verdict: clean'"]
    # An extra heading after Round 3 does not hide its verdict.
    assert problems(COMPLETE + "## Appendix\nlogs\n") == []


def test_the_pre_commit_hook_runs_the_gate():
    hook = GATE.parents[1] / ".githooks" / "pre-commit"
    assert 'scripts/review_gate.py" check' in hook.read_text()


def test_renaming_code_away_still_needs_a_record(repo):
    (repo / "a.py").write_text("x = 1\n" * 20)
    repo.git("add", "a.py")
    repo.git("commit", "-qm", "code")
    repo.git("mv", "a.py", "a.txt")
    r = _run(repo, "check")
    assert r.returncode == 1 and "no review record" in r.stderr


def test_unknown_command_prints_usage_and_exits_2(repo):
    r = _run(repo, "bogus")
    assert r.returncode == 2 and "Usage" in r.stderr


def test_verdict_rules():
    assert problems(COMPLETE.replace("Verdict: clean", "verdict:  CLEAN")) == []
    no_round3_body = COMPLETE.split("## Round 3")[0] + "## Round 3\n"
    assert problems(no_round3_body) == ["section '## Round 3' is empty"]
