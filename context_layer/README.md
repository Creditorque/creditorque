# context_layer — Context Engine prototype

A temporal knowledge graph filled by pasting text: news, events, notes about issuers and bonds.
Graphiti extracts entities and facts with Claude, embeds them through OpenRouter, and stores them
in FalkorDB, each fact with the time its text was published. The Crediverse site's Context Engine
page (`web/app/context/`) reads it over HTTP: anyone may read and search; creating a graph or
adding a text needs the passcode. Design: [docs/design/09_context_layer.md](../docs/design/09_context_layer.md); decision:
[ADR-0045](../docs/decisions/0045-context-layer-prototype.md).

It stands alone: it imports nothing from `common`, `p1`-`p5` or `flywheel`, has its own
`pyproject.toml` and environment, and deploys as its own Vercel project.

## Run it locally

```sh
cd context_layer
uv sync --extra lite                       # graphiti-core, FastAPI, embedded FalkorDB
uv run pytest -q                           # no network, no model calls
CONTEXT_PASSCODE=<choose one> CONTEXT_ALLOWED_ORIGIN=http://localhost:3100 \
  uv run --extra lite uvicorn api.index:app --port 8787
```

The graph is kept in `.data/context.db` (untracked). Ingest and search need `ANTHROPIC_API_KEY`
and `OPENROUTER_API_KEY` in the environment or in a `.env` found from the working directory up;
without them the graph can be read but not added to or searched (the API says why, with 503).

Reproduce command (makes about a dozen model calls on a throwaway graph and prints their count,
time and tokens):

```sh
CONTEXT_PASSCODE=x uv run --extra lite python -m context_layer.smoke
```

Load a sample into a graph through a running API (one ingest per text; the sample in
`samples/halcyon.json` is six invented news items about one invented issuer):

```sh
CONTEXT_PASSCODE=<passcode> uv run python -m context_layer.seed samples/halcyon.json \
  --api http://localhost:8787
```

Or build a simulated bond market with no model calls (about 600 entities and 1,900 facts from
480 dated texts in about ten seconds, most of it one batch of embeddings; `--no-embed` makes no
call at all). It writes to the store directly, so stop a local server on the same file first:

```sh
CONTEXT_PASSCODE=<passcode> uv run --extra lite python -m context_layer.simulate \
  --graph bond-market --companies 100 --seed 7 [--replace] [--no-embed]
```

Names say only what a thing is: `C12` a company, `P40` a person, `F3` a bank, fund or adviser,
`R1` a rating agency, `C12 6.25% 2031` a bond. A year of profiles and events (rating actions,
new bonds, fund trades, management changes, acquisitions, lost contracts, covenant requests,
distressed exchanges, missed coupons), some causing later ones: a customer's downgrade can put
its suppliers on negative outlook.

Extraction sorts entities into five types (`context_layer/kinds.py`: company, debt instrument,
rating agency, financial firm, person); the type is stored as a label and the page colours by it.

## Configuration

| Variable | Meaning | Default |
|---|---|---|
| `CONTEXT_PASSCODE` | The passcode for creating graphs and adding texts; required | none |
| `CONTEXT_ALLOWED_ORIGIN` | The origins a browser may call from, comma-separated | `http://localhost:3100` (the site's dev server) |
| `CONTEXT_STORE` | `lite` (embedded file) or `cloud` (hosted FalkorDB) | `lite` |
| `FALKORDB_LITE_PATH` | The file, for `lite` | `.data/context.db` |
| `FALKORDB_HOST`, `FALKORDB_PORT`, `FALKORDB_USERNAME`, `FALKORDB_PASSWORD` | The hosted instance, for `cloud` | |
| `CONTEXT_DAILY_WRITES` | Texts added a day, all graphs | 200 |
| `CONTEXT_DAILY_SEARCHES` | Searches a day, all graphs | 1000 |
| `ANTHROPIC_API_KEY`, `OPENROUTER_API_KEY` | Extraction and embeddings | |

## Deploy (Vercel)

1. Create a FalkorDB Cloud instance and note its host, port, user and password.
2. Create a Vercel project whose root directory is `context_layer/`. Vercel installs the
   `pyproject.toml` dependencies (not the `lite` extra) and serves `api/index.py`; `vercel.json`
   sends every path to it and allows 300 seconds a request.
3. Set the variables above with `CONTEXT_STORE=cloud` and `CONTEXT_ALLOWED_ORIGIN` set to the
   Crediverse site's origin.
4. Build the Crediverse site (`web/`) with `NEXT_PUBLIC_CONTEXT_API` set to this project's URL;
   the static export bakes it in.

## API

| Method and path | Does |
|---|---|
| `GET /api/health` | Version and store |
| `GET /api/unlock` | Checks the passcode; writes nothing |
| `GET /api/graphs` | The graphs |
| `POST /api/graphs` `{name}` | Creates a graph |
| `DELETE /api/graphs/{g}` | Deletes a graph and all it holds; passcode; not callable from a browser (CORS) |
| `POST /api/graphs/{g}/episodes` `{text, title, available_at}` | Adds one text |
| `GET /api/graphs/{g}/view?limit=&as_of=YYYY-MM-DD` | The best-connected entities and their facts |
| `GET /api/graphs/{g}/nodes/{id}/neighbors?as_of=` | One entity's neighbours |
| `POST /api/graphs/{g}/search` `{query, as_of, center}` | Matching facts; with `center`, those nearest that entity first |
| `GET /api/graphs/{g}/timeline` | Per day: texts published, entities first named, facts first stated, facts ended |
| `GET /api/graphs/{g}/episodes/{id}?as_of=` | One text: its words, the entities it names, the facts it states |

Each fact carries its sources (oldest first), `known_at` (when the first was published) and,
once a later text contradicted it, `ended_by` (that text) and `ended_known_at`. As of a date, a
fact's end shows only if the text that ended it was published by then.

Reads and searches are open (searches count against `CONTEXT_DAILY_SEARCHES`). Creating a graph,
adding a text and `unlock` need the header `X-Passcode`.
