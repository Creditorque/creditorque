# flywheel — the flywheel prototype on mock data

The five stages (Know, Explore, Signal, Invest, Learn) as one loop on a synthetic world whose
answer is known. Design: [`docs/design/08_flywheel_prototype.md`](../docs/design/08_flywheel_prototype.md);
scope: [ADR-0028](../docs/decisions/0028-flywheel-prototype-scope.md).

**Reproduce (step 1):** `uv run python -m flywheel.world --seeds 20` (about 2 s) prints one
JSON summary per seed: records, downgrades, annual downgrade rate. The full loop will run with
`uv run python -m flywheel.run --seeds 20` once step 2 is built.

| File | Role | Built |
|---|---|---|
| `world.py` | L0 Mock World: 200 issuers × 40 quarters, one planted cause (`TRUTH`), ten decoys | step 1 |
| `store.py` | L1 PIT event store: append-only, read only through `as_of(t)` | step 1 |

Tests: `tests/flywheel/` (look-ahead, append-only, the generator against its stated truth).
