"""Cached, rate-limited GET with retry. A request whose raw file exists is not re-sent."""

from __future__ import annotations

import json
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd

from common.store import data_root

RETRY_STATUS = {403, 429, 500, 502, 503, 504}
BACKOFF_S = (1, 2, 4)


class FetchError(RuntimeError):
    pass


class Fetcher:
    """GETs for one source: a shared minimum interval between requests, backoff 1/2/4 s."""

    def __init__(self, source: str, user_agent: str | None, rate_per_s: float):
        """``user_agent=None`` sends the standard library's own (some hosts reject others)."""
        self.source = source
        self.headers = {"Accept-Encoding": "identity"}
        if user_agent:
            self.headers["User-Agent"] = user_agent
        self.min_interval = 1.0 / rate_per_s
        self._lock = threading.Lock()
        self._last = 0.0
        self.requests = 0
        self.failures: list[str] = []
        self.started = pd.Timestamp.now(tz="UTC")

    def raw_path(self, key: str) -> Path:
        return data_root() / "raw" / self.source / key

    def _wait(self) -> None:
        with self._lock:
            delay = self._last + self.min_interval - time.monotonic()
            if delay > 0:
                time.sleep(delay)
            self._last = time.monotonic()

    def get(self, url: str, key: str, refresh: bool = False) -> Path:
        """Download ``url`` to ``data/raw/<source>/<key>`` unless cached; return the path."""
        path = self.raw_path(key)
        if path.exists() and not refresh:
            return path
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(path.name + ".part")
        for attempt in range(len(BACKOFF_S) + 1):
            self._wait()
            self.requests += 1
            try:
                req = urllib.request.Request(url, headers=self.headers)
                with urllib.request.urlopen(req, timeout=60) as resp, open(tmp, "wb") as out:
                    while chunk := resp.read(1 << 20):
                        out.write(chunk)
                tmp.replace(path)
                return path
            except urllib.error.HTTPError as e:
                if e.code not in RETRY_STATUS or attempt == len(BACKOFF_S):
                    self.failures.append(f"{e.code} {url}")
                    raise FetchError(f"{e.code} for {url}") from e
            except (urllib.error.URLError, TimeoutError) as e:
                if attempt == len(BACKOFF_S):
                    self.failures.append(f"{type(e).__name__} {url}")
                    raise FetchError(f"{e} for {url}") from e
            time.sleep(BACKOFF_S[attempt])
        raise AssertionError("unreachable")

    def log(self, **extra) -> None:
        """Append one line per fetch run to ``data/fetch_log.jsonl``."""
        rec = {
            "source": self.source,
            "started": self.started.isoformat(),
            "finished": pd.Timestamp.now(tz="UTC").isoformat(),
            "requests": self.requests,
            "failures": len(self.failures),
            "first_failures": self.failures[:5],
            **extra,
        }
        path = data_root() / "fetch_log.jsonl"
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a") as f:
            f.write(json.dumps(rec) + "\n")
