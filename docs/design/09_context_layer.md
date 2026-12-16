# 09 — Context Engine prototype

Status: **accepted; v0.3.0 built; deployed at creditorque.com/context.**    Date: 20261207T2057,
updated 20261207T2115 ([ADR-0045](../decisions/0045-context-layer-prototype.md)) and 20261207T2345
(v0.2.0; [ADR-0046](../decisions/0046-context-layer-on-the-crediverse-site.md): the page on the
Crediverse site, open to read) 20261208T0130 ([ADR-0048](../decisions/0048-context-layer-3d-view.md): a 3D view) and 20261208T0151
(v0.3.0; [ADR-0050](../decisions/0050-context-layer-entity-shapes.md): shapes by type, a richer
legend, a back trail, the 3D view redrawn)

The Context Engine is a temporal knowledge graph that a person fills by pasting text (news,
events, issuer and bond facts) and reads on one page: facts in, entities and relations out, each
with the moment it became known. This package is its first working piece and its live page.

**Names (20261208).** One name for one concept: *Context Engine* is capability 1 of the loop and
this live graph, which earlier text called the Context Layer, the knowledge layer and the
Knowledge Engine. Inside it, the store of issuers, themes and events is the *fact graph*, and the
store of decision traces is *decision memory*. Code names stay as they were: the `context_layer`
package, the `/context/` path and the `knowledge` capability id. See [ADR-0052](../decisions/0052-one-name-context-engine.md).

It is a separate package. It imports nothing from `common`, `p1`-`p5` or `flywheel`, and
nothing imports it. The flywheel is not touched.

## 1. Scope

| In (v0.1.0) | Added in v0.2.0 | Out (decided later, one at a time) |
|---|---|---|
| Paste text, ingest at once into a named graph | Five entity types the extraction sorts into (`kinds.py`), coloured on the page | PDF and other files (Docling), see section 7 |
| Several graphs: list, create, switch | A timeline: what became known each day, played week by week on the page | An answer written by a model from the retrieved facts |
| A graph view: nodes and edges with their text, large graphs drawn in parts | Which text ended a fact, and when that became known | Users and roles; one shared passcode only |
| Search: the facts that match a question, highlighted on the graph | Search near an entity: its facts first, then its neighbours' | Links to the flywheel's world or any other module |
| "Known as of" a date: only facts published by then | One text: its words, the entities it names, the facts it states | Communities, sagas, typed facts (Graphiti has them; not used yet) |
| A passcode and a daily write limit | Reads open, the passcode only to write (ADR-0046) | |
| | A simulated bond market with no model calls (`simulate.py`) and a sample loader (`seed.py`) | |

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
  PAGE["Context Engine page on the Crediverse site (web/)<br/>open to read, passcode to add, Sigma.js view"]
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

Reads and searches are open. Creating a graph, adding a text and `unlock` carry the passcode in
a header (`X-Passcode`), compared in constant time with `CONTEXT_PASSCODE` (ADR-0046; in v0.1.0
every route but health needed it). Cross-origin requests are allowed only from the origins listed
in `CONTEXT_ALLOWED_ORIGIN` (comma-separated).

| Method and path | Does |
|---|---|
| `GET /api/unlock` | Checks the passcode; writes nothing (needs the passcode) |
| `GET /api/graphs` | Lists the graphs |
| `POST /api/graphs` `{name}` | Creates a graph (its indices); needs the passcode |
| `DELETE /api/graphs/{g}` | Deletes a graph and everything in it; needs the passcode. No page offers it and CORS allows browsers GET and POST only, so it is run by hand (added 20261213, when two test graphs had to be removed and the store password was no longer at hand: the deployed service holds it) |
| `POST /api/graphs/{g}/episodes` `{text, title, available_at}` | Ingests one text as one Graphiti episode; returns the episode id and the entities and facts it added; needs the passcode |
| `GET /api/graphs/{g}/view?limit=&as_of=` | The `limit` best-connected entities and the facts among them |
| `GET /api/graphs/{g}/nodes/{id}/neighbors?as_of=` | One entity's neighbours, to grow the view by a click |
| `POST /api/graphs/{g}/search` `{query, as_of, center}` | Graphiti hybrid search; returns facts and the ids to highlight; with `center`, facts on that entity first, then on its neighbours (section 4) |
| `GET /api/graphs/{g}/timeline` | Per day (UTC): texts published, entities first named, facts first stated, facts ended |
| `GET /api/graphs/{g}/episodes/{id}?as_of=` | One text: its words, the entities it names, the facts it states; 404 if published after `as_of` |

Every fact carries its sources (oldest first), `known_at` (when the first was published) and,
once a later text contradicted it, `ended_by` (that text) and `ended_known_at` (when it was
published).

Limits: at most 8,000 characters per text; at most `CONTEXT_DAILY_WRITES` ingests a day
(default 200) and `CONTEXT_DAILY_SEARCHES` searches a day (default 1,000; each spends an
embedding), counted in a small metadata graph in the same store, so that every serverless
instance sees the same count. A request for a graph that does not exist is refused before it
is counted.

Errors: 401 wrong passcode (writes only), 404 no such graph, 422 a bad value (with the reason), 429 a daily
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

**Which text ended a fact.** Graphiti stamps a fact's `expired_at` (system time) while it ingests
the text that contradicts it, and sets `invalid_at` (event time) from that text. Graphiti does not
record which text it was, so the store infers it: the ender is the last episode whose
`created_at` is at or before the fact's `expired_at`. As of a date, a fact shows as ended only if
its ender was published by then; otherwise its end is withheld, as before. The simulator sets both
stamps to the ending text's publication time, so the rule holds there too.

**The timeline** counts, per day of publication, the texts, the entities first named (first
mention), the facts first stated (earliest published source) and the facts ended (the day the
ender was published). The page sums these up to any date for its totals, so moving the date
asks the backend nothing.

**Search near an entity and time.** A search centred on an entity ranks the matches known by
the date, in three groups (on the entity, on a neighbour, the rest), each in fused rank. The
neighbours are taken through facts known by the date as well: a link first stated later must not
move an earlier fact up (found in review, v0.2.0).

## 5. The page

`/context/` on the Crediverse site (`web/app/context/`, components in `web/components/context/`),
in its menu (ADR-0046; in v0.1.0 it was a hidden path on another site). Anyone can read and
search; "New graph" and "Add a text" ask for the passcode first, check it with `unlock`, and keep
it in the tab until "Lock".

- Top: graph picker, "New graph", "Add a text" (each opens a side drawer); totals (texts,
  entities, facts, ended facts) as of the date shown.
- Below: search (with "near" an entity when one is selected), find an entity by name, how many
  entities to draw; a legend of entity types and fact groups, each a filter.
- Legend (v0.3.0): entity types by shape and colour (company circle, debt square, rating agency
  diamond, bank or investor triangle, person hexagon, other pentagon; `shapes.ts`), fact groups by
  line colour, each with its count and a one-line description on hover. A click hides or shows a
  kind, "only" shows one kind alone in its group, "show all" undoes every filter; a last line keys
  the marks that are not kinds (ended, new while playing, selected) and how to move the drawing.
- Centre: the graph. Sigma.js (WebGL) with graphology and a ForceAtlas2 layout; each entity drawn
  as its type's shape (`@sigma/node-image`, an SVG mask tinted with the type's colour); parallel
  facts are curved; zoom, fit and full-screen controls. An ended fact is drawn faint. A `3D` button
  swaps in a three-dimensional drawing (ADR-0048): 3d-force-graph on three.js, loaded only when
  pressed, with its own force layout. It reads the same state (date, legend, search, selection),
  so switching keeps them. Entities are lit solids of the same shapes; the ten best-connected are
  named at rest, and around a selection its neighbours are (names keep one size at any zoom and
  are drawn on top); fog fades the far side so depth reads at a glance; the graph turns slowly
  until the reader takes the controls; a selection is outlined in the accent colour and the camera
  flies to it; off the selection, marks dim and turn see-through. While the timeline plays, each
  new fact sends a dot along its line. Without WebGL it says so.
- Right: the inspector. An entity's profile (overview, its facts in time order with what ended
  and replaced them, its source texts); a fact with its sources, dates and replacement; a text
  with the entity names marked and its facts lit; search results; or an overview of the latest
  texts and the most connected entities.
- Inspector trail (v0.3.0): opening an entity, a fact or a text from the
  drawing or the inspector keeps what was open, and "← Back to …" steps back through the last 50.
- Bottom: the timeline, a bar per week of texts published; drag it or press play. The date is a
  filter on what is already loaded, so nothing moves while it plays; facts first known in the
  last ten days are lit.

After a text is added the page redraws in place: the view and timeline are reloaded, the new
text's own entities and facts are merged even if too thinly linked to rank among the drawn
entities, the times of facts already drawn are refreshed (a new text can end one), and the text
opens in the inspector.

Large graphs: the browser never asks for the whole graph. It loads the best-connected
`limit` entities (default 300) and grows by clicks. Sigma.js draws tens of thousands of
elements; the limit is set by what a person can read, not by the renderer.

## 6. Configuration

| Variable | Where | Meaning |
|---|---|---|
| `ANTHROPIC_API_KEY` | backend | Claude for extraction |
| `OPENROUTER_API_KEY` | backend | Embeddings |
| `CONTEXT_STORE` | backend | `lite` (with `FALKORDB_LITE_PATH`) or `cloud` (with `FALKORDB_HOST`, `FALKORDB_PORT`, `FALKORDB_USERNAME`, `FALKORDB_PASSWORD`) |
| `CONTEXT_PASSCODE` | backend | The passcode for creating graphs and adding texts |
| `CONTEXT_ALLOWED_ORIGIN` | backend | The Crediverse site's origins, comma-separated |
| `CONTEXT_DAILY_WRITES` | backend | Ingest limit a day |
| `CONTEXT_DAILY_SEARCHES` | backend | Search limit a day (each spends an embedding) |
| `NEXT_PUBLIC_CONTEXT_API` | page, at build time | The backend's URL |

Keys live only in `.env` (or a file named by `ANTHROPIC_API_KEY_FILE`, `OPENROUTER_API_KEY_FILE`)
locally and in the Vercel project's settings. None is committed.

## 7. Why these choices

| Choice | Why (first principles) | Revisit if |
|---|---|---|
| Graphiti | A context engine needs three things together: entities and relations extracted from text, the time each became known, and retrieval over both meaning and structure. Graphiti does all three in one library (episodes, bi-temporal facts, hybrid search) | It cannot extract credit facts well enough, measured on pasted samples |
| FalkorDB Lite locally, FalkorDB Cloud deployed | Vercel functions keep nothing between requests, so the deployed graph must live outside them. The same database in both places means one code path and one query language; Lite is a pip install with no server or container | The free cloud tier (100 MB) fills, or TLS is needed: upgrade the tier |
| A keep-alive from two schedulers: GitHub Actions hourly (`.github/workflows/context-keepalive.yml`) and a daily Vercel cron at 14:00 UTC (`context_layer/vercel.json`) | The free tier stops an instance after one day without use and deletes it, with no backup, after seven; on 20261213 the store was found stopped and every route failed at start-up. A scheduled read of the graph list keeps it in use at no cost, and a failed run shows the outage before a reader does. GitHub runs schedules best effort: asked every six hours it ran once a day, and a 24.6 h gap let the store stop again on 20261216. Two independent schedulers, half a day apart, keep the gap near twelve hours when either one skips | The instance stops despite the reads, or the store holds data that cannot be rebuilt: upgrade the tier |
| Delete by hand with the passcode, not from the page | Deleting loses data the store keeps no copy of, so it should take a deliberate act by the operator; the passcode already guards writes, and the deployed service holds the store password, so no one needs it at hand | Readers need to remove their own graphs |
| Claude for extraction | The owner's choice. Graphiti ships an Anthropic client | Extraction quality or cost per episode is poor |
| Embeddings through OpenRouter | Anthropic has no embedding model. OpenRouter serves `openai/text-embedding-3-small` on an OpenAI-shaped endpoint, which Graphiti's OpenAI embedder accepts with a different base URL | OpenRouter's embedding endpoint changes shape |
| 1,024 dimensions | Graphiti's default; text-embedding-3 vectors keep most of their quality when cut. A convention, not measured here | Search misses facts that a full vector finds |
| Search by reciprocal rank fusion, no cross-encoder | Graphiti's default edge search fuses keyword and vector ranks without another model call. Its default reranker needs an OpenAI key, so a stub that refuses to run is passed in its place | Results are poorly ordered |
| No Docling | Pasted text needs no parsing. Docling brings PyTorch and layout models (GB), which do not fit a Vercel Python function (250 MB) | PDFs are wanted: parse them outside the function and send the text |
| One text, one episode, 8,000 characters at most | Graphiti extracts per episode; one model pass per text keeps the time inside a function's limit and the facts traceable to one source | Long articles are common: split by paragraph |
| Separate Vercel project, FastAPI | Graphiti is Python and the site is Next.js. A plain HTTP API keeps the two independent | Latency between the two matters |
| Page on the Crediverse site, open to read (ADR-0046) | The platform's pages belong on one site. What costs money is extraction (several model calls a text); reading costs nothing and a search one embedding, capped a day | The graphs must hold text that is not public |
| Five entity types | What a credit reader tells apart in a news item: who borrows, what is borrowed, who rates it, who lends, invests or advises, and who runs it. More types make the model's choice harder; fewer merge things a reader separates | Many entities fall into none of them |
| The ender inferred from system times | Graphiti does not record which text ended a fact; the text ingested last before the fact's `expired_at` is the one whose ingest stamped it | Texts are ingested in parallel into one graph |
| Search near an entity by closeness groups, not Graphiti's node-distance reranker or breadth-first search | The node-distance reranker scores a fact by its source end only, and many credit facts point at the issuer ('R1 rates C1'), so they rank as far. A breadth-first walk brings in facts that are near but do not answer the question. Ordering the matches keeps relevance and adds nearness | Neighbours two steps away matter |
| A date is a filter on the page | Playing a year week by week must not move anything or ask the backend 52 times; the full graph carries every fact's known and ended times | The drawn graph grows past what the browser holds |
| A simulated bond market | A graph of 600 entities that grows over a year shows what the page does at scale with no model calls, and its planted cascades (a downgrade spreading to suppliers) give the timeline something to show | Real texts are loaded at that scale |
| Shapes as well as colours for entity types | Six hues are hard to tell apart for a colour-blind reader, in grey print, or when two hues are close (company blue, customer-fact blue); a shape is read without colour. Area is kept similar across shapes so size still means connectedness | Readers confuse two shapes at small sizes |
| A back trail in the inspector | Following facts from entity to entity is the main way to read the graph; without a way back, a reader loses the entity they started from | Readers ask for forward too, or for a breadcrumb |
| Sigma.js | WebGL draws large graphs; canvas libraries slow down in the low thousands | Never, for size; maybe for styling |
| 3D as a second view, not the default | Depth shows how clusters sit apart and how the graph grows as the timeline plays; it also hides marks behind marks and leaves no room for fact labels, so reading a fact stays a 2D task. Loading three.js (about 416 KB compressed) only on request keeps the page as fast as before for everyone else | Readers use 3D more than 2D, or ask for labels in 3D |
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
- **Parallel facts overlap** (v0.1.0): fixed in v0.2.0 with curved parallel edges
  (`@sigma/edge-curve`).
- **Open reads.** Anyone with the link reads every graph in the store and can spend searches up
  to the daily cap (ADR-0046).
- **An event can end itself.** Graphiti may give a fact that is itself an ending ('P99 resigned
  from Q7 Holdings') an `invalid_at` equal to its `valid_at`, so the page shows it as ended by its
  own text (seen in a live ingest, v0.2.0). Not handled.
- **Texts added out of publication order.** The ender rule uses ingest (system) time; if an
  older text is added after a newer one, Graphiti can give an earlier fact an end taken from a
  later one. The page adds texts one at a time; loading history should go oldest first.
- **The 3D view** labels facts only on hover, places entities by its own layout (an entity is
  not where it was in 2D), and needs WebGL; on a phone, rotating and picking a mark is harder.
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

- (v0.2.0) The node-distance reranker in Graphiti scores only a fact's source node, and the
  breadth-first search returns facts that are near without matching; neither suited a search
  near an issuer.
- (v0.2.0) The curved-edge program of Sigma draws a translucent colour as white; an ended fact
  is drawn in a solid colour mixed toward the background instead.
- (v0.2.0) The page drew only the 300 best-connected entities, so a new entity from an added
  text, with one or two facts, was not drawn; the text's own entities and facts are now merged
  after an add. A redraw also has to refresh facts already drawn, or one a new text ended stays
  drawn as live (found in review).
- (v0.2.0) A search near an entity first took the entity's neighbours from all time, so a link
  stated after the date reordered a dated search (found in review).

## 10. Build plan

1. Backend locally on FalkorDB Lite, tests with no network and no model calls (fake LLM and
   embedder; real FalkorDB Lite file).
2. One live ingest of a short public news text, to measure calls, time and tokens.
3. The page, run locally against the local backend (v0.1.0 on another site; v0.2.0 on the
   Crediverse site, ADR-0046).
4. Deploy: the owner creates the FalkorDB Cloud instance and the backend's Vercel project
   and sets the variables; the backend is deployed, then the page.
5. Version reports: v0.2.0 in [context_layer/v0.2.0.md](context_layer/v0.2.0.md).

## Glossary

| Term | Definition | Plain language |
|---|---|---|
| Context Engine | A store of entities, relations and the text they came from, with times, that later stages read | What the system knows, and since when |
| Fact graph | The Context Engine's store of issuers, macro themes and market events and the typed links between them, each with its source and `available_at` | The map of who is linked to what |
| Decision memory | The Context Engine's store of decision traces: each decision linked to its facts, thesis, people, rule and later outcome | Why things were decided, and how that turned out |
| Known since / true from | The day the first text stating a fact was published, and the day the text says the fact became true; the two can differ | When we learned it, and when it happened |
| Episode | One piece of input text with its reference time, from which Graphiti extracts entities and facts | One pasted note |
| Entity (node) | A thing the text names: an issuer, a bond, a person, an event | A dot on the graph |
| Fact (edge) | A relation between two entities, with a name, a sentence and validity dates | A line between dots, with its sentence |
| Reference time | The moment an episode became known; set to `available_at` | When the news came out |
| `valid_at` / `invalid_at` | When the fact itself began and stopped being true, as the text states | When it was true, not when it was told |
| Group id | Graphiti's partition key; here each graph is one group and one FalkorDB graph | Which notebook the note goes in |
| Hybrid search | Retrieval that combines keyword match, vector similarity and graph structure | Finding facts by words, by meaning and by neighbours |
| Reciprocal rank fusion | Combining ranked lists by summing 1 / (k + rank) for each item | Agreement between several rankings |
| Ender | The text that ended a fact: the last one ingested before Graphiti stamped the fact expired | The news that made it untrue |
| `expired_at` | Graphiti's system time at which a fact was marked contradicted, as opposed to `invalid_at`, the event time it stopped being true | When the system learned it ended |
| Timeline | What became known each day: texts, first-named entities, first-stated facts, ended facts | A diary of the graph |
| Closeness group | A search result's distance from the chosen entity: on it, on a neighbour, or further | How close a fact is to the company you picked |
| Embedding | A vector that places text so that similar meanings are close | Coordinates for meaning |
| Force layout | Placing entities by simulated forces: linked ones pull together, all push apart (ForceAtlas2 in 2D, d3-force in 3D) | Dots arranged so friends sit close |
| GraphRAG | Retrieval over a knowledge graph to give a model or a reader the relevant facts | Looking things up in the graph before answering |
