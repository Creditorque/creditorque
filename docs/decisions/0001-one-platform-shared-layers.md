# 0001 — One platform with a shared data layer and one referee

Status: accepted    Date: 20261119T2030

## Context
Five research directions must each have a working minimum version within about 18 working hours,
and the result must read as one coherent system.

## Options
1. **Five independent projects.** Simple to start; duplicated data code, five inconsistent
   validation standards, no shared story.
2. **One platform, layered.** A shared point-in-time data layer, one validation engine used by
   every module, higher modules built on lower ones. More upfront design; much less duplicated work.

## Decision
Option 2. Layers: `common` ← `p2` ← `p1`, `p3`, `p4` ← `p5`; lower layers never import higher ones.

## Consequences
- Data fetching and point-in-time handling are written once.
- Every result is judged by the same rules, so results are comparable across modules.
- Risk: a bug in `common` or `p2` affects everything. Mitigated by building and testing them first.
