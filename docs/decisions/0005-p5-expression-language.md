# 0005 — p5 hypotheses in a restricted expression language

Status: accepted 20261122 by ADR-0031 (proposed 20261119T2110)    Decision ID: D3

## Context
The research agent turns hypotheses into factors. Generated code can contain look-ahead, access
files or the network, or simply be hard to review.

## Options
1. **Free Python in a sandbox.** Most expressive; needs isolation and an import allowlist; each
   factor must be read to check for look-ahead.
2. **Restricted expression language over a point-in-time feature catalog.** Less expressive;
   look-ahead is impossible by construction (no negative lags, no access to returns); no sandbox;
   every hypothesis fits on one line.

## Decision
Option 2 for the minimum version; option 1 is stretch scope.

## Consequences
- Evaluation is safe and cheap, so more hypotheses fit in the time budget.
- Hypotheses that need text features or new data cannot be expressed; the rejection log records
  such cases as "not expressible", which is itself a finding.
