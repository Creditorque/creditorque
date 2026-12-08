"""Fixtures: a real FalkorDB Lite file per test, and a fake Graphiti that writes what a model
would have extracted, so that no test calls a model or the network."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from types import SimpleNamespace

import pytest
from graphiti_core.edges import EntityEdge, EpisodicEdge
from graphiti_core.nodes import EntityNode, EpisodeType, EpisodicNode

from context_layer.config import Settings
from context_layer.store import Store


def at(day: str) -> datetime:
    return datetime.fromisoformat(day).replace(tzinfo=UTC)


@dataclass
class Out:
    episode: EpisodicNode
    nodes: list
    edges: list


@dataclass
class FakeGraphiti:
    """`add_episode` reads facts written as 'A -NAME-> B' lines; `search` returns the edges
    whose fact contains the query, in insertion order."""

    store: Store | None = None
    edges: list = field(default_factory=list)
    calls: list = field(default_factory=list)

    async def add_episode(self, *, name, episode_body, source, source_description,
                          reference_time, group_id, entity_types=None):  # fmt: skip
        self.calls.append((group_id, name, reference_time))
        self.entity_types = entity_types
        d = self.store.driver.clone(group_id)
        ep = EpisodicNode(name=name, group_id=group_id, source=EpisodeType.text,
                          source_description=source_description, content=episode_body,
                          valid_at=reference_time)  # fmt: skip
        await ep.save(d)
        nodes, edges = {}, []
        for line in episode_body.splitlines():
            a, rel, b = (x.strip() for x in line.replace("->", "-").split("-"))
            for n in (a, b):
                if n not in nodes:
                    nodes[n] = await self._node(d, group_id, n)
            e = await self._edge(d, group_id, nodes[a], rel, nodes[b], ep, reference_time)
            edges.append(e)
        for n in nodes.values():  # what Graphiti records: the episode mentions each entity
            mention = EpisodicEdge(source_node_uuid=ep.uuid, target_node_uuid=n.uuid,
                                   group_id=group_id, created_at=reference_time)  # fmt: skip
            await mention.save(d)
        return Out(ep, list(nodes.values()), edges)

    async def _node(self, d, g, name):
        rows, _, _ = await d.execute_query(
            "MATCH (n:Entity {name: $name}) RETURN n.uuid AS id", name=name
        )
        n = EntityNode(name=name, group_id=g, summary=f"about {name}")
        if rows:
            n.uuid = rows[0]["id"]
        else:
            await n.save(d)
        return n

    async def _edge(self, d, g, a, rel, b, ep, t):
        fact = f"{a.name} {rel.lower()} {b.name}"
        for e in self.edges:  # the same fact stated again: one edge, one more episode
            if e.fact == fact and e.group_id == g:
                e.episodes.append(ep.uuid)
                await e.save(d)
                return e
        e = EntityEdge(source_node_uuid=a.uuid, target_node_uuid=b.uuid, name=rel, fact=fact,
                       group_id=g, episodes=[ep.uuid], created_at=t, reference_time=t)  # fmt: skip
        await e.save(d)
        self.edges.append(e)
        return e

    async def search_(self, query, config, group_ids):
        """Ranks the latest facts first, which is the case the as-of filter must survive."""
        num_results = config.limit
        q = query.lower()
        hits = [e for e in self.edges if e.group_id in group_ids and q in e.fact.lower()]
        hits.sort(key=lambda e: e.reference_time, reverse=True)
        self.calls.append(("search", num_results))
        return SimpleNamespace(edges=hits[:num_results])


def settings(tmp_path, **kw) -> Settings:
    base = dict(store="lite", lite_path=str(tmp_path / "t.db"), host="", port=0, username=None,
                password=None, passcode="open-sesame", allowed_origin="https://site.test, http://localhost:3100",
                daily_writes=3, daily_searches=2, anthropic_key=None,
                openrouter_key=None)  # fmt: skip
    return Settings(**(base | kw))


@pytest.fixture
async def store(tmp_path):
    fake = FakeGraphiti()
    s = Store(settings(tmp_path), graphiti=fake)
    fake.store = s
    yield s
