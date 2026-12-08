"""Settings, read once from the environment (and a `.env` found from the working directory up)."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import find_dotenv, load_dotenv

# Claude does the extraction (Graphiti's default model); embeddings come through OpenRouter,
# whose endpoint has OpenAI's shape. Rationale: docs/design/09_context_layer.md, section 7.
LLM_MODEL = "claude-haiku-5-5"
EMBEDDING_MODEL = "openai/text-embedding-3-small"
OPENROUTER_URL = "https://openrouter.ai/api/v1"
MAX_TEXT = 8_000  # characters per pasted text: one episode, one extraction inside a function's time
VIEW_LIMIT = 300  # entities drawn at first; the page grows the view by clicks


@dataclass(frozen=True)
class Settings:
    store: str  # "lite" (an embedded FalkorDB file) or "cloud" (a hosted FalkorDB)
    lite_path: str
    host: str
    port: int
    username: str | None
    password: str | None
    passcode: str
    allowed_origin: str
    daily_writes: int
    daily_searches: int
    anthropic_key: str | None
    openrouter_key: str | None


def secret(name: str) -> str | None:
    """A key from `NAME`, or else from the file named by `NAME_FILE` (its first non-empty line),
    so that a key kept in a file need not be copied into the environment."""
    value = os.environ.get(name)
    if value:
        return value.strip()
    path = os.environ.get(f"{name}_FILE")
    if not path:
        return None
    lines = [x.strip() for x in Path(path).expanduser().read_text().splitlines() if x.strip()]
    return lines[0] if lines else None


def load() -> Settings:
    load_dotenv(find_dotenv(usecwd=True))
    env = os.environ.get
    store = env("CONTEXT_STORE", "lite")
    if store not in ("lite", "cloud"):
        raise ValueError(f"CONTEXT_STORE must be 'lite' or 'cloud', not {store!r}")
    passcode = env("CONTEXT_PASSCODE", "")
    if not passcode:
        raise ValueError("CONTEXT_PASSCODE is not set: the API refuses to run without one")
    return Settings(
        store=store,
        lite_path=env("FALKORDB_LITE_PATH", ".data/context.db"),
        host=env("FALKORDB_HOST", "localhost"),
        port=int(env("FALKORDB_PORT", "6379")),
        username=env("FALKORDB_USERNAME") or None,
        password=env("FALKORDB_PASSWORD") or None,
        passcode=passcode,
        allowed_origin=env("CONTEXT_ALLOWED_ORIGIN", "http://localhost:3100"),
        daily_writes=int(env("CONTEXT_DAILY_WRITES", "200")),
        daily_searches=int(env("CONTEXT_DAILY_SEARCHES", "1000")),
        anthropic_key=secret("ANTHROPIC_API_KEY"),
        openrouter_key=secret("OPENROUTER_API_KEY"),
    )
