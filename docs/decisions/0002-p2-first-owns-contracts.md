# 0002 — Build the validation engine first; it owns the result contracts

Status: accepted    Date: 20261119T2110

## Context
p1, p3 and p5 all produce results that must be validated. If each defines its own output shape,
the validation engine must adapt to each, and "one referee" becomes a convention, not a guarantee.

## Options
1. **Build modules first, validation last.** Faster first results; validation is retrofitted and
   tends to be bent to fit results that already exist.
2. **Build p2 first and define `StrategyResult` / `SignalResult` in p2.** Slower first result;
   every module is written against a fixed contract and cannot skip validation.

## Decision
Option 2. p2 also needs no external data (it runs on a synthetic panel), so it can be built while
the data source decision (D1) is still open.

## Consequences
- p2's demo cases double as integration tests for the contracts.
- Changing a contract later means changing p2 first, which is deliberate friction.
