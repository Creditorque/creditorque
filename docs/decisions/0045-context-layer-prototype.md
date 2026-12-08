# 0045 — A Context Layer prototype: Graphiti on FalkorDB, a separate service, a hidden page

Status: accepted    Date: 20261207T2115

## Context
The Knowledge Engine is the first stage of the platform: what is known, and since when. The
flywheel has one on a simulated market; nothing yet holds facts read from real text. The owner
asked for a small prototype: paste text about issuers, bonds and events, have it become a graph
at once, see the graph with its nodes, edges and their text, search it, and keep several graphs.
Constraints set by the owner: Graphiti and a graph database installed with pip (no Docker); the
page deployed on the institute site at an address not in its menu, working fully once deployed
on Vercel; code independent of the flywheel; Claude for the model; no PDF for now.

What is fundamentally true:
- A context layer needs three things together: entities and relations read from text, the time
  each became known, and retrieval by meaning and by structure. A store with only the first is a
  graph; without the second it reads the future; without the third nobody can find anything.
- A serverless function keeps nothing between requests. A graph that must outlive a request
  cannot live inside the function.
- Every ingest spends model calls on the owner's keys, so whoever can reach the page can spend.

## Options
1. **Graph database.** (a) FalkorDB Lite: pip, embedded, a file. (b) Relate: pip, in process,
   newer; Graphiti pins an old release. (c) Neo4j: a server. Kuzu is no longer listed by Graphiti.
2. **Where the deployed graph lives.** (a) FalkorDB Lite inside the Vercel function: lost between
   requests. (b) FalkorDB Cloud: the same database, hosted. (c) A small server with a disk
   running the API and FalkorDB Lite: kept, but one more thing to run.
3. **Embeddings.** Anthropic has no embedding model. (a) Voyage AI, which Anthropic recommends,
   one more key. (b) OpenRouter, already a provider here (ADR-0023), OpenAI-shaped. (c) A local
   model: too large for a function.
4. **Where the code lives.** (a) In the flywheel as its Knowledge Engine. (b) A separate package
   in this repository, deployed alone. (c) A new repository.

## Decision
FalkorDB Lite on a laptop and FalkorDB Cloud when deployed (1a, 2b): one database and one code
path, with a pip install locally and nothing kept inside the function. Embeddings through
OpenRouter (3b), the owner's choice. A separate package, `context_layer/`, with its own
environment, deployed as its own Vercel project (4b): the flywheel is paused and is not touched.
The page is on the institute site, out of its menu and sitemap, marked `noindex`, behind a
passcode, with daily limits on ingests and searches counted in the store. Claude Haiku extracts
(Graphiti's default); Sonnet can replace it if the extraction is poor. Sigma.js draws the graph,
which grows from the 300 best-connected entities by clicks. Docling is not used: pasted text
needs no parsing, and it would not fit in a function.

Time: each text is a Graphiti episode whose reference time is when the text was published. A
fact is known as of t when one of the texts that state it was published by t; its own
`valid_at` (when it was true) is not used for this.

## Results
Built and run on a laptop; not yet deployed and not yet run with the real models (the keys are
not in this repository's environment). 19 tests on a real FalkorDB Lite file with a fake in place
of the models (19 before the second review): graphs kept apart, the view, its growth by neighbours, the date filter (a fact
first published in June is absent on 15 June at 14:29 UTC and present at 14:30), a fact restated
later still known from its first text, the totals under a date, search under a date not crowded
out by 30 later facts, the passcode, the one allowed origin, both daily limits and the 503 when
keys are missing. The page was checked in a browser against the local API on a demonstration
graph of invented companies: 11 entities and 16 facts drawn with their labels, 6 and 6 as of
4 February, entity details, error messages.

A first review of the backend found no defect in the time filter, the queries' parameters or
the passcode, and four things to fix: reads started a background index build on every call; a
dated search could be crowded out by later facts; searches were not limited; the totals ignored
the date. A second, fresh review of the staged change found two more: the deployed dependencies
lacked the FalkorDB client (the local `lite` extra had hidden it), so the service could not have
started on Vercel; and a dated view still showed later texts among a fact's sources, a fact's end
set by a later text, and entity summaries rewritten later. All six were fixed before this record,
each with a test; 20 tests.

## Consequences
- The Context Layer can be used before anything else reads it. Nothing in the platform consumes
  it yet; joining it to a stage is a later decision.
- The deployed graph is hosted by a third party. On the free tier there is no TLS between the
  function and the database: only public text belongs in it until the tier is raised.
- Extraction quality, calls and time per text are unmeasured until the first live run
  (`python -m context_layer.smoke`).
- Revisit the store if the hosted tier's limits or price bind, or if the graph must stay on
  owned machines (then option 2c).
