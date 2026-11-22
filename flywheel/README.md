# flywheel — the flywheel prototype on mock data

The five stages (Know, Explore, Signal, Invest, Learn) as one loop on a synthetic world whose
answer is known. Design: [`docs/design/08_flywheel_prototype.md`](../docs/design/08_flywheel_prototype.md);
scope: [ADR-0028](../docs/decisions/0028-flywheel-prototype-scope.md).

**Reproduce:** `uv run python -m flywheel.run --seeds 20` (about 8 s per seed) runs the loop,
one turn per quarter from quarter 28, and prints one JSON summary per seed: specs judged and
passed, scores, decisions, traces, costs, realized Brier per passed spec, and whether every
resolved trace reached Know. Each seed's p2 ledger goes under `--out` (default
`data/flywheel/runs/<UTC time>/`, untracked). The world alone: `uv run python -m flywheel.world
--seeds 20` (about 2 s).

| File | Role | Built |
|---|---|---|
| `world.py` | L0 Mock World: 200 issuers × 40 quarters, one planted cause (`TRUTH`), ten decoys | step 1 |
| `store.py` | L1 PIT event store: append-only, read only through `as_of(t)` | step 1 |
| `kernel.py` | L1 clock (`turns`), the one feature and label definition (`panel`), logistic fit | step 2 |
| `contracts.py` | The five contracts: `Context`, `PassedSpec`, `Score`, `Decision`, `Trace` | step 2 |
| `know.py` | Stage 1: facts known at t plus traces resolved by t, per issuer | step 2 |
| `explore.py` | Stage 2: scripted Idea agent (22 specs), judged once by the p2 Evaluator | step 2 |
| `signals.py` | Stage 3: one logistic fit per passed spec, scored at t | step 2 |
| `invest.py` | Stage 4: one-rule Proposer, position and turnover rails, costs | step 2 |
| `learn.py` | Stage 5: resolves outcomes at t + 4 quarters, appends traces, realized Brier | step 2 |
| `run.py` | The loop: Know → Explore → Signal → Invest → Learn each turn | step 2 |

Tests: `tests/flywheel/` (look-ahead, append-only, the generator against its stated truth,
each stage, one run of the loop).
