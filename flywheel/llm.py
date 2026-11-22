"""The flywheel's LLM entry point (its own copy; same cache as before): ``claude -p`` with a
JSON Schema, a disk cache and one retry.

Cache: ``data/llm_cache/<task>.jsonl``, one line per call, keyed by sha256 of (task, template
version, model, system prompt, prompt, schema). A key already cached with ``ok`` is never re-sent,
so a run is resumable and reproducible. Failures are cached too (``ok=false``) and retried only
with ``retry_failed=True``. The call runs with no tools, no settings files and no session saved,
from an empty directory, so nothing but the prompt reaches the model.
"""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import tempfile
import threading
import time
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

DEFAULT_MODEL = "sonnet"
TIMEOUT_S = 600
_lock = threading.Lock()


@dataclass
class Result:
    key: str
    ok: bool
    output: dict | None
    error: str | None
    cached: bool
    seconds: float
    model: str | None = None
    cost_usd: float | None = None


def cache_path(task: str) -> Path:
    root = Path(os.environ.get("CREDIT_LAB_DATA", Path(__file__).resolve().parents[1] / "data"))
    return root / "llm_cache" / f"{task}.jsonl"


def cache_key(task: str, version: str, model: str, system: str, prompt: str, schema: dict) -> str:
    blob = json.dumps([task, version, model, system, prompt, schema], sort_keys=True)
    return hashlib.sha256(blob.encode()).hexdigest()


def load_cache(task: str) -> dict[str, dict]:
    """Last record per key (a later successful retry replaces an earlier failure)."""
    path = cache_path(task)
    if not path.exists():
        return {}
    out = {}
    for line in path.read_text().splitlines():
        rec = json.loads(line)
        out[rec["key"]] = rec
    return out


def _append(task: str, rec: dict) -> None:
    path = cache_path(task)
    with _lock:
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a") as f:
            f.write(json.dumps(rec) + "\n")


def _run_cli(system: str, prompt: str, schema: dict, model: str) -> dict:
    cmd = [
        "claude", "-p", "--output-format", "json", "--model", model,
        "--tools", "", "--setting-sources", "", "--no-session-persistence",
        "--system-prompt", system, "--json-schema", json.dumps(schema),
    ]  # fmt: skip
    # An API key loaded from .env for common.llm_api must not switch the CLI off the subscription.
    env = {k: v for k, v in os.environ.items() if k != "ANTHROPIC_API_KEY"}
    with tempfile.TemporaryDirectory() as cwd:
        proc = subprocess.run(
            cmd, input=prompt, capture_output=True, text=True, timeout=TIMEOUT_S, cwd=cwd, env=env
        )
    if proc.returncode != 0:
        raise RuntimeError(f"exit {proc.returncode}: {proc.stderr.strip()[:300]}")
    return json.loads(proc.stdout)


def call(
    task: str,
    version: str,
    system: str,
    prompt: str,
    schema: dict,
    input_ref: str,
    model: str = DEFAULT_MODEL,
    cache: dict[str, dict] | None = None,
    retry_failed: bool = False,
) -> Result:
    """Return the schema-valid JSON object for ``prompt``, from cache when possible.

    The CLI validates against ``schema`` itself (structured output); a call that errors or
    returns no structured output is retried once with the error appended, then recorded as failed.
    """
    key = cache_key(task, version, model, system, prompt, schema)
    hit = (cache if cache is not None else load_cache(task)).get(key)
    if hit and (hit["ok"] or not retry_failed):
        return Result(key, hit["ok"], hit["output"], hit.get("error"), True,
                      hit.get("seconds", 0.0), hit.get("model"), hit.get("cost_usd"))  # fmt: skip
    t0, error, out, used, cost = time.monotonic(), None, None, None, None
    for attempt in range(2):
        p = prompt if attempt == 0 else f"{prompt}\n\nYour previous answer failed: {error}"
        try:
            resp = _run_cli(system, p, schema, model)
            out = resp.get("structured_output")
            used = next(iter(resp.get("modelUsage") or {}), None)
            cost = resp.get("total_cost_usd")
            if resp.get("is_error") or not isinstance(out, dict):
                raise RuntimeError(f"no structured output ({resp.get('subtype')})")
            error = None
            break
        except (RuntimeError, json.JSONDecodeError, subprocess.TimeoutExpired) as e:
            error, out = str(e)[:500], None
    secs = round(time.monotonic() - t0, 1)
    rec = {
        "key": key, "task": task, "template_version": version, "model": used or model,
        "input_ref": input_ref, "output": out, "ok": out is not None, "error": error,
        "seconds": secs, "cost_usd": cost,
        "created_at": pd.Timestamp.now(tz="UTC").isoformat(),
    }  # fmt: skip
    _append(task, rec)
    return Result(key, rec["ok"], out, error, False, secs, rec["model"], cost)
