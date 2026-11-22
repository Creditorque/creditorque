"""Capability history (ADR-0032): release snapshots count what each tag committed, and an
end-to-end run records every command's outcome, including failures and skips."""

import json
import subprocess
from datetime import datetime
from pathlib import Path

import pytest

from site_export import capability as cap

ROOT = Path(__file__).resolve().parents[2]


def _git(repo: Path, *args: str) -> str:
    cmd = ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args]
    return subprocess.run(cmd, cwd=repo, check=True, capture_output=True, text=True).stdout


def _write(repo: Path, rel: str, text: str) -> None:
    p = repo / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


def _trial(verdict: str) -> str:
    return json.dumps({"verdict": verdict})


@pytest.fixture
def repo(tmp_path: Path) -> Path:
    _git(tmp_path, "init", "-q")
    _write(
        tmp_path,
        "CHANGELOG.md",
        "## 20260101T0000_v0.1.0 — first\n## 20260102T0000_v0.2.0 — second\n",
    )
    _write(
        tmp_path,
        "tests/test_a.py",
        "def test_one():\n    pass\n\nclass T:\n    def test_two(self):\n        pass\n",
    )
    _write(tmp_path, "common/run.py", "")
    _write(tmp_path, "docs/decisions/0001-x.md", "")
    _write(tmp_path, "docs/decisions/README.md", "")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-qm", "one")
    _git(tmp_path, "tag", "20260101T0000_v0.1.0")
    _write(tmp_path, "p1_systematic_credit/run.py", "")
    _write(tmp_path, "reports/p1/validation/a.json", _trial("REJECT"))
    _write(tmp_path, "reports/p5/run1/validation/b.json", _trial("PASS"))
    _write(tmp_path, "reports/p5/run1/holdout/c.json", _trial("PASS"))
    _write(tmp_path, "reports/p2_demo/case1/d.json", _trial("PASS"))  # demo: not a trial
    _write(
        tmp_path,
        "docs/findings.toml",
        '[[finding]]\noutcome = "failed"\n[[finding]]\noutcome = "worked"\n',
    )
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-qm", "two")
    _git(tmp_path, "tag", "-a", "20260102T0000_v0.2.0", "-m", "annotated")
    _git(tmp_path, "tag", "not-a-release")
    return tmp_path


def test_snapshot_counts_what_each_tag_committed(repo: Path):
    first, second = cap.releases(repo)
    assert first["version"] == "20260101T0000_v0.1.0" and first["title"] == "first"
    assert first["modules"] == ["common"] and first["trials"] == 0 and first["verdicts"] == {}
    assert first["test_functions"] == 2 and first["findings"] == {} and first["decisions"] == 1
    assert second["modules"] == ["common", "p1"]
    assert second["trials"] == 3 and second["verdicts"] == {"PASS": 2, "REJECT": 1}
    assert second["findings"] == {"failed": 1, "worked": 1}
    assert second["commit"] == _git(repo, "rev-parse", "HEAD")[:7]


def test_later_commits_do_not_change_an_earlier_snapshot(repo: Path):
    before = cap.releases(repo)
    _write(repo, "tests/test_b.py", "def test_three():\n    pass\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-qm", "three")
    assert cap.releases(repo) == before
    assert cap.snapshot(repo, "HEAD")["test_functions"] == 3


def test_e2e_records_failures_skips_and_changed_files(repo: Path):
    commands = [
        ("common", "false"),
        ("p1", "false"),
        ("p3", "touch common/run.py"),
        ("p4", "python3 -c \"open('common/run.py','w').write('x')\""),
    ]
    now = datetime.fromisoformat("2026-01-03T12:00:00+00:00")
    row = cap.e2e(repo, offline=True, commands=commands, tests="true", site="true", now=now)
    assert row["ran_at"] == "20260103T0700"  # US Eastern
    steps = {s["id"]: s for s in row["steps"]}
    assert "skipped" in steps["common"] and "exit" not in steps["common"]
    assert steps["p1"]["exit"] == 1 and steps["p3"]["exit"] == 0 and steps["p4"]["exit"] == 0
    assert row["steps"][-1]["id"] == "site"  # exported after the modules, before the tests
    assert row["tests"]["exit"] == 0
    assert row["changed_files"] == ["common/run.py"] and row["dirty_before"] == []
    cap.append_run(repo, row)
    cap.append_run(repo, row)
    lines = (repo / cap.RUNS).read_text().splitlines()
    assert len(lines) == 2 and json.loads(lines[0]) == row


def test_e2e_ignores_files_already_dirty_before_the_run(repo: Path):
    _write(repo, "common/run.py", "edited")
    row = cap.e2e(repo, commands=[("p1", "true")], tests="true", site="true")
    assert row["dirty_before"] == ["common/run.py"] and row["changed_files"] == []


def test_every_module_has_an_e2e_command():
    ids = [mid for mid, _ in cap.COMMANDS]
    assert sorted(ids) == sorted(mid for mid, _ in cap.PACKAGES)
    assert cap.NETWORK <= set(ids)


def test_committed_release_snapshots_are_current():
    """Every release tag behind HEAD has its snapshot, and every snapshot whose tag is in this
    clone matches it. A tag on HEAD (the release commit) or a later tag is not required yet."""
    tags = _git(ROOT, "tag", "-l").split()
    if not any(cap.RELEASE_TAG.match(t) for t in tags):
        pytest.skip("no release tags in this checkout")
    committed = json.loads((ROOT / cap.RELEASES).read_text())["releases"]
    fresh = {r["version"]: r for r in cap.releases(ROOT)}  # a shallow clone may hold one tag
    for r in committed:
        if r["version"] in fresh:
            assert fresh[r["version"]] == r, f"{r['version']} is stale: run `make capability`"
    behind = set(_git(ROOT, "tag", "--merged", "HEAD").split())
    behind -= set(_git(ROOT, "tag", "--points-at", "HEAD").split())
    missing = {t for t in behind if cap.RELEASE_TAG.match(t)} - {r["version"] for r in committed}
    assert not missing, f"no snapshot for {sorted(missing)}: run `make capability`"


def test_e2e_command_exits_nonzero_when_a_step_fails(repo: Path, monkeypatch):
    monkeypatch.setattr(cap, "COMMANDS", [("p1", "false")])
    monkeypatch.setattr(cap, "TESTS", "true")
    monkeypatch.setattr(cap, "SITE", "true")
    with pytest.raises(SystemExit) as e:
        cap.main(["e2e", "--root", str(repo)])
    assert e.value.code == 1
    assert len((repo / cap.RUNS).read_text().splitlines()) == 1  # logged before exiting
