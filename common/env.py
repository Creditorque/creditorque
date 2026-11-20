"""Load ``KEY=VALUE`` lines from the untracked ``.env`` into ``os.environ`` (set values win)."""

from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_env(path: Path = ROOT / ".env") -> None:
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip("'\""))


def require(key: str) -> str:
    load_env()
    value = os.environ.get(key)
    if not value:
        raise RuntimeError(f"{key} is not set; add it to .env (see .env.example)")
    return value
