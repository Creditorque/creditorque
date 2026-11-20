"""Bulk classification through paid APIs (ADR-0023), beside ``common.llm``'s ``claude -p``.

``batch``: the Anthropic Message Batches API (half price, asynchronous) with JSON Schema output.
``decide``: a yes/no question to an OpenRouter decision model (Jev), which returns a
probability and no text. Keys come from the environment (``ANTHROPIC_API_KEY``,
``OPENROUTER_API_KEY``, loaded from ``.env``); they are never logged or cached.

Both write the same cache records as ``common.llm`` (``data/llm_cache/<task>.jsonl``, keyed by
``cache_key``), so a rerun sends only what is not cached with ``ok``.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import pandas as pd

from common.llm import Result, _append, cache_key, cache_path, load_cache

DECISIONS_URL = "https://openrouter.ai/api/alpha/decisions"
JEV = "typesafe/jev-1.13"
POLL_S = 30


def _record(task, version, model, key, ref, out, error, secs, usage=None) -> dict:
    rec = {
        "key": key, "task": task, "template_version": version, "model": model,
        "input_ref": ref, "output": out, "ok": out is not None, "error": error,
        "seconds": secs, "cost_usd": None, "usage": usage,
        "created_at": pd.Timestamp.now(tz="UTC").isoformat(),
    }  # fmt: skip
    _append(task, rec)
    return rec


def _results(task: str, keys: list[str]) -> list[Result]:
    c = load_cache(task)
    return [Result(k, c[k]["ok"], c[k]["output"], c[k].get("error"), True,
                   c[k].get("seconds", 0.0), c[k].get("model"), c[k].get("cost_usd"))
            for k in keys]  # fmt: skip


def batch(task: str, version: str, system: str, items: list[tuple[str, str]], schema: dict,
          model: str, max_tokens: int = 2048, effort: str = "low") -> list[Result]:  # fmt: skip
    """One Messages request per ``(input_ref, prompt)`` in one batch; blocks until it ends."""
    import anthropic
    from anthropic.types.message_create_params import MessageCreateParamsNonStreaming
    from anthropic.types.messages.batch_create_params import Request

    keys = [cache_key(task, version, model, system, p, schema) for _, p in items]
    cache = load_cache(task)
    todo = [i for i, k in enumerate(keys) if not cache.get(k, {}).get("ok")]
    pending = cache_path(task).with_name(f"{task}.{model}.pending.json")
    if todo or pending.exists():
        client = anthropic.Anthropic()
        t0 = time.monotonic()
        if (
            pending.exists()
        ):  # an earlier run died while polling: collect that batch, do not pay twice
            job = json.loads(pending.read_text())
        else:
            reqs = [Request(custom_id=str(i), params=MessageCreateParamsNonStreaming(
                        model=model, max_tokens=max_tokens, system=system,
                        messages=[{"role": "user", "content": items[i][1]}],
                        output_config={"format": {"type": "json_schema", "schema": schema},
                                       "effort": effort}))
                    for i in todo]  # fmt: skip
            b = client.messages.batches.create(requests=reqs)
            job = {"id": b.id, "map": {str(i): [keys[i], items[i][0]] for i in todo}}
            pending.parent.mkdir(parents=True, exist_ok=True)
            pending.write_text(json.dumps(job))
        print(f"batch {job['id']}: {len(job['map'])} requests", flush=True)
        while client.messages.batches.retrieve(job["id"]).processing_status != "ended":
            time.sleep(POLL_S)
        secs = round(time.monotonic() - t0, 1)
        for r in client.messages.batches.results(job["id"]):
            key, ref = job["map"][r.custom_id]
            out, error, usage, served = None, r.result.type, None, model
            if r.result.type == "succeeded":
                msg = r.result.message
                usage = {"input": msg.usage.input_tokens, "output": msg.usage.output_tokens}
                served = msg.model
                text = next((x.text for x in msg.content if x.type == "text"), "")
                try:
                    out, error = json.loads(text), None
                except json.JSONDecodeError as e:
                    error = f"bad json: {e}"[:300]
            _record(task, version, served, key, ref, out, error, secs, usage)
        pending.unlink()
    return _results(task, keys)


def decide(
    task: str,
    version: str,
    instructions: str,
    criteria: dict[str, str],
    items: list[tuple[str, str]],
    model: str = JEV,
    workers: int = 8,
) -> list[Result]:
    """One yes/no (``noul``) question per ``(input_ref, state)``; output ``{"p_yes": float}``."""
    spec = {"type": "noul", "instructions": instructions, "criteria": criteria}
    keys = [cache_key(task, version, model, instructions, s, spec) for _, s in items]
    cache = load_cache(task)
    todo = [i for i, k in enumerate(keys) if not cache.get(k, {}).get("ok")]
    auth = {"Authorization": f"Bearer {os.environ.get('OPENROUTER_API_KEY', '')}",
            "Content-Type": "application/json"}  # fmt: skip

    def one(i: int) -> None:
        body = {"model": model, "state": items[i][1], "questions": {"q": spec}}
        t0, out, error, usage, served = time.monotonic(), None, None, None, model
        for attempt in range(3):
            req = urllib.request.Request(DECISIONS_URL, json.dumps(body).encode(), auth)
            try:
                with urllib.request.urlopen(req, timeout=120) as resp:
                    d = json.load(resp)
                if not isinstance(d, dict):
                    raise ValueError("response is not an object")
                a = (d.get("answers") or {}).get("q") or {}
                usage, served = d.get("usage"), d.get("model", model)
                try:
                    out, error = {"p_yes": float(a["noul"])}, None
                except (KeyError, TypeError, ValueError):
                    error = f"no probability (answer type {a.get('type')})"
                break
            except urllib.error.HTTPError as e:
                error = f"http {e.code}"
                if e.code not in (429, 500, 502, 503):
                    break
            except (urllib.error.URLError, TimeoutError, ValueError) as e:
                error = str(e)[:300]
            time.sleep(2**attempt)
        _record(task, version, served, keys[i], items[i][0], out, error,
                round(time.monotonic() - t0, 1), usage)  # fmt: skip

    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, todo))
    return _results(task, keys)
