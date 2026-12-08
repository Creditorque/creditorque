# 09 — Context Layer prototype

Status: **accepted; v0.1.0 built and run locally, not yet deployed.**    Date: 20261207T2057,
updated 20261207T2115 ([ADR-0045](../decisions/0045-context-layer-prototype.md))

The Context Layer is a temporal knowledge graph that a person fills by pasting text (news,
events, issuer and bond facts) and reads on one page. It is the first working piece of the
Knowledge Engine: facts in, entities and relations out, each with the moment it became known.

It is a separate package. It imports nothing from `common`, `p1`-`p5` or `flywheel`, and
nothing imports it. The flywheel is not touched.

## 1. Scope of v0.1.0

| In | Out (decided later, one at a time) |
|---|---|
| Paste text, ingest at once into a named graph | PDF and other files (Docling), see section 7 |
| Several graphs: list, create, switch | Custom entity types (issuer, bond, rating) |
| A graph view: nodes and edges with their text, large graphs drawn in parts | An answer written by a model from the retrieved facts |
| Search: the facts that match a question, highlighted on the graph | Users and roles; one shared passcode only |
| "Known as of" a date: only facts published by then | Links to the flywheel's world or any other module |
| A passcode and a daily write limit | |

## 2. Architecture

```mermaid
graph BT
  subgraph Store["Graph store"]
    LITE["FalkorDB Lite<br/>(local: a file on disk)"]
    CLOUD["FalkorDB Cloud<br/>(deployed)"]
  end
  subgraph Models["Model services"]
    CLAUDE["Claude via Anthropic API<br/>extracts entities and relations"]
    EMB["Embeddings via OpenRouter<br/>openai/text-embedding-3-small"]
  end
  G["Graphiti<br/>episodes, entities, facts, hybrid search"]
  API["context_layer API (FastAPI)<br/>separate Vercel project"]
  PAGE["Page on the institute site<br/>hidden path, passcode, Sigma.js view"]
  LITE --> G
  CLOUD --> G
  CLAUDE --> G
  EMB --> G
  G --> API
  API -->|HTTPS, JSON| PAGE
```

One code path serves both stores: the Graphiti FalkorDB driver takes either an embedded
client (`AsyncFalkorDB(dbfilename=...)` from `falkordblite`) or a host and password. An
environment variable picks which.

## 3. The API

Every request carries the passcode in a header (`X-Passcode`), compared in constant time
with `CONTEXT_PASSCODE`. Cross-origin requests are allowed only from `CONTEXT_ALLOWED_ORIGIN`.

| Method and path | Does |
|---|---|
| `GET /api/graphs` | Lists the graphs |
| `POST /api/graphs` `{name}` | Creates a graph (its indices) |
| `POST /api/graphs/{g}/episodes` `{text, title, available_at}` | Ingests one text as one Graphiti episode; returns the entities and facts it added |
| `GET /api/graphs/{g}/view?limit=&as_of=` | The `limit` best-connected entities and the facts among them |
| `GET /api/graphs/{g}/nodes/{id}/neighbors?as_of=` | One entity's neighbours, to grow the view by a click |
| `POST /api/graphs/{g}/search` `{query, as_of}` | Graphiti hybrid search; returns facts and the ids to highlight |

Limits: at most 8,000 characters per text; at most `CONTEXT_DAILY_WRITES` ingests a day
(default 200) and `CONTEXT_DAILY_SEARCHES` searches a day (default 1,000; each spends an
embedding), counted in a small metadata graph in the same store, so that every serverless
instance sees the same count. A request for a graph that does not exist is refused before it
is counted.

Errors: 401 wrong passcode, 404 no such graph, 422 a bad value (with the reason), 429 a daily
limit reached, 503 the model keys are not set (reads still work).

## 4. Time

Each pasted text is an episode whose reference time is its `available_at`: the first moment
it could have been known (the publication time of the news), entered on the page and
defaulting to now. Graphiti stores it on the episode and gives each fact its own `valid_at`
and `invalid_at` (when the fact was true, read from the text).

"Known as of t" keeps a fact only if one of the episodes that state it has a reference time
at or before t. The totals shown with the view follow the same date (texts published by t,
the entities they mention, their facts), so they say nothing about later texts either. A date
on the page means the end of that day, UTC.

Nothing written later may show in a dated view. A fact lists only the texts published by then
as its sources. Two fields that later texts rewrite are withheld: a fact's end (`invalid_at`,
which Graphiti sets when a later text contradicts the fact) and an entity's summary (which
Graphiti rewrites with each text that mentions it). A fact's sentence is kept: Graphiti writes
it from the first text and keeps it when the fact is stated again. It does not use `valid_at`: a fact can have been true long before anyone
published it, and the platform's rule is about what could be known (CLAUDE.md, rule 1).

## 5. The page

A path on the institute site that is not in its menu, not in its sitemap, and marked
`noindex`. The hidden path is not protection; the passcode is.

- Left: graph picker and "new graph"; a text box, a title, a date, "Add to graph".
- Centre: the graph. Sigma.js (WebGL) with graphology and a ForceAtlas2 layout. Entity names
  on nodes, relation names on edges; a click on an edge shows its fact sentence, dates and
  source episode; a click on a node shows its summary and loads its neighbours.
- Top: search box and the "known as of" date. Matching facts are highlighted, others dimmed.

Large graphs: the browser never asks for the whole graph. It loads the best-connected
`limit` entities (default 300) and grows by clicks. Sigma.js draws tens of thousands of
elements; the limit is set by what a person can read, not by the renderer.

## 6. Configuration

| Variable | Where | Meaning |
|---|---|---|
| `ANTHROPIC_API_KEY` | backend | Claude for extraction |
| `OPENROUTER_API_KEY` | backend | Embeddings |
| `CONTEXT_STORE` | backend | `lite` (with `FALKORDB_LITE_PATH`) or `cloud` (with `FALKORDB_HOST`, `FALKORDB_PORT`, `FALKORDB_USERNAME`, `FALKORDB_PASSWORD`) |
| `CONTEXT_PASSCODE` | backend | The shared passcode |
| `CONTEXT_ALLOWED_ORIGIN` | backend | The institute site's origin |
| `CONTEXT_DAILY_WRITES` | backend | Ingest limit a day |
| `NEXT_PUBLIC_CONTEXT_API` | page | The backend's URL |

Keys live only in `.env` locally and in the Vercel project's settings. None is committed.

## 7. Why these choices

| Choice | Why (first principles) | Revisit if |
|---|---|---|
| Graphiti | A context layer needs three things together: entities and relations extracted from text, the time each became known, and retrieval over both meaning and structure. Graphiti does all three in one library (episodes, bi-temporal facts, hybrid search) | It cannot extract credit facts well enough, measured on pasted samples |
| FalkorDB Lite locally, FalkorDB Cloud deployed | Vercel functions keep nothing between requests, so the deployed graph must live outside them. The same database in both places means one code path and one query language; Lite is a pip install with no server or container | The free cloud tier (100 MB) fills, or TLS is needed: upgrade the tier |
| Claude for extraction | The owner's choice. Graphiti ships an Anthropic client | Extraction quality or cost per episode is poor |
| Embeddings through OpenRouter | Anthropic has no embedding model. OpenRouter serves `openai/text-embedding-3-small` on an OpenAI-shaped endpoint, which Graphiti's OpenAI embedder accepts with a different base URL | OpenRouter's embedding endpoint changes shape |
| 1,024 dimensions | Graphiti's default; text-embedding-3 vectors keep most of their quality when cut. A convention, not measured here | Search misses facts that a full vector finds |
| Search by reciprocal rank fusion, no cross-encoder | Graphiti's default edge search fuses keyword and vector ranks without another model call. Its default reranker needs an OpenAI key, so a stub that refuses to run is passed in its place | Results are poorly ordered |
| No Docling | Pasted text needs no parsing. Docling brings PyTorch and layout models (GB), which do not fit a Vercel Python function (250 MB) | PDFs are wanted: parse them outside the function and send the text |
| One text, one episode, 8,000 characters at most | Graphiti extracts per episode; one model pass per text keeps the time inside a function's limit and the facts traceable to one source | Long articles are common: split by paragraph |
| Separate Vercel project, FastAPI | Graphiti is Python and the institute site is Next.js. A plain HTTP API keeps the two independent | Latency between the two matters |
| Sigma.js | WebGL draws large graphs; canvas libraries slow down in the low thousands | Never, for size; maybe for styling |
| Passcode and a daily limit | Every ingest spends model calls on the owner's keys. A hidden URL can be shared or guessed | Real users need accounts |

## 8. Known limits

- **Cost and time per ingest.** Graphiti makes several model calls per episode (entities,
  edges, deduplication, summaries); one paste takes seconds to a minute. Measured in the build.
- **Concurrent ingests into one graph** can create duplicate entities: Graphiti expects one
  episode at a time per graph. The page sends one at a time; two people at once can still
  race. Accepted for a prototype.
- **No TLS on the free cloud tier.** The passcode reaches the API over HTTPS, but data and the
  database password cross the network between Vercel and FalkorDB unencrypted. Acceptable
  only for public text; upgrade before anything else.
- **Search with a date.** Graphiti ranks over all facts; the date filter comes after. To keep
  later facts from crowding out earlier ones, a dated search takes the best 100 and keeps the
  best 20 known by the date. If more than 100 later facts outrank an earlier one, it is missed.
- **Parallel facts overlap.** Two facts between the same two entities are drawn on one line,
  and their labels overlap. Curved parallel edges need one more package (`@sigma/edge-curve`).
- **No limit on passcode attempts.** A guessed passcode costs nothing to try; choose a long one.
- **Model text is not checked.** Extracted facts are what the model read; each keeps its
  source episode so it can be checked by hand.

## 9. What building it taught

- FalkorDB's Cypher has no `EXISTS { }` subquery. The date filter first collects the episodes
  published by the date, then keeps the facts that name one of them.
- Graphiti's FalkorDB driver starts building a graph's indices, in the background, every time a
  driver for that graph is made. Reads therefore go straight to the graph, and a new graph builds
  its indices once, awaited (found in review).
- Graphiti stores times as ISO strings in UTC (`+00:00`), so a string comparison is a time
  comparison, including fractions of a second.
- Graphiti's default reranker needs an OpenAI key even when no search uses it; a stand-in that
  refuses to run takes its place.
- Filtering the facts by date is not enough: their sources, their end dates and the entities'
  summaries carry later text too (found in the second review).
- `Graphiti.search` writes its result count into a search recipe shared by the whole process
  before it awaits, so two searches at once can swap counts. Search goes through `search_` with
  a private copy of the recipe (found in the third review).
- A dated request for an entity's neighbours returns the entity only through a fact known by
  the date; otherwise it would name an entity first mentioned later (third review).
- `graphiti-core` needs its `falkordb` extra for the FalkorDB client; locally the `lite` extra
  brought it in and hid its absence from the deployed dependencies (found in the second review).

## 10. Build plan

1. Backend locally on FalkorDB Lite, tests with no network and no model calls (fake LLM and
   embedder; real FalkorDB Lite file).
2. One live ingest of a short public news text, to measure calls, time and tokens.
3. The page on the institute site, run locally against the local backend.
4. Deploy: the owner creates the FalkorDB Cloud instance and the backend's Vercel project
   and sets the variables; the backend is deployed, then the page.
5. Version report v0.1.0.

## Glossary

| Term | Definition | Plain language |
|---|---|---|
| Context Layer | A store of entities, relations and the text they came from, with times, that later stages read | What the system knows, and since when |
| Episode | One piece of input text with its reference time, from which Graphiti extracts entities and facts | One pasted note |
| Entity (node) | A thing the text names: an issuer, a bond, a person, an event | A dot on the graph |
| Fact (edge) | A relation between two entities, with a name, a sentence and validity dates | A line between dots, with its sentence |
| Reference time | The moment an episode became known; set to `available_at` | When the news came out |
| `valid_at` / `invalid_at` | When the fact itself began and stopped being true, as the text states | When it was true, not when it was told |
| Group id | Graphiti's partition key; here each graph is one group and one FalkorDB graph | Which notebook the note goes in |
| Hybrid search | Retrieval that combines keyword match, vector similarity and graph structure | Finding facts by words, by meaning and by neighbours |
| Reciprocal rank fusion | Combining ranked lists by summing 1 / (k + rank) for each item | Agreement between several rankings |
| Embedding | A vector that places text so that similar meanings are close | Coordinates for meaning |
| GraphRAG | Retrieval over a knowledge graph to give a model or a reader the relevant facts | Looking things up in the graph before answering |
