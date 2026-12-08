"""Live check: ingest one short text with the real models into a throwaway FalkorDB Lite file,
then search it, and print what it cost. Makes model calls (about a dozen, Claude Haiku) and needs
ANTHROPIC_API_KEY and OPENROUTER_API_KEY. The reproduce command of this package:

    uv run --extra lite python -m context_layer.smoke
"""

from __future__ import annotations

import asyncio
import json
import tempfile
import time
from dataclasses import replace
from datetime import UTC, datetime
from pathlib import Path

from context_layer import config
from context_layer.store import Store

# An invented issuer and invented events: a demonstration text, not a record of anything.
SAMPLE = """Northwind Energy, a mid-sized utility holding company, said on Tuesday that it will
redeem its 6.25% senior notes due 2029 early, funded by a new $400 million term loan from a bank
group led by Harbor Bank. Two days earlier a rating agency, Meridian Ratings, had moved Northwind
from BBB to BBB- after the company's leverage rose to 4.8 times EBITDA following the purchase of
Pine Valley Gas. The chief financial officer, Dana Ruiz, said the company expects leverage to fall
below 4 times by the end of next year."""


async def main() -> dict:
    with tempfile.TemporaryDirectory() as tmp:
        s = replace(config.load(), store="lite", lite_path=str(Path(tmp) / "smoke.db"))
        store = Store(s)
        await store.create("smoke")
        llm, emb = store.graphiti.llm_client, store.graphiti.embedder
        calls = {"embed": 0, "embed_batch": 0}
        for name in ("create", "create_batch"):
            original = getattr(emb, name)

            async def counted(*a, _f=original, _k=name, **k):
                calls["embed" if _k == "create" else "embed_batch"] += 1
                return await _f(*a, **k)

            setattr(emb, name, counted)
        t0 = time.perf_counter()
        added = await store.ingest("smoke", SAMPLE, "Invented news", datetime.now(UTC))
        t_ingest = time.perf_counter() - t0
        t0 = time.perf_counter()
        hits = await store.search("smoke", "Why was Northwind downgraded?", None)
        t_search = time.perf_counter() - t0
        view = await store.view("smoke", config.VIEW_LIMIT, None)
        usage = llm.token_tracker.get_usage()
        return {
            "model": config.LLM_MODEL,
            "embedding_model": config.EMBEDDING_MODEL,
            "seconds": {"ingest": round(t_ingest, 1), "search": round(t_search, 1)},
            "llm_calls": sum(u.call_count for u in usage.values()),
            "llm_calls_by_prompt": {k: u.call_count for k, u in usage.items()},
            "input_tokens": sum(u.total_input_tokens for u in usage.values()),
            "output_tokens": sum(u.total_output_tokens for u in usage.values()),
            "embedding_requests": calls,
            "totals": view["totals"],
            "entities": sorted(e["name"] for e in added["entities"]),
            "facts": [f"{f['name']}: {f['fact']}" for f in added["facts"]],
            "search_top3": [e["fact"] for e in hits["edges"][:3]],
        }


if __name__ == "__main__":
    print(json.dumps(asyncio.run(main()), indent=2))
