"""scripts/bump_version.sh: one A.B.C version for the flywheel prototype."""

import re
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "bump_version.sh"


def bump(tmp_path: Path, start: str, part: str) -> tuple[subprocess.CompletedProcess, str]:
    f = tmp_path / "VERSION"
    f.write_text(start + "\n")
    out = subprocess.run(["sh", str(SCRIPT), str(f), part], capture_output=True, text=True)
    return out, f.read_text().strip()


@pytest.mark.parametrize(
    ("start", "part", "expected"),
    [
        ("0.1.0", "minor", "0.2.0"),
        ("0.2.3", "patch", "0.2.4"),
        ("1.4.2", "major", "2.0.0"),
        ("0.9.7", "minor", "0.10.0"),
    ],
)
def test_bump_increments_and_resets_lower_parts(tmp_path, start, part, expected):
    out, now = bump(tmp_path, start, part)
    assert out.returncode == 0
    assert now == expected
    assert re.fullmatch(rf"\d{{8}}T\d{{4}}_v{re.escape(expected)}", out.stdout.strip())


@pytest.mark.parametrize(("start", "part"), [("0.1.0", "huge"), ("v0.1", "minor")])
def test_bad_input_fails_and_leaves_file_unchanged(tmp_path, start, part):
    out, now = bump(tmp_path, start, part)
    assert out.returncode == 2
    assert now == start


FLYWHEEL = SCRIPT.parents[1] / "docs" / "design" / "flywheel"
COMPONENTS = ["world", "kernel", "know", "explore", "signal", "invest", "learn"]


def test_flywheel_version_files_are_abc_and_listed_in_readme():
    readme = (FLYWHEEL / "README.md").read_text()
    files = sorted(p.name for p in FLYWHEEL.glob("VERSION*"))
    assert files == sorted(["VERSION"] + [f"VERSION.{c}" for c in COMPONENTS])
    for name in files:
        ver = (FLYWHEEL / name).read_text().strip()
        assert re.fullmatch(r"\d+\.\d+\.\d+", ver), name
        if name != "VERSION":
            assert f"[`{name}`]({name}) | {ver} |" in readme, name
