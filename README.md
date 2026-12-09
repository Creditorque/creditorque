# CrediTorque

**AI for credit research: agents, LLMs and one referee in a single research loop.**
An end-to-end research prototype that takes what a credit team knows, turns it into tested ideas
and trades only the ones an independent referee approves, after costs. Built on public data and a
simulated credit market whose true causes are known.

- Site: [www.creditorque.com](https://www.creditorque.com), with the live [Context Engine](https://www.creditorque.com/context/)
- Slides: [www.creditorque.com/deck/](https://www.creditorque.com/deck/) (25 slides, [PDF](https://www.creditorque.com/creditorque-deck.pdf))
- What worked and what did not: [`docs/findings.md`](docs/findings.md), 117 findings

> **Important notice.** A personal learning project: one independent attempt to build what a
> credit research team could use, based on a personal understanding of credit research. Not
> affiliated with or endorsed by any firm. The flywheel results come from a simulated market in
> which the PM and the agents are scripts; a result there shows the machine is built correctly,
> not that a strategy works on real bonds. Public data only. Not investment advice. Provided as
> is, without warranty; much of the code was written with an AI coding assistant.

## The loop

```mermaid
flowchart LR
    K["<b>1 · Know</b><br/>Context Engine<br/>LLMs file every fact with its<br/>source and the day it became public"]
    S["<b>2 · Signal</b><br/>Signal Forge<br/>prices, filings and news<br/>into forecasts"]
    T["<b>3 · Test</b><br/>Agent Studio<br/>agents propose ideas;<br/>one referee, in code, approves few"]
    I["<b>4 · Invest</b><br/>Systematic Credit<br/>trades approved ideas after<br/>costs, within signed-off limits"]
    L["<b>5 · Learn</b><br/>Outcomes<br/>each result is graded<br/>and kept, failures included"]
    TEAM(["<b>AI team</b><br/>runs the loop;<br/>PMs tell, ask and sign off"])

    subgraph top[" "]
        direction LR
        K -->|facts| S -->|forecasts| T
    end
    subgraph bottom[" "]
        direction RL
        I -->|trades| L
    end
    T -->|approved ideas| I
    L -->|outcomes| K
    TEAM ~~~ top

    classDef know fill:#e3f4f0,stroke:#0d8a72,color:#0f172a
    classDef sig fill:#efe8fb,stroke:#7a48d4,color:#0f172a
    classDef test fill:#e6ecfb,stroke:#2f5bd3,color:#0f172a
    classDef inv fill:#fbeee2,stroke:#c25e0c,color:#0f172a
    classDef learn fill:#eceff3,stroke:#55657a,color:#0f172a
    classDef team fill:#0f172a,stroke:#0f172a,color:#ffffff
    class K know
    class S sig
    class T test
    class I inv
    class L learn
    class TEAM team
    style top fill:none,stroke:none
    style bottom fill:none,stroke:none
```

Every idea, from a person or an agent, goes through the same referee with its pass bar written
down before the run, and every attempt is counted, so a lucky result cannot pass for skill.
Every fact keeps the moment it became public, and no decision may read it earlier.

## Results so far

| What | Result | Where |
|---|---|---|
| The whole loop on a simulated market with a known answer, 20 random markets | **14 of 14** tests passed, each bar set before the run | [`/flywheel/`](https://www.creditorque.com/flywheel/) |
| Finding the planted cause of downgrades | **20 of 20** markets, and **0** false finds in markets with no cause | F80, F81 |
| A rule an agent team proposed itself | approved in **16 of 20** markets; the decoy rule in **0** | F95 |
| Look-ahead | **69,328** decision traces checked, **0** read a fact before it was public | acceptance run |
| Strategies on public bond data (factor composites, an LLM agent's proposals, event forecasts) | **1 of 56** passed the referee; every rejection is kept with its reason | [`/notebook/trials/`](https://www.creditorque.com/notebook/trials/) |
| Trading costs | turned all 8 factor composites from a positive to a negative Sharpe ratio; entering only above break-even cut the share of return lost to costs from 72% to 35% (simulated) | F20, F82, F84 |
| The build itself | 117 ideas recorded: 52 worked, 25 mixed, 17 failed, 23 caught by a check | [`docs/findings.md`](docs/findings.md) |

The short version of what this taught: costs decide a credit idea before the signal does;
evidence is counted in independent time periods, not in rows or names; and a rule fixed before
the run turns a miss into a clean answer.

## Architecture

```mermaid
flowchart BT
    SRC["<b>Public data</b><br/>SEC EDGAR · FRED · public prices"]
    MOCK["<b>Simulated credit market</b><br/>200 issuers · planted cause · decoys<br/>a world with no cause"]
    FW["<b>flywheel/</b><br/>the five-stage loop, its own referee (judge.py),<br/>scripted PM and agent teams, one LLM Idea agent"]
    CL["<b>context_layer/</b><br/>Context Engine service: Graphiti on FalkorDB,<br/>Claude extraction, dated facts · live"]
    OLD["<b>common/ · p1–p5</b><br/>first build on public data: point-in-time store,<br/>referee (p2), factors, signals, knowledge, research agent<br/>frozen at v1.1.0"]
    REP["<b>reports/ · docs/</b><br/>committed results, 117 findings,<br/>journal, 53 decision records"]
    WEB["<b>web/</b><br/>site and slides (Next.js, static export);<br/>every number read from committed reports"]

    SRC ==> OLD
    MOCK ==> FW
    SRC -.->|texts| CL
    FW ==> REP
    OLD ==> REP
    REP ==> WEB
    CL -.->|read over HTTP| WEB

    classDef src fill:#f1f5f9,stroke:#64748b,color:#0f172a
    classDef core fill:#e6ecfb,stroke:#2f5bd3,color:#0f172a
    classDef svc fill:#e3f4f0,stroke:#0d8a72,color:#0f172a
    classDef old fill:#ffffff,stroke:#94a3b8,stroke-dasharray:4 3,color:#475569
    classDef out fill:#fbeee2,stroke:#c25e0c,color:#0f172a
    class SRC,MOCK src
    class FW core
    class CL svc
    class OLD old
    class REP,WEB out
```

Read it bottom-up: data at the bottom, results and the site at the top. `flywheel/` and
`context_layer/` stand alone and import nothing from the first build (ADR-0034, ADR-0045);
the first build (`common/`, `p1`–`p5`) is kept as the record of what was tried on real data.

## Quick start

```bash
make setup          # .venv with uv; Python >= 3.11
make test           # unit tests; `make flywheel-test` and `make context-test` run one part
make lint           # ruff
uv run python -m flywheel.run --seeds 20 --rings all   # the whole loop, 20 simulated markets (~60 s)
make site-dev       # build the site data from committed reports and run the site locally
make deck           # print the slides to web/public/creditorque-deck.pdf (needs Chrome)
```

The Context Engine runs as its own service; see [`context_layer/README.md`](context_layer/README.md).

## Repository layout

| Path | What it holds |
|---|---|
| `flywheel/` | The loop on a simulated market: world, scripted PM, signals, agent teams, referee, book, outcomes ([README](flywheel/README.md), design 08) |
| `context_layer/` | The Context Engine service: a dated knowledge graph filled from pasted text (design 09) |
| `common/`, `p1_…` to `p5_…` | The first build on public data: point-in-time data layer, validation engine, systematic credit, predictive signals, knowledge layer, research agent (frozen at v1.1.0) |
| `web/` | The site and the slides, built from committed reports (`make site`, `make deck`) |
| `reports/` | Committed results per module and per flywheel version |
| `docs/findings.md` | Every idea tried, its outcome and its lesson |
| `docs/journal.md`, `docs/decisions/` | The engineering journal and 53 decision records |
| `docs/design/`, `docs/learn/` | Design documents 00–09 and learning notes for the methods used |
| `docs/commit-map.md` | Original commit hashes cited in the journal, mapped to the public repository's (public repository only) |
| `data/` | Raw and processed data, **not committed** (see `data/README.md`) |

## Principles

1. **Point in time everywhere.** Each record carries `available_at`, the first moment it could
   be known; a decision at time *t* reads only what was available by *t*.
2. **One referee.** Every idea, from a person or an agent, is judged by the same code with bars
   set in advance, and every trial is counted, failures included.
3. **Costs on by default.** Every backtest is judged after trading costs.
4. **Report what failed.** A rejected idea is recorded with its reason, never deleted.
5. **Reproducible.** One command per module; LLM responses are cached on disk keyed by their
   inputs, and every extracted fact carries its source quote.
6. **Public data only.** Raw data and full-text documents are not redistributed; only fetch
   scripts and derived results are committed.

## Versions and setup

Versions are prefixed with a compact timestamp, e.g. `20261122T1249_v1.2.0`; the flywheel has
its own system versions (`flywheel-v1.12.0`). See [`CHANGELOG.md`](CHANGELOG.md).

```bash
git config core.hooksPath .githooks   # once per clone: enables the pre-commit checks
```

Claude Code project settings live in `.claude/`: a guard against history rewrites and bypassed
checks, and a hook that runs ruff on every Python file it writes.
