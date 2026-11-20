# 0003 — Choose the later timestamp when availability is ambiguous

Status: accepted    Date: 20261119T2110

## Context
Several sources do not state exactly when a value became public: FRED posts market series with a
lag; ETF holdings files are dated as of one day and published the next; macro series are revised.

## Options
1. **Observation date.** Simple; overstates what was knowable and creates look-ahead bias.
2. **Latest plausible publication time.** Slightly delays signals; never uses unknowable data.

## Decision
Option 2, per source rules in Design 00 §2. SEC data uses the filing acceptance time; revised
macro data uses ALFRED vintages.

## Consequences
- Backtests may slightly understate achievable performance; they cannot overstate it through timing.
- p2's look-ahead check relies on these timestamps, so the rules are tested in `common`.
