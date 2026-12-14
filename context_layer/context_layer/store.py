"""The Context Layer over Graphiti and FalkorDB: graphs, ingest, view, search and the write limit.

Each graph is one Graphiti group, which the FalkorDB driver keeps as one FalkorDB graph. Reads for
the page go straight to the store in Cypher (the view and the neighbours); writes and search go
through Graphiti, which extracts with Claude and embeds through OpenRouter.

Time (design 09, section 4): a fact is known as of t when one of the episodes that state it has a
reference time (Graphiti's `valid_at` on the episode, set to the text's `available_at`) at or
before t. The fact's own `valid_at` is when it was true, not when it could be known, and is not
used for this.
"""

from __future__ import annotations

import re
from bisect import bisect_right
from collections import Counter
from datetime import UTC, datetime
from typing import Any

from graphiti_core import Graphiti
from graphiti_core.cross_encoder.client import CrossEncoderClient
from graphiti_core.driver.falkordb_driver import FalkorDriver
from graphiti_core.embedder.openai import OpenAIEmbedder, OpenAIEmbedderConfig
from graphiti_core.llm_client.anthropic_client import AnthropicClient
from graphiti_core.llm_client.config import LLMConfig
from graphiti_core.nodes import EpisodeType
from graphiti_core.search.search_config_recipes import EDGE_HYBRID_SEARCH_RRF

from context_layer import config
from context_layer.kinds import ENTITY_TYPES

NAME = re.compile(r"^[a-z0-9][a-z0-9_-]{0,47}$")
META = "_meta"  # the store's own graph: the daily write count
HIDDEN = {META, "default_db", FalkorDriver.default_group_id}


class NotFound(LookupError):
    pass


class NotConfigured(RuntimeError):
    """The model keys are missing: reads work, ingest and search cannot."""


def check_name(name: str) -> str:
    if not NAME.match(name) or name in HIDDEN:
        raise ValueError(
            "a graph name is 1 to 48 characters: lower-case letters, digits, '-' and '_', "
            "starting with a letter or digit"
        )
    return name


def iso(t: datetime) -> str:
    """The form Graphiti stores times in on FalkorDB, so that strings compare as times."""
    if t.tzinfo is None:
        raise ValueError("a time needs a time zone")
    return t.astimezone(UTC).isoformat()


def _time(v: Any) -> datetime:
    t = v if isinstance(v, datetime) else datetime.fromisoformat(v)
    return t if t.tzinfo else t.replace(tzinfo=UTC)


def _day(v: Any) -> str:
    return _time(v).date().isoformat()


class _Enders:
    """Which text ended a fact. Graphiti ends a fact while it adds the text that contradicts it:
    it stamps the fact's `expired_at` with the wall-clock time after it stamped that text's
    `created_at`, and texts are added one at a time. So the text that ended a fact is the last
    one created at or before the fact's `expired_at`. (The simulator stamps both with the
    publication time of the ending text, which keeps the rule.)"""

    def __init__(self, episodes: list[dict]):
        self.eps = sorted(episodes, key=lambda p: _time(p["created_at"]))
        self.keys = [_time(p["created_at"]) for p in self.eps]

    def __call__(self, expired_at: Any) -> dict | None:
        if not expired_at:
            return None
        i = bisect_right(self.keys, _time(expired_at))
        if not i:
            return None
        p = self.eps[i - 1]
        return {"id": p["id"], "title": p["title"], "available_at": p["available_at"]}


def _driver(s: config.Settings) -> FalkorDriver:
    if s.store == "lite":
        from redislite.async_falkordb_client import AsyncFalkorDB  # the `lite` extra

        return FalkorDriver(falkor_db=AsyncFalkorDB(dbfilename=s.lite_path))
    return FalkorDriver(host=s.host, port=s.port, username=s.username, password=s.password)


class _NoReranker(CrossEncoderClient):
    """Search here fuses ranks (RRF) and never reranks; Graphiti's default reranker would
    need an OpenAI key. This stands in for it and refuses to be used."""

    async def rank(self, query: str, passages: list[str]) -> list[tuple[str, float]]:
        raise RuntimeError("no cross-encoder is configured: search with reciprocal rank fusion")


def require_models(s: config.Settings) -> None:
    missing = [k for k, v in (("ANTHROPIC_API_KEY", s.anthropic_key),
                              ("OPENROUTER_API_KEY", s.openrouter_key)) if not v]  # fmt: skip
    if missing:
        raise NotConfigured(
            f"the backend has no {' or '.join(missing)}, so it cannot read text into the graph "
            "or search it; set the key(s) where the backend runs and restart it"
        )


def _graphiti(s: config.Settings, driver: FalkorDriver) -> Graphiti:
    require_models(s)
    return Graphiti(
        graph_driver=driver,
        llm_client=AnthropicClient(
            LLMConfig(api_key=s.anthropic_key, model=config.LLM_MODEL, small_model=config.LLM_MODEL)
        ),
        embedder=OpenAIEmbedder(
            OpenAIEmbedderConfig(
                api_key=s.openrouter_key,
                base_url=config.OPENROUTER_URL,
                embedding_model=config.EMBEDDING_MODEL,
            )
        ),
        cross_encoder=_NoReranker(),
    )


# Cypher. `$known` is the list of episode ids published by the as-of time (None: all of them).
_KNOWN = "MATCH (p:Episodic) WHERE p.valid_at <= $t RETURN collect(p.uuid) AS known"
_EDGE = (
    "r.uuid AS id, a.uuid AS source, b.uuid AS target, r.name AS name, r.fact AS fact, "
    "r.valid_at AS valid_at, r.invalid_at AS invalid_at, r.expired_at AS expired_at, "
    "r.episodes AS episodes"
)
_SEEN = "($known IS NULL OR any(u IN r.episodes WHERE u IN $known))"
_TOP = (
    f"MATCH (a:Entity)-[r:RELATES_TO]-(b:Entity) WHERE {_SEEN} "
    "WITH a, count(r) AS degree ORDER BY degree DESC, a.name LIMIT $limit "
    "RETURN collect(a.uuid) AS ids"
)
_AMONG = (
    f"MATCH (a:Entity)-[r:RELATES_TO]->(b:Entity) WHERE a.uuid IN $ids AND b.uuid IN $ids "
    f"AND {_SEEN} RETURN {_EDGE}"
)
_AROUND = (
    "MATCH (a:Entity)-[r:RELATES_TO]->(b:Entity) WHERE (a.uuid = $id OR b.uuid = $id) "
    f"AND {_SEEN} RETURN {_EDGE}"
)
_BY_ID = f"MATCH (a:Entity)-[r:RELATES_TO]->(b:Entity) WHERE r.uuid IN $ids RETURN {_EDGE}"
_NODES = (
    "MATCH (n:Entity) WHERE n.uuid IN $ids "
    "OPTIONAL MATCH (n)-[r:RELATES_TO]-(:Entity) WHERE "
    + _SEEN
    + " RETURN n.uuid AS id, n.name AS name, n.summary AS summary, labels(n) AS labels, "
    "count(r) AS degree"
)
# Totals as of the date: the episodes published by then, the entities they mention, their facts.
_COUNT_EPISODES = (
    "MATCH (p:Episodic) WHERE $known IS NULL OR p.uuid IN $known "
    "OPTIONAL MATCH (p)-[:MENTIONS]->(n:Entity) "
    "RETURN count(DISTINCT p) AS episodes, count(DISTINCT n) AS entities"
)
_COUNT_FACTS = f"MATCH (:Entity)-[r:RELATES_TO]->(:Entity) WHERE {_SEEN} RETURN count(r) AS facts"
_EPISODES = (
    "MATCH (p:Episodic) WHERE p.uuid IN $ids "
    "RETURN p.uuid AS id, p.name AS title, p.valid_at AS available_at"
)
_ALL_EPISODES = (
    "MATCH (p:Episodic) RETURN p.uuid AS id, p.name AS title, p.valid_at AS available_at, "
    "p.created_at AS created_at"
)
_ALL_FACTS = (
    "MATCH (:Entity)-[r:RELATES_TO]->(:Entity) "
    "RETURN r.episodes AS episodes, r.expired_at AS expired_at"
)
_FIRST_MENTIONS = "MATCH (p:Episodic)-[:MENTIONS]->(n:Entity) RETURN n.uuid AS id, p.valid_at AS at"
_ONE_EPISODE = (
    "MATCH (p:Episodic {uuid: $id}) RETURN p.uuid AS id, p.name AS title, "
    "p.valid_at AS available_at, p.content AS content, p.source_description AS source"
)
_MENTIONED = (
    "MATCH (p:Episodic {uuid: $id})-[:MENTIONS]->(n:Entity) "
    "RETURN n.uuid AS id, n.name AS name, labels(n) AS labels ORDER BY n.name"
)
_NEIGHBOURS = (  # as of a date, only through facts known by then
    f"MATCH (c:Entity {{uuid: $id}})-[r:RELATES_TO]-(n:Entity) WHERE {_SEEN} "
    "RETURN collect(DISTINCT n.uuid) AS ids"
)
_STATED = f"MATCH (a:Entity)-[r:RELATES_TO]->(b:Entity) WHERE $id IN r.episodes RETURN {_EDGE}"
_BUMP = "MERGE (c:Usage {day: $day, kind: $kind}) SET c.n = coalesce(c.n, 0) + 1 RETURN c.n AS n"
SEARCH_RESULTS = 20  # facts a search returns
SEARCH_POOL = 100  # fetched before the as-of filter, so that later facts do not crowd out earlier


class Store:
    def __init__(self, settings: config.Settings, graphiti: Any = None):
        self.s = settings
        self.driver = _driver(settings)
        self._graphiti = graphiti  # built on first ingest or search; tests pass a fake

    @property
    def graphiti(self):
        if self._graphiti is None:
            self._graphiti = _graphiti(self.s, self.driver)
        return self._graphiti

    async def _q(self, graph: str, cypher: str, **params) -> list[dict]:
        # Straight to the graph: a cloned Graphiti driver would start an index build on every call.
        res = await self.driver.client.select_graph(graph).query(cypher, params)
        header = [h[1] for h in res.header]
        return [dict(zip(header, row, strict=True)) for row in res.result_set]

    # Graphs -------------------------------------------------------------------------------
    async def graphs(self) -> list[str]:
        return sorted(g for g in await self.driver.client.list_graphs() if g not in HIDDEN)

    async def create(self, name: str) -> str:
        check_name(name)
        if name in await self.graphs():
            raise ValueError(f"graph {name!r} exists")
        d = self.driver.clone(name)  # starts its index build when a loop is running
        await (d._init_task or d.build_indices_and_constraints())  # once, and awaited
        return name

    async def delete(self, name: str) -> str:
        """Removes a graph and everything in it; the store keeps no copy."""
        await self.require(name)
        await self.driver.client.select_graph(name).delete()
        return name

    async def require(self, name: str) -> str:
        if check_name(name) not in await self.graphs():
            raise NotFound(f"no graph {name!r}")
        return name

    # Writes -------------------------------------------------------------------------------
    async def bump(self, kind: str, now: datetime) -> int:
        """Counts one use of `kind` (an ingest or a search) for the day (UTC) and returns the
        count. Kept in the store, so every serverless instance sees the same count."""
        rows = await self._q(META, _BUMP, day=now.astimezone(UTC).date().isoformat(), kind=kind)
        return int(rows[0]["n"])

    async def ingest(self, graph: str, text: str, title: str, available_at: datetime) -> dict:
        await self.require(graph)
        text = text.strip()
        if not text or len(text) > config.MAX_TEXT:
            raise ValueError(f"the text must have 1 to {config.MAX_TEXT} characters")
        out = await self.graphiti.add_episode(
            name=title.strip() or "Pasted text",
            episode_body=text,
            source=EpisodeType.text,
            source_description="text pasted on the Context Layer page",
            reference_time=available_at.astimezone(UTC),
            group_id=graph,
            entity_types=ENTITY_TYPES,
        )
        return {
            "episode": out.episode.uuid,
            "entities": [{"id": n.uuid, "name": n.name} for n in out.nodes],
            "facts": [{"id": e.uuid, "name": e.name, "fact": e.fact} for e in out.edges],
        }

    # Reads --------------------------------------------------------------------------------
    async def _known(self, graph: str, as_of: datetime | None) -> list[str] | None:
        if as_of is None:
            return None
        rows = await self._q(graph, _KNOWN, t=iso(as_of))
        return rows[0]["known"] if rows else []

    async def _payload(self, graph: str, edges: list[dict], ids: set[str], known) -> dict:
        """Shapes nodes and facts for the page. Each fact carries its sources (the texts that
        state it, oldest first), `known_at` (when the first was published) and, once a later
        text contradicted it, `ended_by` (that text) and `ended_known_at` (its publication).

        As of a date (`known` is a list) nothing written later may show: sources are only the
        texts published by then; a fact's end (`invalid_at`) shows only if the text that ended
        it was published by then; an entity's summary, rewritten by each text that mentions
        it, is withheld."""
        ids |= {e["source"] for e in edges} | {e["target"] for e in edges}
        nodes = await self._q(graph, _NODES, ids=sorted(ids), known=known) if ids else []
        seen = None if known is None else set(known)
        eps = sorted({u for e in edges for u in e["episodes"] if seen is None or u in seen})
        sources = {r["id"]: r for r in await self._q(graph, _EPISODES, ids=eps)} if eps else {}
        ended = any(e["expired_at"] for e in edges)
        enders = _Enders(await self._q(graph, _ALL_EPISODES)) if ended else None
        for e in edges:
            found = [sources[u] for u in e.pop("episodes") if u in sources]
            e["sources"] = sorted(found, key=lambda r: _time(r["available_at"]))
            e["known_at"] = e["sources"][0]["available_at"] if e["sources"] else None
            expired = e.pop("expired_at")  # internal: the ender is shown, not the stamp
            end = enders(expired) if enders else None
            if end and seen is not None and end["id"] not in seen:
                end = None
            e["ended_by"] = end
            e["ended_known_at"] = end["available_at"] if end else None
            if seen is not None and end is None:
                e["invalid_at"] = None
        if seen is not None:
            for n in nodes:
                n["summary"] = ""
        return {"nodes": nodes, "edges": edges, "dated": seen is not None}

    async def view(self, graph: str, limit: int, as_of: datetime | None) -> dict:
        await self.require(graph)
        known = await self._known(graph, as_of)
        top = await self._q(graph, _TOP, known=known, limit=limit)
        ids = set(top[0]["ids"]) if top else set()
        edges = await self._q(graph, _AMONG, ids=sorted(ids), known=known) if ids else []
        out = await self._payload(graph, edges, ids, known)
        counts = (await self._q(graph, _COUNT_EPISODES, known=known))[0]
        facts = (await self._q(graph, _COUNT_FACTS, known=known))[0]["facts"]
        out["totals"] = {
            "entities": counts["entities"],
            "facts": facts,
            "episodes": counts["episodes"],
        }
        return out

    async def neighbors(self, graph: str, node: str, as_of: datetime | None) -> dict:
        await self.require(graph)
        known = await self._known(graph, as_of)
        edges = await self._q(graph, _AROUND, id=node, known=known)
        # As of a date the entity itself shows only through a fact known by then: an entity
        # first named later must not appear, even with no facts.
        return await self._payload(graph, edges, {node} if known is None else set(), known)

    async def search(
        self, graph: str, query: str, as_of: datetime | None, center: str | None = None
    ) -> dict:
        """Hybrid search over facts: words (BM25) and meaning (embeddings), fused by rank.

        With `center` (an entity), a larger pool of matches is ordered by closeness first: facts
        on the entity, then facts on its neighbours, then the rest, each group in fused rank.
        Only matches are ranked: a walk from the entity (Graphiti's breadth-first search) would
        bring in facts that are near but say nothing about the question. Graphiti's own
        node-distance reranker measures only a fact's source end, and in credit text many facts
        point at the issuer ('R1 rates C1'), so it would rank them as far."""
        await self.require(graph)
        if not query.strip():
            raise ValueError("the query is empty")
        known = await self._known(graph, as_of)
        pool = SEARCH_POOL if known is not None or center else SEARCH_RESULTS
        # `Graphiti.search` writes the limit into a shared config before it awaits, so two
        # searches at once could swap limits; a private copy through `search_` cannot.
        recipe = EDGE_HYBRID_SEARCH_RRF.model_copy(update={"limit": pool})
        found = (await self.graphiti.search_(query.strip(), config=recipe, group_ids=[graph])).edges
        keep = [e for e in found if known is None or any(u in known for u in e.episodes)]
        if center:
            rows = await self._q(graph, _NEIGHBOURS, id=center, known=known)
            near = set(rows[0]["ids"]) if rows else set()

            def closeness(e) -> int:
                ends = {e.source_node_uuid, e.target_node_uuid}
                return 0 if center in ends else 1 if ends & near else 2

            keep.sort(key=closeness)  # stable: fused rank within each group
        keep = keep[:SEARCH_RESULTS]
        ids = sorted(e.uuid for e in keep)
        edges = await self._q(graph, _BY_ID, ids=ids) if ids else []
        order = {e.uuid: i for i, e in enumerate(keep)}
        edges.sort(key=lambda e: order[e["id"]])
        return await self._payload(graph, edges, set(), known)

    async def timeline(self, graph: str) -> dict:
        """What became known each day (UTC): texts published, entities first mentioned, facts
        first stated and facts ended. The page sums these up to any date for its totals and
        draws the texts as a bar per week."""
        await self.require(graph)
        eps = await self._q(graph, _ALL_EPISODES)
        published = {p["id"]: p["available_at"] for p in eps}
        enders = _Enders(eps)
        days: dict[str, Counter] = {}

        def count(day: str, what: str) -> None:
            days.setdefault(day, Counter())[what] += 1

        for p in eps:
            count(_day(p["available_at"]), "texts")
        first: dict[str, datetime] = {}
        for r in await self._q(graph, _FIRST_MENTIONS):
            t = _time(r["at"])
            if r["id"] not in first or t < first[r["id"]]:
                first[r["id"]] = t
        for t in first.values():
            count(t.date().isoformat(), "entities")
        for r in await self._q(graph, _ALL_FACTS):
            stated = [_time(published[u]) for u in r["episodes"] if u in published]
            if stated:
                count(min(stated).date().isoformat(), "facts")
            end = enders(r["expired_at"])
            if end:
                count(_day(end["available_at"]), "ended")
        keys = ("texts", "entities", "facts", "ended")
        return {"days": [{"day": d, **{k: c[k] for k in keys}} for d, c in sorted(days.items())]}

    async def episode(self, graph: str, episode: str, as_of: datetime | None) -> dict:
        """One text: its words, the entities it mentions and the facts it states."""
        await self.require(graph)
        rows = await self._q(graph, _ONE_EPISODE, id=episode)
        if not rows or (as_of is not None and _time(rows[0]["available_at"]) > as_of):
            raise NotFound(f"no text {episode!r}" + (" published by then" if rows else ""))
        known = await self._known(graph, as_of)
        facts = await self._q(graph, _STATED, id=episode)
        out = await self._payload(graph, facts, set(), known)
        return {
            "text": rows[0],
            "entities": await self._q(graph, _MENTIONED, id=episode),
            "edges": out["edges"],
            "nodes": out["nodes"],
            "dated": out["dated"],
        }
