# context_layer — Context Layer prototype

A temporal knowledge graph filled by pasting text: news, events, notes about issuers and bonds.
Graphiti extracts entities and facts with Claude, embeds them through OpenRouter, and stores them
in FalkorDB, each fact with the time its text was published. A page on another site reads it over
HTTP. Design: [docs/design/09_context_layer.md](../docs/design/09_context_layer.md); decision:
[ADR-0045](../docs/decisions/0045-context-layer-prototype.md).

It stands alone: it imports nothing from `common`, `p1`-`p5` or `flywheel`, has its own
`pyproject.toml` and environment, and deploys as its own Vercel project.

## Run it locally

```sh
cd context_layer
uv sync --extra lite                       # graphiti-core, FastAPI, embedded FalkorDB
uv run pytest -q                           # no network, no model calls
CONTEXT_PASSCODE=<choose one> CONTEXT_ALLOWED_ORIGIN=http://localhost:3000 \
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

## Configuration

| Variable | Meaning | Default |
|---|---|---|
| `CONTEXT_PASSCODE` | The shared passcode; required | none |
| `CONTEXT_ALLOWED_ORIGIN` | The one origin a browser may call from | `http://localhost:3000` |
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
   site that hosts the page.
4. Point the page at it with `NEXT_PUBLIC_CONTEXT_API` on that site's project.

## API

| Method and path | Does |
|---|---|
| `GET /api/health` | Version and store; no passcode |
| `GET /api/graphs` | The graphs |
| `POST /api/graphs` `{name}` | Creates a graph |
| `POST /api/graphs/{g}/episodes` `{text, title, available_at}` | Adds one text |
| `GET /api/graphs/{g}/view?limit=&as_of=YYYY-MM-DD` | The best-connected entities and their facts |
| `GET /api/graphs/{g}/nodes/{id}/neighbors?as_of=` | One entity's neighbours |
| `POST /api/graphs/{g}/search` `{query, as_of}` | Matching facts, for highlighting |

Every route but health needs the header `X-Passcode`.
