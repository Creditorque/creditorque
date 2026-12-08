"""Loads a sample file of texts into a graph through the API, in publication order.

Each text is one ingest: about three model calls and a few seconds, counted against the daily
write limit. The sample in `samples/halcyon.json` is invented.

    CONTEXT_PASSCODE=<passcode> uv run python -m context_layer.seed samples/halcyon.json \
        [--api http://localhost:8787] [--graph name]
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

import httpx


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("sample", type=Path)
    ap.add_argument("--api", default="http://localhost:8787")
    ap.add_argument("--graph", help="overrides the sample's graph name")
    a = ap.parse_args(argv)
    passcode = os.environ.get("CONTEXT_PASSCODE")
    if not passcode:
        sys.exit("set CONTEXT_PASSCODE to the backend's passcode")
    sample = json.loads(a.sample.read_text())
    graph = a.graph or sample["graph"]
    texts = sorted(sample["texts"], key=lambda t: t["available_at"])
    with httpx.Client(base_url=a.api, headers={"X-Passcode": passcode}, timeout=300) as c:
        if graph not in c.get("/api/graphs").raise_for_status().json()["graphs"]:
            c.post("/api/graphs", json={"name": graph}).raise_for_status()
        for i, t in enumerate(texts, 1):
            start = time.monotonic()
            r = c.post(f"/api/graphs/{graph}/episodes", json=t)
            if r.is_error:
                sys.exit(f"{i}/{len(texts)} {t['title']}: {r.status_code} {r.text}")
            out = r.json()
            print(
                f"{i}/{len(texts)} {t['available_at'][:10]} {t['title']}: "
                f"{len(out['entities'])} entities, {len(out['facts'])} facts, "
                f"{time.monotonic() - start:.1f} s"
            )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
