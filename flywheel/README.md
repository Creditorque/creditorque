# flywheel — the flywheel prototype on mock data

The five stages (Knowledge Engine, Signal Forge, Autonomous Agent Studio, Systematic Credit,
Outcomes; ADR-0037) as one loop on a synthetic world whose
answer is known. Design: [`docs/design/08_flywheel_prototype.md`](../docs/design/08_flywheel_prototype.md);
scope: [ADR-0028](../docs/decisions/0028-flywheel-prototype-scope.md).

The loop is a core and four rings (ADR-0043). The core runs by default: signals on the
financial fields, the judge, the book, the outcomes. `--rings all` adds the spread and text
recipes (`inputs`), the scripted PM (`pm`), the Event Impact Study (`events`) and the theme
cap (`theme-cap`); any of them can be named alone, as in `--rings pm,events`.

**Reproduce:** `uv run python -m flywheel.run --seeds 20 --rings all` (about 60 s on 8 cores) runs the
whole loop on a 112-quarter world, one turn per quarter from quarter 68, and prints one JSON summary per seed: specs judged and
passed, the PM's skills judged and passed, the event hypotheses and the answer to the PM's
question, what each team registered, insights fired and whether any read ahead, scores,
decisions, traces, costs, realized Brier per passed spec, and whether every resolved trace
reached Know. Each seed's ledger goes under `--out`, with `insights.jsonl` (every insight the
PM receives: issuer, skill, action, evidence path, whether its skill is approved) (default
`data/flywheel/runs/<UTC time>/`, untracked). The world alone: `uv run python -m flywheel.world
--seeds 20` (about 2 s).

| File | Role | Built |
|---|---|---|
| `world.py` | L0 Mock World: 200 issuers, 112 quarters in a run (40 by default in unit tests); a leverage cause (`TRUTH`) that can be made to stop, ten decoy fields; three macro themes with dated shocks, two of which downgrade exposed issuers a year later and one of which does nothing | step 1; ADR-0036; ADR-0038 |
| `pm.py` | L0 scripted PM: dated notes (three skills, the links of one theme, three views, one question with the team picked for it) | ADR-0038; ADR-0041 |
| `pit.py` | The point-in-time rule: `as_of(t)` | step 1; own copy since ADR-0034 |
| `judge.py` | L1 Evaluator: trial ledger, walk-forward splits, sign-flip and issuer tests, Benjamini-Hochberg, verdict | ADR-0034 |
| `llm.py` | `claude -p` with a schema and a disk cache, used only by the LLM Idea agent | own copy since ADR-0034 |
| `store.py` | L1 PIT event store: append-only, read only through `as_of(t)` | step 1 |
| `kernel.py` | L1 clock (`turns`), the one feature and label definition (`panel`; level, change, momentum, volatility), logistic fit | step 2; ADR-0040 |
| `contracts.py` | The eleven contracts: `Context`, `SpecRecord`, `PassedSpec`, `Score`, `Decision`, `Trace`, `Skill`, `Insight`, `View`, `Hypothesis`, `Question` | step 2; ADR-0036; ADR-0038; ADR-0041 |
| `know.py` | Stage 1, Knowledge Engine: facts known at t plus traces resolved by t, per issuer; each spec's live record in blocks; PM notes digested into skills, links, views and questions; the knowledge layer (`layer`, `reach`); insights with evidence paths | step 2; ADR-0036; ADR-0038; ADR-0041 |
| `signals.py` | Stage 2, Signal Forge: `recipes` (27: financial fields, the spread series, the text read by a word list), `history` (a recipe's walk-forward forecasts known at t), `score` (one logistic fit, a probability per issuer); independent of the Studio, no verdict | step 2; ADR-0037; ADR-0040 |
| `teams.py` | Stage 3, the Studio's data: the catalogue of seven agents, the three predefined teams, `check` (a team needs the Evaluator before the Reporter), hypotheses of two kinds, the Event Reader | ADR-0041 |
| `explore.py` | Stage 3, Autonomous Agent Studio: a team is an ordered list of catalogue agents acting on one `Work`; each team's hypotheses are one family of trials judged once by `judge.py`. Signal Search (`run`), Skill Audit (`audit`), Event Impact Study (`events`: its approved rules trade as a skill does), a team the PM picked (`ask`: an answer, never traded); approval is withdrawn on the live record | step 2; ADR-0036; ADR-0037; ADR-0038; ADR-0041 |
| `invest.py` | Stage 4, Systematic Credit: one-rule Proposer on a score's edge over its own reference (enter above the break-even of a round trip, restore below zero), position, theme and turnover limits in seven named parts (a theme's active weights sum to at most 2.5% of the book, ADR-0042), costs on both legs of a trade; an underweight names the sources that own it | step 2; ADR-0035; step 4c; ADR-0039; ADR-0042 |
| `learn.py` | Stage 5, Outcomes: resolves outcomes at t + 4 quarters, appends traces and score outcomes, realized Brier, the book's active return after costs; grades every insight and PM view; one account per source, summing to the book | step 2; ADR-0035; ADR-0036; ADR-0039 |
| `run.py` | The loop each turn: Outcomes resolves, Knowledge Engine, the Studio's teams (calling the Forge), the Forge's scores, Systematic Credit, Outcomes records; which rings run, and the acceptance test over their conditions | step 2; ADR-0037; ADR-0041; ADR-0043 |

Tests: `tests/flywheel/` (look-ahead, append-only, the generator against its stated truth,
each stage, one run of the loop).

The package stands alone (ADR-0034): it imports nothing else from this repository. Tests:
`make flywheel-test` (about 150 s). Acceptance: `uv run python -m flywheel.run --seeds 20 --accept`
for the core (nine conditions, about 2 minutes on 8 cores) and the same with `--rings all` for
the whole loop (fourteen, about 7 minutes). An acceptance run also writes `scorecard.json`: each
world's book in a PM's units (active return, tracking error, information ratio, maximum drawdown,
turnover, cost share), measured and not judged (ADR-0044). Control for the suspension rule (step 4f): the whole-loop command with
`--stopped` and with `--stopped --no-suspend` in place of `--accept` (about 35 s each). The scripts `scripts/flywheel_*.py` measured the platform's referee through the
flywheel and reproduce only at tag `20261122T1028_v1.1.0`.
