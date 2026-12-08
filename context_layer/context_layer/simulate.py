"""A simulated bond market written straight into a graph: no model calls, built in seconds.

What an ingest of real news would produce, made by rules instead of read by a model: entities,
facts, the texts that state them, and the time each became known. Names say only what a thing
is: C12 a company, P40 a person, F3 a bank, fund or adviser, R1 a rating agency, a bond
'C12 6.25% 2031', a loan 'C12 term loan'. Nothing here describes a real market.

One year in two parts. On the first days of January each company gets a profile text: its
sector, chief executive and finance chief, ratings, bonds, loan and lender, holders, major
customers and owner. Then events through the year: rating actions, new bonds, funds buying and
selling, management changes, acquisitions, lost and won contracts, covenant requests,
distressed exchanges and missed coupons. Some events cause later ones (a downgrade can put the
issuer's suppliers on negative outlook; a buyout can bring a downgrade), so the graph carries
second-order links a reader can follow. A fact a later event replaces (a rating, a chief
executive, a holding, a contract) is ended at that event's time, as Graphiti would end it.

    uv run --extra lite python -m context_layer.simulate --graph bond-market \
        [--companies 100] [--seed 7] [--replace] [--no-embed]

It writes to the store the settings name (`CONTEXT_STORE`); stop a local server on the same
FalkorDB Lite file first. Embeddings (one OpenRouter call per 500 texts) let search find the
facts; `--no-embed` writes a constant vector instead, so search then ranks by words alone.
"""

from __future__ import annotations

import argparse
import asyncio
import heapq
import math
import random
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta

from graphiti_core.edges import EntityEdge, EpisodicEdge
from graphiti_core.nodes import EntityNode, EpisodeType, EpisodicNode
from graphiti_core.utils.bulk_utils import add_nodes_and_edges_bulk

from context_layer import config
from context_layer.store import Store, check_name

SCALE = [
    "AAA",
    "AA+",
    "AA",
    "AA-",
    "A+",
    "A",
    "A-",
    "BBB+",
    "BBB",
    "BBB-",
    "BB+",
    "BB",
    "BB-",
    "B+",
    "B",
    "B-",
    "CCC+",
    "CCC",
    "CCC-",
    "CC",
    "C",
    "D",
]
SECTORS = [
    "Energy",
    "Utilities",
    "Retail",
    "Healthcare",
    "Telecom",
    "Industrials",
    "Real estate",
    "Technology",
]
AGENCIES = 3
BANKS, FUNDS, ADVISERS = 8, 12, 4  # F1-F8 banks, F9-F20 funds, F21-F24 advisers
START = datetime(2026, 1, 2, 14, tzinfo=UTC)
END = datetime(2026, 12, 4, 21, tzinfo=UTC)
EMBED_DIM = 1024  # OpenAIEmbedderConfig's default, which the service uses
# Rows per write query. The hosted store's free tier refuses a query over its memory cap, and
# 1,858 facts with their vectors in one query exceeded it; 200 is about 1 MB of vectors.
WRITE_ROWS = 200
REASONS = [
    "higher leverage",
    "weaker cash flow",
    "refinancing risk",
    "falling margins",
    "a larger capital spending plan",
    "slower sales",
]


def article(word: str) -> str:
    """The word with its indefinite article: 'an energy', 'a retail'."""
    return f"{'an' if word[0].lower() in 'aeiou' else 'a'} {word}"


@dataclass
class World:
    graph: str
    episodes: list[EpisodicNode] = field(default_factory=list)
    mentions: list[EpisodicEdge] = field(default_factory=list)
    nodes: dict[str, EntityNode] = field(default_factory=dict)  # by name
    facts: list[EntityEdge] = field(default_factory=list)


@dataclass
class Company:
    name: str
    sector: str
    ratings: dict[str, int]  # agency -> notch on SCALE
    rated: dict[str, EntityEdge] = field(default_factory=dict)  # agency -> current RATES fact
    ceo: EntityEdge | None = None
    ceo_name: str = ""
    cfo: EntityEdge | None = None
    bonds: list[str] = field(default_factory=list)
    loan: str = ""
    lender: str = ""
    customers: dict[str, EntityEdge] = field(default_factory=dict)  # customer -> fact
    holders: dict[tuple[str, str], EntityEdge] = field(default_factory=dict)  # (fund, bond)
    distressed: bool = False

    def notch(self) -> int:
        return max(self.ratings.values())


class _Sim:
    def __init__(self, graph: str, companies: int, seed: int):
        self.w = World(graph)
        self.rng = random.Random(seed)
        self.people = 0
        self.agencies = [f"R{i}" for i in range(1, AGENCIES + 1)]
        self.banks = [f"F{i}" for i in range(1, BANKS + 1)]
        self.funds = [f"F{i}" for i in range(BANKS + 1, BANKS + FUNDS + 1)]
        self.advisers = [f"F{i}" for i in range(BANKS + FUNDS + 1, BANKS + FUNDS + ADVISERS + 1)]
        self.cos: dict[str, Company] = {}
        self.n = companies
        self.queue: list[tuple[datetime, int, str, tuple]] = []  # follow-up events
        self.seq = 0

    # Records ------------------------------------------------------------------------------
    def entity(self, name: str, kind: str | None, summary: str) -> str:
        if name not in self.w.nodes:
            self.w.nodes[name] = EntityNode(
                name=name,
                group_id=self.w.graph,
                labels=[kind] if kind else [],
                summary=summary,
                created_at=START,
            )
        return name

    def person(self, role: str, company: str) -> str:
        self.people += 1
        return self.entity(f"P{self.people}", "Person", f"{role} of {company}")

    def bond(self, company: str, year: int) -> str:
        coupon = round((3.0 + 0.3 * self.cos[company].notch()) * 8) / 8 + self.rng.choice(
            [0, 0.125, 0.25]
        )
        name = f"{company} {coupon:.3f}".rstrip("0").rstrip(".") + f"% {year}"
        return self.entity(name, "DebtInstrument", f"notes of {company} due {year}")

    def text(
        self, title: str, t: datetime, facts: list[tuple[str, str, str, str]], extra: str = ""
    ) -> list[EntityEdge]:
        """One episode stating `facts` (source, NAME, target, sentence); returns the facts."""
        body = " ".join([s for *_, s in facts] + ([extra] if extra else []))
        ep = EpisodicNode(
            name=title,
            group_id=self.w.graph,
            source=EpisodeType.text,
            content=body,
            source_description="simulated bond market",
            valid_at=t,
            created_at=t,
        )
        self.w.episodes.append(ep)
        out, named = [], []
        for a, rel, b, sentence in facts:
            e = EntityEdge(
                source_node_uuid=self.w.nodes[a].uuid,
                target_node_uuid=self.w.nodes[b].uuid,
                name=rel,
                fact=sentence,
                group_id=self.w.graph,
                episodes=[ep.uuid],
                created_at=t,
                valid_at=t,
                reference_time=t,
            )
            self.w.facts.append(e)
            ep.entity_edges.append(e.uuid)
            out.append(e)
            named += [a, b]
        for name in dict.fromkeys(named):
            self.w.mentions.append(
                EpisodicEdge(
                    source_node_uuid=ep.uuid,
                    target_node_uuid=self.w.nodes[name].uuid,
                    group_id=self.w.graph,
                    created_at=t,
                )
            )
        return out

    @staticmethod
    def end(e: EntityEdge | None, t: datetime) -> None:
        if e is not None and e.invalid_at is None:
            e.invalid_at = e.expired_at = t

    def later(self, t: datetime, days: tuple[int, int], kind: str, *args) -> None:
        when = t + timedelta(days=self.rng.randint(*days), hours=self.rng.randint(0, 6))
        if when < END:
            self.seq += 1
            heapq.heappush(self.queue, (when, self.seq, kind, args))

    # The year -----------------------------------------------------------------------------
    def build(self) -> World:
        for s in SECTORS:
            self.entity(s, None, f"the {s.lower()} sector")
        for a in self.agencies:
            self.entity(a, "RatingAgency", "a credit rating agency")
        for f in self.banks:
            self.entity(f, "FinancialFirm", "a bank that lends to and underwrites for issuers")
        for f in self.funds:
            self.entity(f, "FinancialFirm", "a fund that buys corporate bonds and companies")
        for f in self.advisers:
            self.entity(f, "FinancialFirm", "a restructuring adviser")
        names = [f"C{i}" for i in range(1, self.n + 1)]
        for c in names:
            raters = self.rng.sample(self.agencies, self.rng.choice([1, 2, 2]))
            base = min(16, max(5, round(self.rng.gauss(10.5, 2.3))))
            ratings = {a: min(16, max(4, base + self.rng.choice([-1, 0, 0, 1]))) for a in raters}
            self.cos[c] = Company(c, self.rng.choice(SECTORS), ratings)
            self.entity(c, "Company", f"{article(self.cos[c].sector.lower())} company")
        for i, c in enumerate(names):
            self.profile(c, START + timedelta(hours=i * 96 / self.n))
        events = round(self.n * 3)
        for i in range(events):
            t = START + timedelta(days=10) + (END - START - timedelta(days=10)) * (i / events)
            while self.queue and self.queue[0][0] <= t:
                when, _, kind, args = heapq.heappop(self.queue)
                getattr(self, kind)(when, *args)
            self.event(t + timedelta(minutes=self.rng.randint(0, 600)))
        return self.w

    def profile(self, c: str, t: datetime) -> None:
        co = self.cos[c]
        ceo, cfo = self.person("chief executive", c), self.person("chief financial officer", c)
        co.loan = self.entity(f"{c} term loan", "DebtInstrument", f"a term loan to {c}")
        co.lender = self.rng.choice(self.banks)
        co.bonds = [
            self.bond(c, self.rng.randint(2027, 2034)) for _ in range(self.rng.choice([1, 1, 2]))
        ]
        facts = [
            (c, "IN_SECTOR", co.sector, f"{c} is {article(co.sector.lower())} company."),
            (ceo, "IS_CHIEF_EXECUTIVE_OF", c, f"{ceo} is chief executive of {c}."),
            (cfo, "IS_CHIEF_FINANCIAL_OFFICER_OF", c, f"{cfo} is chief financial officer of {c}."),
        ]
        facts += [(a, "RATES", c, f"{a} rates {c} {SCALE[n]}.") for a, n in co.ratings.items()]
        facts += [(b, "ISSUED_BY", c, f"{b} notes were issued by {c}.") for b in co.bonds]
        facts += [
            (c, "BORROWS_UNDER", co.loan, f"{c} borrows under the {co.loan}."),
            (co.lender, "ARRANGED", co.loan, f"{co.lender} arranged the {co.loan}."),
        ]
        holds = [
            (f, b) for b in co.bonds for f in self.rng.sample(self.funds, self.rng.randint(1, 3))
        ]
        facts += [(f, "HOLDS", b, f"{f} holds the {b} notes.") for f, b in holds]
        others = [x for x in self.cos if x != c]
        customers = self.rng.sample(others, self.rng.choice([0, 1, 1, 2]))
        facts += [
            (
                k,
                "IS_MAJOR_CUSTOMER_OF",
                c,
                f"{k} is a major customer of {c}, at {self.rng.randint(12, 35)}% of its sales.",
            )
            for k in customers
        ]
        if self.rng.random() < 0.18:
            owner = self.rng.choice(self.funds)
            facts.append((owner, "OWNS", c, f"{owner} owns {c}."))
        out = self.text(f"Profile of {c}", t, facts)
        co.ceo, co.cfo, co.ceo_name = out[1], out[2], ceo
        i = 3
        for a in co.ratings:
            co.rated[a] = out[i]
            i += 1
        held = [e for e in out if e.name == "HOLDS"]
        co.holders = {(f, b): e for (f, b), e in zip(holds, held, strict=True)}
        co.customers = {
            k: e
            for k, e in zip(
                customers, [e for e in out if e.name == "IS_MAJOR_CUSTOMER_OF"], strict=True
            )
        }

    def event(self, t: datetime) -> None:
        kinds = [
            "downgrade",
            "upgrade",
            "outlook",
            "issue",
            "trade",
            "ceo",
            "acquire",
            "lose_customer",
            "win_customer",
            "covenant",
            "distress",
        ]
        weights = [10, 8, 6, 11, 14, 6, 5, 6, 5, 5, 3]
        kind = self.rng.choices(kinds, weights)[0]
        c = self.pick(kind)
        if c:
            getattr(self, kind)(t, c)

    def pick(self, kind: str) -> str | None:
        live = [c for c in self.cos.values() if c.notch() < SCALE.index("D")]
        if kind in ("covenant",):
            live = [c for c in live if c.notch() >= SCALE.index("B+")]
        if kind == "distress":
            live = [c for c in live if c.notch() >= SCALE.index("B-") and not c.distressed]
        if not live:
            return None
        if kind in ("downgrade", "outlook", "lose_customer"):  # weaker issuers draw bad news
            w = [1 + max(0, c.notch() - 8) ** 1.5 for c in live]
        elif kind in ("upgrade", "acquire"):
            w = [1 + max(0, 12 - c.notch()) for c in live]
        else:
            w = [1.0] * len(live)
        return self.rng.choices(live, w)[0].name

    # Events -------------------------------------------------------------------------------
    def rerate(self, t: datetime, c: str, agency: str, notch: int, why: str, title: str) -> None:
        co = self.cos[c]
        old = co.ratings[agency]
        notch = min(len(SCALE) - 1, max(0, notch))
        if notch == old:
            return
        verb, rel = ("downgraded", "DOWNGRADED") if notch > old else ("upgraded", "UPGRADED")
        out = self.text(
            title,
            t,
            [
                (
                    agency,
                    rel,
                    c,
                    f"{agency} {verb} {c} to {SCALE[notch]} from {SCALE[old]}, citing {why}.",
                ),
                (agency, "RATES", c, f"{agency} rates {c} {SCALE[notch]}."),
            ],
        )
        self.end(co.rated.get(agency), t)
        co.rated[agency], co.ratings[agency] = out[1], notch
        if notch > old:  # suppliers of a weaker customer can feel it
            for s, sup in self.cos.items():
                if (
                    c in sup.customers
                    and sup.customers[c].invalid_at is None
                    and self.rng.random() < 0.35
                ):
                    self.later(t, (5, 30), "contagion", s, c)

    def downgrade(self, t, c, why=None):
        a = self.rng.choice(list(self.cos[c].ratings))
        step = self.rng.choice([1, 1, 1, 2])
        # Ordinary news stops at CCC-; CC and D come only from an exchange offer or a missed coupon.
        to = min(self.cos[c].ratings[a] + step, SCALE.index("CCC-"))
        if to <= self.cos[c].ratings[a]:
            return
        self.rerate(
            t,
            c,
            a,
            to,
            why or self.rng.choice(REASONS),
            f"{a} downgrades {c}",
        )

    def upgrade(self, t, c):
        a = self.rng.choice(list(self.cos[c].ratings))
        self.rerate(
            t,
            c,
            a,
            self.cos[c].ratings[a] - 1,
            self.rng.choice(["lower leverage", "stronger cash flow", "debt repayment"]),
            f"{a} upgrades {c}",
        )

    def outlook(self, t, c, why=None):
        a = self.rng.choice(list(self.cos[c].ratings))
        why = why or self.rng.choice(REASONS)
        self.text(
            f"{a} revises {c} outlook",
            t,
            [
                (
                    a,
                    "REVISED_OUTLOOK_TO_NEGATIVE_ON",
                    c,
                    f"{a} revised its outlook on {c} to negative, citing {why}.",
                ),
            ],
        )
        if self.rng.random() < 0.3:
            self.later(t, (20, 90), "downgrade", c, why)

    def contagion(self, t, supplier, customer):
        if self.cos[supplier].notch() < SCALE.index("D"):
            self.outlook(t, supplier, f"its exposure to its major customer {customer}")

    def issue(self, t, c):
        co = self.cos[c]
        b = self.bond(c, t.year + self.rng.randint(4, 9))
        if b in co.bonds:
            return
        co.bonds.append(b)
        bank = self.rng.choice(self.banks)
        buyers = self.rng.sample(self.funds, self.rng.randint(1, 3))
        size = self.rng.choice([300, 400, 500, 750, 1000])
        out = self.text(
            f"{c} sells new notes",
            t,
            [
                (b, "ISSUED_BY", c, f"{c} sold ${size:,} million of {b} notes."),
                (bank, "UNDERWROTE", b, f"{bank} underwrote the {b} notes."),
            ]
            + [(f, "BOUGHT", b, f"{f} bought the {b} notes in the new issue.") for f in buyers],
        )
        for f, e in zip(buyers, out[2:], strict=True):
            co.holders[(f, b)] = e

    def trade(self, t, c):
        co = self.cos[c]
        held = [(k, e) for k, e in co.holders.items() if e.invalid_at is None]
        if held and (self.rng.random() < 0.5 or co.notch() >= SCALE.index("B")):
            (f, b), e = self.rng.choice(held)
            self.text(
                f"{f} sells {b}", t, [(f, "SOLD", b, f"{f} sold its holding of the {b} notes.")]
            )
            self.end(e, t)
        elif co.bonds:
            b = self.rng.choice(co.bonds)
            f = self.rng.choice(self.funds)
            if (f, b) in co.holders and co.holders[(f, b)].invalid_at is None:
                return
            co.holders[(f, b)] = self.text(
                f"{f} buys {b}",
                t,
                [
                    (f, "BOUGHT", b, f"{f} bought the {b} notes in the market."),
                ],
            )[0]

    def ceo(self, t, c):
        co = self.cos[c]
        old = co.ceo_name
        new = self.person("chief executive", c)
        facts = [(new, "IS_CHIEF_EXECUTIVE_OF", c, f"{new} was named chief executive of {c}.")]
        if old:
            facts.append(
                (
                    old,
                    "STEPPED_DOWN_AS_CHIEF_EXECUTIVE_OF",
                    c,
                    f"{old} stepped down as chief executive of {c}.",
                )
            )
        out = self.text(f"{c} names a new chief executive", t, facts)
        self.end(co.ceo, t)
        co.ceo, co.ceo_name = out[0], new

    def acquire(self, t, c):
        target = self.rng.choice([x for x in self.cos if x != c])
        if self.rng.random() < 0.4:  # a buyout by a fund
            fund, bank = self.rng.choice(self.funds), self.rng.choice(self.banks)
            self.text(
                f"{fund} agrees to buy {target}",
                t,
                [
                    (fund, "AGREED_TO_ACQUIRE", target, f"{fund} agreed to acquire {target}."),
                    (
                        bank,
                        "ARRANGED_BUYOUT_FINANCING_FOR",
                        target,
                        f"{bank} arranged the buyout financing for {target}.",
                    ),
                ],
            )
            self.later(
                t, (14, 45), "downgrade", target, f"the debt taken on in its buyout by {fund}"
            )
            return
        bank = self.rng.choice(self.banks)
        self.text(
            f"{c} agrees to buy {target}",
            t,
            [
                (c, "AGREED_TO_ACQUIRE", target, f"{c} agreed to acquire {target}."),
                (
                    bank,
                    "ARRANGED_BRIDGE_LOAN_FOR",
                    c,
                    f"{bank} arranged a bridge loan for {c} to fund the deal.",
                ),
            ],
        )
        if self.rng.random() < 0.6:
            self.later(t, (3, 20), "outlook", c, f"the debt-funded acquisition of {target}")

    def lose_customer(self, t, c):
        co = self.cos[c]
        live = [k for k, e in co.customers.items() if e.invalid_at is None]
        if not live:
            return
        k = self.rng.choice(live)
        rival = self.rng.choice(
            [x for x in self.cos if x not in (c, k) and self.cos[x].sector == co.sector]
            or [x for x in self.cos if x not in (c, k)]
        )
        out = self.text(
            f"{k} drops {c} as supplier",
            t,
            [
                (
                    k,
                    "ENDED_SUPPLY_CONTRACT_WITH",
                    c,
                    f"{k} will not renew its supply contract with {c}.",
                ),
                (
                    k,
                    "IS_MAJOR_CUSTOMER_OF",
                    rival,
                    f"{k} moved the business to {rival}, now a major supplier.",
                ),
            ],
        )
        self.end(co.customers[k], t)
        self.cos[rival].customers[k] = out[1]
        self.later(t, (2, 15), "outlook", c, f"the loss of its contract with {k}")

    def win_customer(self, t, c):
        k = self.rng.choice([x for x in self.cos if x != c and x not in self.cos[c].customers])
        self.cos[c].customers[k] = self.text(
            f"{c} wins a contract from {k}",
            t,
            [
                (k, "IS_MAJOR_CUSTOMER_OF", c, f"{k} signed a five-year supply contract with {c}."),
            ],
        )[0]

    def covenant(self, t, c):
        co = self.cos[c]
        self.text(
            f"{c} seeks covenant relief",
            t,
            [
                (
                    c,
                    "REQUESTED_COVENANT_RELIEF_ON",
                    co.loan,
                    f"{c} asked lenders to loosen the leverage covenant on its {co.loan}.",
                ),
                (
                    c,
                    "REQUESTED_COVENANT_RELIEF_FROM",
                    co.lender,
                    f"{c} asked {co.lender}, which arranged the loan, for covenant relief.",
                ),
            ],
        )

    def distress(self, t, c):
        co = self.cos[c]
        co.distressed = True
        adviser = self.rng.choice(self.advisers)
        b = co.bonds[0]
        self.text(
            f"{c} hires a restructuring adviser and offers an exchange",
            t,
            [
                (
                    adviser,
                    "HIRED_AS_RESTRUCTURING_ADVISER_TO",
                    c,
                    f"{c} hired {adviser} as restructuring adviser.",
                ),
                (
                    c,
                    "OFFERED_DISTRESSED_EXCHANGE_FOR",
                    b,
                    f"{c} offered holders of its {b} notes new secured notes at "
                    f"{self.rng.randint(55, 80)} cents on the dollar.",
                ),
            ],
        )
        for a in co.ratings:
            self.later(
                t, (1, 7), "rerate_to", c, a, SCALE.index("CC"), "the distressed exchange offer"
            )
        if self.rng.random() < 0.4:
            self.later(t, (30, 90), "default", c, b)

    def rerate_to(self, t, c, agency, notch, why):
        self.rerate(t, c, agency, notch, why, f"{agency} downgrades {c}")

    def default(self, t, c, b):
        self.text(
            f"{c} misses a coupon",
            t,
            [
                (
                    c,
                    "MISSED_COUPON_ON",
                    b,
                    f"{c} missed the interest payment due on its {b} notes.",
                ),
            ],
        )
        for a in self.cos[c].ratings:
            self.rerate(t, c, a, SCALE.index("D"), "the missed payment", f"{a} downgrades {c}")


def build(graph: str, companies: int = 100, seed: int = 7) -> World:
    """The whole simulated year, in memory; same seed and size, same world (ids aside)."""
    return _Sim(check_name(graph), companies, seed).build()


async def load(store: Store, w: World, *, embed: bool = True, replace: bool = False) -> dict:
    """Writes the world into a new graph; returns what was written and how long it took."""
    if w.graph in await store.graphs():
        if not replace:
            raise ValueError(f"graph {w.graph!r} exists; pass replace=True to rebuild it")
        await store.driver.client.select_graph(w.graph).delete()
    await store.create(w.graph)
    nodes = list(w.nodes.values())
    start = time.monotonic()
    if embed:
        embedder = store.graphiti.embedder
        texts = [n.name for n in nodes] + [e.fact for e in w.facts]
        vectors: list[list[float]] = []
        for i in range(0, len(texts), 500):
            vectors += await embedder.create_batch(texts[i : i + 500])
        for n, v in zip(nodes, vectors[: len(nodes)], strict=True):
            n.name_embedding = v
        for e, v in zip(w.facts, vectors[len(nodes) :], strict=True):
            e.fact_embedding = v
    else:
        flat = [1 / math.sqrt(EMBED_DIM)] * EMBED_DIM
        for n in nodes:
            n.name_embedding = flat
        for e in w.facts:
            e.fact_embedding = flat
    embedded = time.monotonic() - start
    d = store.driver.clone(w.graph)
    kinds = {
        "episodic_nodes": w.episodes,
        "entity_nodes": nodes,
        "episodic_edges": w.mentions,
        "entity_edges": w.facts,
    }
    for kind, rows in kinds.items():  # in this order: edges join on the nodes written before them
        for i in range(0, len(rows), WRITE_ROWS):
            part = {k: [] for k in kinds} | {kind: rows[i : i + WRITE_ROWS]}
            await add_nodes_and_edges_bulk(d, **part, embedder=None)  # type: ignore[arg-type]
    return {
        "graph": w.graph,
        "entities": len(nodes),
        "facts": len(w.facts),
        "ended": sum(e.invalid_at is not None for e in w.facts),
        "texts": len(w.episodes),
        "embed_seconds": round(embedded, 1),
        "write_seconds": round(time.monotonic() - start - embedded, 1),
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--graph", default="bond-market")
    ap.add_argument("--companies", type=int, default=100)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--replace", action="store_true", help="rebuild the graph if it exists")
    ap.add_argument("--no-embed", action="store_true", help="no embedding calls")
    a = ap.parse_args(argv)
    store = Store(config.load())
    out = asyncio.run(
        load(store, build(a.graph, a.companies, a.seed), embed=not a.no_embed, replace=a.replace)
    )
    print(out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
