import re
from collections import Counter
from datetime import UTC, datetime

import pytest

from context_layer.simulate import build, load

NAME = re.compile(r"^(C|P|F|R)\d+$|^C\d+ \d+(\.\d+)?% \d{4}$|^C\d+ term loan$")


def test_same_seed_same_world_and_names_say_only_what_a_thing_is():
    a, b = build("sim", 20, 3), build("sim", 20, 3)
    assert [e.fact for e in a.facts] == [e.fact for e in b.facts]
    assert [e.fact for e in build("sim", 20, 4).facts] != [e.fact for e in a.facts]
    sectors = {n for n, node in a.nodes.items() if not node.labels}
    assert all(NAME.match(n) for n in a.nodes.keys() - sectors)


def test_every_fact_has_its_text_and_replaced_facts_end_once():
    w = build("sim", 40, 7)
    episodes = {e.uuid: e for e in w.episodes}
    mentioned = {(m.source_node_uuid, m.target_node_uuid) for m in w.mentions}
    for e in w.facts:
        (ep,) = e.episodes
        assert episodes[ep].valid_at == e.valid_at  # known when its text was published
        assert (ep, e.source_node_uuid) in mentioned and (ep, e.target_node_uuid) in mentioned
        assert e.invalid_at is None or e.invalid_at >= e.valid_at
    current = Counter(
        (e.source_node_uuid, e.target_node_uuid)
        for e in w.facts
        if e.name in ("RATES",) and e.invalid_at is None
    )
    assert max(current.values()) == 1  # one live rating per agency and issuer
    ceo = Counter(
        e.target_node_uuid
        for e in w.facts
        if e.name == "IS_CHIEF_EXECUTIVE_OF" and e.invalid_at is None
    )
    assert max(ceo.values()) == 1
    assert sum(e.invalid_at is not None for e in w.facts) > 0


async def test_load_writes_a_graph_the_view_reads_by_date(store):
    w = build("sim", 15, 7)
    out = await load(store, w, embed=False)
    assert (out["entities"], out["facts"], out["texts"]) == (
        len(w.nodes),
        len(w.facts),
        len(w.episodes),
    )
    full = await store.view("sim", 5000, None)
    assert full["totals"]["facts"] == len(w.facts)
    assert full["totals"]["episodes"] == len(w.episodes)
    labels = Counter(tuple(sorted(n["labels"])) for n in full["nodes"])
    assert labels[("Company", "Entity")] == 15
    june = await store.view("sim", 5000, datetime(2026, 6, 1, tzinfo=UTC))
    assert 0 < june["totals"]["facts"] < full["totals"]["facts"]
    with pytest.raises(ValueError, match="exists"):
        await load(store, build("sim", 15, 7), embed=False)
    again = await load(store, build("sim", 10, 7), embed=False, replace=True)
    assert (await store.view("sim", 5000, None))["totals"]["facts"] == again["facts"]
