"""The HTTP API: passcode, origin, the daily limit, dates and errors."""

from __future__ import annotations

import httpx
import pytest

from context_layer.app import create_app
from tests.conftest import at

KEY = {"X-Passcode": "open-sesame"}


@pytest.fixture
async def client(store):
    app = create_app(store)
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://t") as c:
        yield c


async def test_anyone_may_read_but_only_the_passcode_may_write(client):
    assert (await client.get("/api/health")).json()["ok"]
    assert (await client.get("/api/graphs")).json() == {"graphs": []}
    for headers in ({}, {"X-Passcode": "wrong"}, {"X-Passcode": "open-sesame "}):
        assert (await client.get("/api/unlock", headers=headers)).status_code == 401
        r = await client.post("/api/graphs", json={"name": "g"}, headers=headers)
        assert r.status_code == 401
        r = await client.post("/api/graphs/g/episodes", json={"text": "a"}, headers=headers)
        assert r.status_code == 401
    assert (await client.get("/api/unlock", headers=KEY)).json() == {"ok": True}
    assert (await client.get("/api/graphs")).json() == {"graphs": []}  # nothing was created


async def test_only_the_listed_origins_may_call_from_a_browser(client):
    pre = {"Access-Control-Request-Method": "POST", "Access-Control-Request-Headers": "x-passcode"}
    for site in ("https://site.test", "http://localhost:3100"):
        ok = await client.options("/api/graphs", headers=pre | {"Origin": site})
        assert ok.headers["access-control-allow-origin"] == site
    bad = await client.options("/api/graphs", headers=pre | {"Origin": "https://elsewhere.test"})
    assert "access-control-allow-origin" not in bad.headers


async def test_create_ingest_view_and_search_round_trip(client):
    assert (await client.post("/api/graphs", json={"name": "news"}, headers=KEY)).status_code == 200
    r = await client.post("/api/graphs", json={"name": "Bad Name"}, headers=KEY)
    assert r.status_code == 422
    body = {"text": "Acme Corp -ISSUED-> Acme Notes", "title": "t",
            "available_at": "2026-03-01T09:00:00-05:00"}  # fmt: skip
    out = (await client.post("/api/graphs/news/episodes", json=body, headers=KEY)).json()
    assert [f["name"] for f in out["facts"]] == ["ISSUED"] and len(out["entities"]) == 2
    v = (await client.get("/api/graphs/news/view", headers=KEY)).json()
    assert v["totals"]["facts"] == 1
    # The text was published at 14:00 UTC on 1 March: known as of that day, not the day before.
    day = (await client.get("/api/graphs/news/view?as_of=2026-03-01", headers=KEY)).json()
    before = (await client.get("/api/graphs/news/view?as_of=2026-02-28", headers=KEY)).json()
    assert len(day["edges"]) == 1 and before["edges"] == []
    hits = await client.post("/api/graphs/news/search", json={"query": "acme"}, headers=KEY)
    assert [e["name"] for e in hits.json()["edges"]] == ["ISSUED"]
    early = {"query": "acme", "as_of": "2026-02-28"}
    hits = await client.post("/api/graphs/news/search", json=early, headers=KEY)
    assert hits.json()["edges"] == []
    node = v["nodes"][0]["id"]
    r = await client.get(f"/api/graphs/news/nodes/{node}/neighbors", headers=KEY)
    assert len(r.json()["edges"]) == 1


async def test_bad_requests_get_clear_errors(client):
    await client.post("/api/graphs", json={"name": "news"}, headers=KEY)
    cases = [
        ("post", "/api/graphs/missing/episodes", {"text": "A -B-> C"}, 404),
        ("post", "/api/graphs/news/episodes", {"text": "x" * 8001}, 422),
        ("post", "/api/graphs/news/episodes",
         {"text": "A -B-> C", "available_at": "2026-01-01T00:00:00"}, 422),  # no time zone
        ("post", "/api/graphs/news/episodes",
         {"text": "A -B-> C", "available_at": "2999-01-01T00:00:00Z"}, 422),  # future
        ("get", "/api/graphs/news/view?as_of=March", None, 422),
        ("get", "/api/graphs/news/view?limit=0", None, 422),
        ("post", "/api/graphs/news/search", {"query": " "}, 422),
    ]  # fmt: skip
    for method, url, body, code in cases:
        kw = {"json": body} if body is not None else {}
        r = await getattr(client, method)(url, headers=KEY, **kw)
        assert r.status_code == code, (url, body, r.text)


async def test_the_daily_limit_stops_ingests_with_429(client, store):
    await client.post("/api/graphs", json={"name": "news"}, headers=KEY)
    codes = []
    for k in range(4):
        r = await client.post("/api/graphs/news/episodes", json={"text": f"A{k} -B-> C"},
                              headers=KEY)  # fmt: skip
        codes.append(r.status_code)
    assert codes == [200, 200, 200, 429] and store.s.daily_writes == 3
    assert len(store.graphiti.calls) == 3
    r = await client.post("/api/graphs/missing/episodes", json={"text": "A -B-> C"}, headers=KEY)
    assert r.status_code == 404  # refused before the limit is consulted


async def test_searches_have_their_own_daily_limit(client):
    await client.post("/api/graphs", json={"name": "news"}, headers=KEY)
    codes = [
        (await client.post("/api/graphs/news/search", json={"query": "a"}, headers=KEY)).status_code
        for _ in range(3)
    ]
    assert codes == [200, 200, 429]
    r = await client.post("/api/graphs/news/episodes", json={"text": "A -B-> C"}, headers=KEY)
    assert r.status_code == 200  # ingests are counted apart


def test_settings_refuse_to_start_without_a_passcode_or_with_an_unknown_store(monkeypatch):
    from context_layer import config

    monkeypatch.setattr(config, "load_dotenv", lambda *a, **k: None)
    monkeypatch.setenv("CONTEXT_PASSCODE", "")
    with pytest.raises(ValueError, match="PASSCODE"):
        config.load()
    monkeypatch.setenv("CONTEXT_PASSCODE", "x")
    monkeypatch.setenv("CONTEXT_STORE", "disk")
    with pytest.raises(ValueError, match="CONTEXT_STORE"):
        config.load()
    monkeypatch.setenv("CONTEXT_STORE", "cloud")
    assert config.load().store == "cloud"


def test_the_utc_helper_refuses_naive_times():
    from datetime import datetime

    from context_layer.store import iso

    with pytest.raises(ValueError):
        iso(datetime(2026, 1, 1))
    assert iso(at("2026-01-01")) == "2026-01-01T00:00:00+00:00"


async def test_without_model_keys_reads_work_and_search_says_why_it_cannot(tmp_path):
    from context_layer.store import Store
    from tests.conftest import settings

    app = create_app(Store(settings(tmp_path)))  # no fake: the real Graphiti, no keys
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://t") as c:
        await c.post("/api/graphs", json={"name": "news"}, headers=KEY)
        assert (await c.get("/api/graphs/news/view", headers=KEY)).status_code == 200
        r = await c.post("/api/graphs/news/search", json={"query": "a"}, headers=KEY)
        assert r.status_code == 503 and "OPENROUTER_API_KEY" in r.json()["detail"]
        r = await c.post("/api/graphs/news/episodes", json={"text": "A -B-> C"}, headers=KEY)
        assert r.status_code == 503 and "ANTHROPIC_API_KEY" in r.json()["detail"]
        for _ in range(5):  # refused before counting: the daily limit (3) is never reached
            r = await c.post("/api/graphs/news/episodes", json={"text": "A"}, headers=KEY)
            assert r.status_code == 503


def test_a_key_can_come_from_a_file(monkeypatch, tmp_path):
    from context_layer import config

    monkeypatch.setattr(config, "load_dotenv", lambda *a, **k: None)
    monkeypatch.setenv("CONTEXT_PASSCODE", "x")
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    (tmp_path / "k.txt").write_text("\n  sk-or-test-value  \n")
    monkeypatch.setenv("OPENROUTER_API_KEY_FILE", str(tmp_path / "k.txt"))
    assert config.load().openrouter_key == "sk-or-test-value"
    monkeypatch.setenv("OPENROUTER_API_KEY", "from-env")  # the variable wins over the file
    assert config.load().openrouter_key == "from-env"


async def test_timeline_and_one_text_round_trip(client):
    await client.post("/api/graphs", json={"name": "news"}, headers=KEY)
    body = {"text": "Acme Corp -ISSUED-> Acme Notes", "title": "t",
            "available_at": "2026-03-01T09:00:00-05:00"}  # fmt: skip
    out = (await client.post("/api/graphs/news/episodes", json=body, headers=KEY)).json()
    days = (await client.get("/api/graphs/news/timeline", headers=KEY)).json()["days"]
    assert days == [{"day": "2026-03-01", "texts": 1, "entities": 2, "facts": 1, "ended": 0}]
    r = await client.get(f"/api/graphs/news/episodes/{out['episode']}", headers=KEY)
    assert r.json()["text"]["content"] == body["text"]
    r = await client.get(
        f"/api/graphs/news/episodes/{out['episode']}?as_of=2026-02-28", headers=KEY
    )
    assert r.status_code == 404
    v = (await client.get("/api/graphs/news/view", headers=KEY)).json()
    near = {"query": "acme", "center": v["nodes"][0]["id"]}
    hits = await client.post("/api/graphs/news/search", json=near, headers=KEY)
    assert [e["name"] for e in hits.json()["edges"]] == ["ISSUED"]


async def test_only_the_passcode_may_delete_a_graph_and_browsers_may_not(client):
    assert (await client.post("/api/graphs", json={"name": "old"}, headers=KEY)).status_code == 200
    assert (await client.delete("/api/graphs/old")).status_code == 401
    assert (await client.delete("/api/graphs/old", headers={"X-Passcode": "x"})).status_code == 401
    assert (await client.get("/api/graphs")).json() == {"graphs": ["old"]}
    r = await client.delete("/api/graphs/old", headers=KEY)
    assert r.json() == {"deleted": "old"}
    assert (await client.get("/api/graphs")).json() == {"graphs": []}
    assert (await client.delete("/api/graphs/old", headers=KEY)).status_code == 404
    pre = {"Access-Control-Request-Method": "DELETE", "Origin": "http://localhost:3100"}
    r = await client.options("/api/graphs/old", headers=pre)
    assert "DELETE" not in r.headers.get("access-control-allow-methods", "")
