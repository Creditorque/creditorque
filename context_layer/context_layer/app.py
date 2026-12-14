"""The Context Layer's HTTP API (design 09, section 3). Anyone may read and search; creating or
deleting a graph or adding a text needs the passcode."""

from __future__ import annotations

import hmac
from datetime import UTC, datetime, time

from fastapi import Depends, FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from context_layer import __version__, config
from context_layer.store import NotConfigured, NotFound, Store, require_models


class NewGraph(BaseModel):
    name: str


class Text(BaseModel):
    text: str = Field(max_length=config.MAX_TEXT)
    title: str = Field(default="", max_length=200)
    available_at: datetime | None = None  # when the text was published; defaults to now


class Ask(BaseModel):
    query: str = Field(max_length=500)
    as_of: str | None = None
    center: str | None = Field(default=None, max_length=64)  # an entity id: rank facts near it


def as_of_time(day: str | None) -> datetime | None:
    """A date on the page means the end of that day, UTC: everything published that day counts."""
    if not day:
        return None
    try:
        d = datetime.strptime(day, "%Y-%m-%d").date()
    except ValueError as e:
        raise HTTPException(422, "as_of is a date, YYYY-MM-DD") from e
    return datetime.combine(d, time.max, tzinfo=UTC)


def create_app(store: Store) -> FastAPI:
    s = store.s
    app = FastAPI(title="Context Layer", version=__version__)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[o.strip() for o in s.allowed_origin.split(",") if o.strip()],
        allow_methods=["GET", "POST"],
        allow_headers=["X-Passcode", "Content-Type"],
    )

    def passcode(x_passcode: str = Header(default="")) -> None:
        if not hmac.compare_digest(x_passcode.encode(), s.passcode.encode()):
            raise HTTPException(401, "wrong passcode")

    guard = [Depends(passcode)]

    async def run(coro):
        try:
            return await coro
        except NotFound as e:
            raise HTTPException(404, str(e)) from e
        except ValueError as e:
            raise HTTPException(422, str(e)) from e
        except NotConfigured as e:
            raise HTTPException(503, str(e)) from e

    async def models_ready() -> None:
        if store._graphiti is None:  # a store built with its own client (tests) needs no keys
            require_models(s)

    @app.get("/api/health")
    async def health() -> dict:
        return {"ok": True, "version": __version__, "store": s.store}

    @app.get("/api/unlock", dependencies=guard)
    async def unlock() -> dict:
        """Checks a passcode without writing anything: the page asks before it offers to add."""
        return {"ok": True}

    @app.get("/api/graphs")
    async def graphs() -> dict:
        return {"graphs": await store.graphs()}

    @app.post("/api/graphs", dependencies=guard)
    async def create(body: NewGraph) -> dict:
        return {"graph": await run(store.create(body.name))}

    # No page offers this, and CORS allows browsers GET and POST only: deleting is done by
    # hand, with the passcode, by whoever runs the service.
    @app.delete("/api/graphs/{graph}", dependencies=guard)
    async def delete(graph: str) -> dict:
        return {"deleted": await run(store.delete(graph))}

    @app.post("/api/graphs/{graph}/episodes", dependencies=guard)
    async def ingest(graph: str, body: Text) -> dict:
        now = datetime.now(UTC)
        at = body.available_at or now
        if at.tzinfo is None:
            raise HTTPException(422, "available_at needs a time zone")
        if at > now:
            raise HTTPException(422, "available_at is in the future")
        await run(store.require(graph))  # a missing graph is refused before it is counted
        await run(models_ready())  # and so is an ingest that cannot run
        if await store.bump("ingest", now) > s.daily_writes:
            raise HTTPException(429, f"the limit of {s.daily_writes} texts a day is reached")
        return await run(store.ingest(graph, body.text, body.title, at))

    @app.get("/api/graphs/{graph}/view")
    async def view(
        graph: str, limit: int = Query(config.VIEW_LIMIT, ge=1, le=5000), as_of: str | None = None
    ) -> dict:
        return await run(store.view(graph, limit, as_of_time(as_of)))

    @app.get("/api/graphs/{graph}/nodes/{node}/neighbors")
    async def neighbors(graph: str, node: str, as_of: str | None = None) -> dict:
        return await run(store.neighbors(graph, node, as_of_time(as_of)))

    @app.post("/api/graphs/{graph}/search")
    async def search(graph: str, body: Ask) -> dict:
        as_of = as_of_time(body.as_of)
        await run(store.require(graph))
        await run(models_ready())
        if await store.bump("search", datetime.now(UTC)) > s.daily_searches:
            raise HTTPException(429, f"the limit of {s.daily_searches} searches a day is reached")
        return await run(store.search(graph, body.query, as_of, body.center))

    @app.get("/api/graphs/{graph}/timeline")
    async def timeline(graph: str) -> dict:
        return await run(store.timeline(graph))

    @app.get("/api/graphs/{graph}/episodes/{episode}")
    async def episode(graph: str, episode: str, as_of: str | None = None) -> dict:
        return await run(store.episode(graph, episode, as_of_time(as_of)))

    return app
