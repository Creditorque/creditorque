# flywheel — the flywheel prototype on mock data

The five stages (Know, Explore, Signal, Invest, Learn) as one loop on a synthetic world whose
answer is known. Design: [`docs/design/08_flywheel_prototype.md`](../docs/design/08_flywheel_prototype.md);
scope: [ADR-0028](../docs/decisions/0028-flywheel-prototype-scope.md).

**Reproduce:** `uv run python -m flywheel.run --seeds 20` (about 40 s on 8 cores) runs the loop on
a 112-quarter world, one turn per quarter from quarter 68, and prints one JSON summary per seed: specs judged and
passed, scores, decisions, traces, costs, realized Brier per passed spec, and whether every
resolved trace reached Know. Each seed's ledger goes under `--out` (default
`data/flywheel/runs/<UTC time>/`, untracked). The world alone: `uv run python -m flywheel.world
--seeds 20` (about 2 s).

| File | Role | Built |
|---|---|---|
| `world.py` | L0 Mock World: 200 issuers, 112 quarters in a run (40 by default in unit tests), one planted cause (`TRUTH`) that can be made to stop, ten decoys | step 1; ADR-0036 |
| `pit.py` | The point-in-time rule: `as_of(t)` | step 1; own copy since ADR-0034 |
| `judge.py` | L1 Evaluator: trial ledger, walk-forward splits, sign-flip and issuer tests, Benjamini-Hochberg, verdict | ADR-0034 |
| `llm.py` | `claude -p` with a schema and a disk cache, used only by the LLM Idea agent | own copy since ADR-0034 |
| `store.py` | L1 PIT event store: append-only, read only through `as_of(t)` | step 1 |
| `kernel.py` | L1 clock (`turns`), the one feature and label definition (`panel`), logistic fit | step 2 |
| `contracts.py` | The five contracts: `Context`, `PassedSpec`, `Score`, `Decision`, `Trace` | step 2 |
| `know.py` | Stage 1: facts known at t plus traces resolved by t, per issuer; each spec's live record in blocks | step 2; ADR-0036 |
| `explore.py` | Stage 2: scripted Idea agent (22 specs), judged once by `judge.py` | step 2 |
| `signals.py` | Stage 3: one logistic fit per passed spec, scored at t; suspends a spec on its live record | step 2; ADR-0036 |
| `invest.py` | Stage 4: one-rule Proposer (enter above the break-even of a round trip, restore below the base rate), position and turnover rails, costs on both legs of a trade | step 2; ADR-0035; step 4c |
| `learn.py` | Stage 5: resolves outcomes at t + 4 quarters, appends traces and score outcomes, realized Brier, the book's active return after costs | step 2; ADR-0035; ADR-0036 |
| `run.py` | The loop: Know → Explore → Signal → Invest → Learn each turn | step 2 |

Tests: `tests/flywheel/` (look-ahead, append-only, the generator against its stated truth,
each stage, one run of the loop).

The package stands alone (ADR-0034): it imports nothing else from this repository. Tests:
`make flywheel-test` (about 25 s). Acceptance: `uv run python -m flywheel.run --seeds 20 --accept`
(about 90 s on 8 cores). Control for the suspension rule (step 4f): the same command with
`--stopped` and with `--stopped --no-suspend` in place of `--accept` (about 35 s each). The scripts `scripts/flywheel_*.py` measured the platform's referee through the
flywheel and reproduce only at tag `20261122T1028_v1.1.0`.
