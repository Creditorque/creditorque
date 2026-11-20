# 0006 — Pre-register thresholds, expectations and success criteria

Status: accepted    Date: 20261119T2122

## Context
Every module produces a verdict against thresholds (DSR, PBO, Brier skill) and demo expectations.
If those can change after results are seen, a verdict proves nothing.

## Options
1. **Fix thresholds informally and report them.** Low effort; nothing shows they were fixed in advance.
2. **Commit thresholds, demo expectations and success criteria before the first real run, and cite
   the run's commit in every report.** Slight overhead; the git history becomes the evidence.

## Decision
Option 2. Design 00 §1.1 holds success criteria and acceptable negative results; Design 02 §5.5
and §8 hold thresholds and demo expectations.

## Consequences
- Changing a threshold after a run is still possible, but it is a visible commit with a journal entry.
- Some results will be reported as REJECT that a looser rule would have passed; that is the point.
