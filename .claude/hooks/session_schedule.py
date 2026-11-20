"""SessionStart: inject the current build-schedule slot from an untracked local file.

Reads .local/schedule.tsv (start<TAB>end<TAB>task<TAB>cut line), ISO local times.
Prints nothing if the file is missing, so the hook is a no-op on other machines.
"""

import csv
import json
import os
import sys
from datetime import datetime
from pathlib import Path

root = Path(os.environ.get("CLAUDE_PROJECT_DIR", "."))
path = root / ".local" / "schedule.tsv"
if not path.exists():
    sys.exit(0)

now = datetime.now()
rows = [r for r in csv.reader(path.open(encoding="utf-8"), delimiter="\t") if r and r[0][0] != "#"]
slots = [
    (datetime.fromisoformat(a), datetime.fromisoformat(b), task, cut) for a, b, task, cut in rows
]
current = [s for s in slots if s[0] <= now < s[1]]
upcoming = [s for s in slots if s[0] > now][:2]


def fmt(s):
    return f"{s[0]:%a %H:%M}-{s[1]:%H:%M} {s[2]} (cut line: {s[3]})"


lines = [f"Build schedule, now {now:%a %Y-%m-%d %H:%M}:"]
lines += [f"- NOW: {fmt(s)}" for s in current] or ["- NOW: no scheduled slot"]
lines += [f"- NEXT: {fmt(s)}" for s in upcoming]
print(
    json.dumps(
        {
            "hookSpecificOutput": {
                "hookEventName": "SessionStart",
                "additionalContext": "\n".join(lines),
            }
        }
    )
)
