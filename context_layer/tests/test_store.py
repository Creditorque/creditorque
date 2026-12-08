"""The store on a real FalkorDB Lite file: graphs, the view, time, search and the write count."""

from __future__ import annotations

import pytest

from context_layer.store import NotFound, check_name, iso
from tests.conftest import at

FACTS_MAR = "Acme Corp -ISSUED-> Acme 2030 Notes\nAcme Corp -RATED_BY-> Rating Agency"
FACTS_JUN = "Acme Corp -DOWNGRADED_BY-> Rating Agency\nBeta Ltd -ACQUIRED-> Acme Corp"


async def fill(store, graph="g1"):
    await store.create(graph)
    await store.ingest(graph, FACTS_MAR, "March note", at("2026-03-01T09:00:00"))
    await store.ingest(graph, FACTS_JUN, "June news", at("2026-06-15T14:30:00"))


def names(view):
    return sorted(e["name"] for e in view["edges"])


async def test_graphs_are_listed_created_once_and_named_safely(store):
    assert await store.graphs() == []
    await store.create("credit-news")
    await store.bump("ingest", at("2026-01-01T00:00:00"))  # makes the hidden metadata graph
    assert await store.graphs() == ["credit-news"]
    with pytest.raises(ValueError, match="exists"):
        await store.create("credit-news")
    for bad in ("", "Has Caps", "_meta", "a/b", "x" * 49, "-lead"):
        with pytest.raises(ValueError):
            check_name(bad)
    with pytest.raises(NotFound):
        await store.view("missing", 10, None)


async def test_ingest_then_view_shows_every_entity_and_fact_with_its_source(store):
    await fill(store)
    v = await store.view("g1", 300, None)
    assert {n["name"] for n in v["nodes"]} == {
        "Acme Corp", "Acme 2030 Notes", "Rating Agency", "Beta Ltd"
    }  # fmt: skip
    assert names(v) == ["ACQUIRED", "DOWNGRADED_BY", "ISSUED", "RATED_BY"]
    assert v["totals"] == {"entities": 4, "facts": 4, "episodes": 2}
    acme = next(n for n in v["nodes"] if n["name"] == "Acme Corp")
    assert acme["degree"] == 4 and acme["summary"] == "about Acme Corp"
    issued = next(e for e in v["edges"] if e["name"] == "ISSUED")
    assert issued["fact"] == "Acme Corp issued Acme 2030 Notes"
    assert [s["title"] for s in issued["sources"]] == ["March note"]
    assert issued["sources"][0]["available_at"] == iso(at("2026-03-01T09:00:00"))


async def test_known_as_of_keeps_only_facts_published_by_then(store):
    await fill(store)
    assert names(await store.view("g1", 300, at("2026-02-28T23:59:59"))) == []
    march = await store.view("g1", 300, at("2026-06-15T14:29:59"))
    assert names(march) == ["ISSUED", "RATED_BY"]
    assert {n["name"] for n in march["nodes"]} == {"Acme Corp", "Acme 2030 Notes", "Rating Agency"}
    assert next(n for n in march["nodes"] if n["name"] == "Acme Corp")["degree"] == 2
    assert march["totals"] == {"entities": 3, "facts": 2, "episodes": 1}
    assert len(names(await store.view("g1", 300, at("2026-06-15T14:30:00")))) == 4
    none = await store.view("g1", 300, at("2026-01-01T00:00:00"))
    assert none["totals"] == {"entities": 0, "facts": 0, "episodes": 0} and none["nodes"] == []


async def test_a_fact_restated_later_is_known_from_its_first_publication(store):
    await fill(store)
    await store.ingest("g1", "Acme Corp -ISSUED-> Acme 2030 Notes", "Repeat", at("2026-09-01"))
    v = await store.view("g1", 300, at("2026-04-01T00:00:00"))
    issued = next(e for e in v["edges"] if e["name"] == "ISSUED")
    assert [s["title"] for s in issued["sources"]] == ["March note"]  # not the later restatement
    assert v["totals"]["facts"] == 2  # as of April: the two March facts
    now = await store.view("g1", 300, None)
    issued = next(e for e in now["edges"] if e["name"] == "ISSUED")
    assert [s["title"] for s in issued["sources"]] == ["March note", "Repeat"]


async def end_issued_in_june(store):
    """What Graphiti does when the June text contradicts the March fact: while adding that text
    (created after the March one) it sets the fact's end and stamps when it did so."""
    d = store.driver.client.select_graph("g1")
    for title, made in (
        ("March note", "2026-03-01T14:00:01"),
        ("June news", "2026-06-15T14:30:01"),
    ):
        await d.query(
            "MATCH (p:Episodic {name: $n}) SET p.created_at = $t",
            {"n": title, "t": made + "+00:00"},
        )
    ended = "2026-06-15T14:30:00+00:00"
    await d.query(
        "MATCH ()-[r:RELATES_TO {name: 'ISSUED'}]->() SET r.invalid_at = $t, r.expired_at = $x",
        {"t": ended, "x": "2026-06-15T14:30:02+00:00"},
    )
    return d


async def test_a_dated_view_withholds_what_later_texts_rewrite(store):
    await fill(store)
    d = await end_issued_in_june(store)
    await d.query("MATCH (n:Entity {name: 'Acme Corp'}) SET n.summary = 'rewritten in June'")
    early = await store.view("g1", 300, at("2026-04-01T00:00:00"))
    issued = next(e for e in early["edges"] if e["name"] == "ISSUED")
    assert issued["invalid_at"] is None and early["dated"]
    assert all(n["summary"] == "" for n in early["nodes"])
    later = await store.view("g1", 300, None)
    issued = next(e for e in later["edges"] if e["name"] == "ISSUED")
    assert issued["invalid_at"] == "2026-06-15T14:30:00+00:00" and not later["dated"]
    acme = next(n for n in later["nodes"] if n["name"] == "Acme Corp")
    assert acme["summary"] == "rewritten in June"
    hits = await store.search("g1", "acme", at("2026-04-01T00:00:00"))
    assert hits["dated"] and all(e["invalid_at"] is None for e in hits["edges"])
    around = await store.neighbors("g1", acme["id"], at("2026-04-01T00:00:00"))
    assert all(n["summary"] == "" for n in around["nodes"])


async def test_the_view_keeps_the_best_connected_entities_and_grows_by_neighbours(store):
    await fill(store)
    v = await store.view("g1", 1, None)
    assert [n["name"] for n in v["nodes"]] == ["Acme Corp"] and v["edges"] == []
    acme = v["nodes"][0]["id"]
    around = await store.neighbors("g1", acme, None)
    assert len(around["edges"]) == 4 and len(around["nodes"]) == 4
    early = await store.neighbors("g1", acme, at("2026-03-02T00:00:00"))
    assert names(early) == ["ISSUED", "RATED_BY"]


async def test_graphs_are_separate(store):
    await fill(store, "g1")
    await store.create("g2")
    await store.ingest("g2", "Gamma Inc -ISSUED-> Gamma Bond", "Other", at("2026-05-01"))
    assert names(await store.view("g2", 300, None)) == ["ISSUED"]
    assert len(names(await store.view("g1", 300, None))) == 4


async def test_ingest_refuses_empty_or_long_text_and_stores_utc(store):
    await store.create("g1")
    for text in ("   ", "x" * 8001):
        with pytest.raises(ValueError, match="characters"):
            await store.ingest("g1", text, "", at("2026-01-01"))
    await store.ingest("g1", "A -B-> C", "  ", at("2026-01-01"))
    group, title, t = store.graphiti.calls[-1]
    assert (group, title, t.utcoffset().total_seconds()) == ("g1", "Pasted text", 0)


async def test_ingest_asks_for_the_five_entity_types_and_the_view_returns_their_labels(store):
    await store.create("g1")
    await store.ingest("g1", "A -B-> C", "", at("2026-01-01"))
    assert set(store.graphiti.entity_types) == {
        "Company",
        "DebtInstrument",
        "RatingAgency",
        "FinancialFirm",
        "Person",
    }
    await store._q("g1", "MATCH (n:Entity {name: 'A'}) SET n:Company")
    view = await store.view("g1", 10, None)
    labels = {n["name"]: set(n["labels"]) for n in view["nodes"]}
    assert labels["A"] == {"Entity", "Company"} and labels["C"] == {"Entity"}


async def test_search_returns_matching_facts_known_by_the_date_in_rank_order(store):
    await fill(store)
    hits = await store.search("g1", "acme corp", None)
    assert [e["name"] for e in hits["edges"]] == ["DOWNGRADED_BY", "ACQUIRED", "ISSUED", "RATED_BY"]
    early = await store.search("g1", "acme corp", at("2026-03-31T00:00:00"))
    assert [e["name"] for e in early["edges"]] == ["ISSUED", "RATED_BY"]
    assert (await store.search("g1", "nothing like it", None))["edges"] == []
    with pytest.raises(ValueError):
        await store.search("g1", "  ", None)


async def test_usage_is_counted_per_day_and_per_kind(store):
    assert [await store.bump("ingest", at("2026-01-01T10:00:00")) for _ in range(3)] == [1, 2, 3]
    assert await store.bump("search", at("2026-01-01T11:00:00")) == 1
    assert await store.bump("ingest", at("2026-01-02T00:00:00")) == 1


async def test_search_as_of_is_not_crowded_out_by_later_facts(store):
    await store.create("g1")
    await store.ingest("g1", "Acme Corp -ISSUED-> Old Bond", "Early", at("2026-01-01"))
    later = "\n".join(f"Acme Corp -FILED_{k}-> Report {k}" for k in range(30))
    await store.ingest("g1", later, "Late", at("2026-05-01"))
    hits = await store.search("g1", "acme corp", at("2026-02-01T00:00:00"))
    assert [e["name"] for e in hits["edges"]] == ["ISSUED"]  # 30 later facts rank above it
    assert len((await store.search("g1", "acme corp", None))["edges"]) == 20


async def test_a_dated_neighbour_request_does_not_reveal_a_later_entity(store):
    await fill(store)
    beta = next(n for n in (await store.view("g1", 300, None))["nodes"] if n["name"] == "Beta Ltd")
    early = await store.neighbors("g1", beta["id"], at("2026-04-01T00:00:00"))
    assert early == {"nodes": [], "edges": [], "dated": True}  # Beta Ltd is first named in June
    now = await store.neighbors("g1", beta["id"], None)
    assert sorted(n["name"] for n in now["nodes"]) == ["Acme Corp", "Beta Ltd"]


async def test_each_search_asks_for_its_own_number_of_results(store):
    await fill(store)
    await store.search("g1", "acme", at("2026-04-01T00:00:00"))
    await store.search("g1", "acme", None)
    assert [c for c in store.graphiti.calls if c[0] == "search"] == [
        ("search", 100),
        ("search", 20),
    ]
    from graphiti_core.search.search_config_recipes import EDGE_HYBRID_SEARCH_RRF

    assert EDGE_HYBRID_SEARCH_RRF.limit == 10  # the shared recipe is left as Graphiti ships it


async def test_a_fact_names_the_text_that_ended_it_once_that_text_is_published(store):
    await fill(store)
    await end_issued_in_june(store)
    full = await store.view("g1", 300, None)
    issued = next(e for e in full["edges"] if e["name"] == "ISSUED")
    assert issued["ended_by"]["title"] == "June news"
    assert issued["ended_known_at"] == issued["ended_by"]["available_at"]
    assert issued["known_at"] == issued["sources"][0]["available_at"]
    july = await store.view("g1", 300, at("2026-07-01T00:00:00"))
    issued = next(e for e in july["edges"] if e["name"] == "ISSUED")
    assert issued["invalid_at"] == "2026-06-15T14:30:00+00:00"  # its end is public by July
    assert issued["ended_by"]["title"] == "June news"
    april = await store.view("g1", 300, at("2026-04-01T00:00:00"))
    issued = next(e for e in april["edges"] if e["name"] == "ISSUED")
    assert issued["ended_by"] is None and issued["ended_known_at"] is None
    live = next(e for e in full["edges"] if e["name"] == "RATED_BY")
    assert live["ended_by"] is None


async def test_the_timeline_counts_what_became_known_each_day(store):
    await fill(store)
    await end_issued_in_june(store)
    days = (await store.timeline("g1"))["days"]
    assert days == [
        {"day": "2026-03-01", "texts": 1, "entities": 3, "facts": 2, "ended": 0},
        {"day": "2026-06-15", "texts": 1, "entities": 1, "facts": 2, "ended": 1},
    ]


async def test_one_text_shows_its_words_entities_and_facts_and_not_before_it_is_published(store):
    await fill(store)
    june = next(
        s for e in (await store.view("g1", 300, None))["edges"] for s in e["sources"]
        if s["title"] == "June news"
    )  # fmt: skip
    out = await store.episode("g1", june["id"], None)
    assert out["text"]["content"] == FACTS_JUN and out["text"]["title"] == "June news"
    assert [n["name"] for n in out["entities"]] == ["Acme Corp", "Beta Ltd", "Rating Agency"]
    assert sorted(e["name"] for e in out["edges"]) == ["ACQUIRED", "DOWNGRADED_BY"]
    assert (await store.episode("g1", june["id"], at("2026-07-01T00:00:00")))["dated"]
    with pytest.raises(NotFound, match="published by then"):
        await store.episode("g1", june["id"], at("2026-04-01T00:00:00"))
    with pytest.raises(NotFound):
        await store.episode("g1", "no-such-id", None)


async def test_search_near_an_entity_ranks_its_facts_then_its_neighbours_facts_first(store):
    await fill(store)
    await store.ingest("g1", "Gamma Inc -SUPPLIES-> Delta Co", "Far news", at("2026-07-01"))
    beta = next(n for n in (await store.view("g1", 300, None))["nodes"] if n["name"] == "Beta Ltd")
    plain = await store.search("g1", "co", None)  # every fact here holds "co"
    assert [e["name"] for e in plain["edges"]][:2] == ["SUPPLIES", "DOWNGRADED_BY"]
    near = await store.search("g1", "co", None, center=beta["id"])
    # On Beta itself, then on its neighbour Acme (in fused rank), then the rest.
    assert [e["name"] for e in near["edges"]] == [
        "ACQUIRED", "DOWNGRADED_BY", "ISSUED", "RATED_BY", "SUPPLIES",
    ]  # fmt: skip
    assert store.graphiti.calls[-1] == ("search", 100)  # a larger pool to order


async def test_a_dated_search_near_an_entity_orders_by_the_links_known_by_then(store):
    await store.create("g2")
    # Wolf's fact outranks Yoke's (same time, written first); neither touches Centre in March.
    march = "Centre Co -ISSUED-> Bond Co\nZulu Co -SUPPLIES-> Wolf Co\nXray Co -SELLS_TO-> Yoke Co"
    await store.ingest("g2", march, "March", at("2026-03-01"))
    await store.ingest("g2", "Centre Co -BUYS-> Yoke Co", "September", at("2026-09-01"))
    view = await store.view("g2", 300, None)
    centre = next(n["id"] for n in view["nodes"] if n["name"] == "Centre Co")
    april = await store.search("g2", "co", at("2026-04-01"), center=centre)
    # Yoke becomes Centre's neighbour only in September: in April Xray's fact is not near.
    assert [e["name"] for e in april["edges"]] == ["ISSUED", "SUPPLIES", "SELLS_TO"]
    later = await store.search("g2", "co", None, center=centre)
    assert [e["name"] for e in later["edges"]][:3] == ["BUYS", "ISSUED", "SELLS_TO"]
