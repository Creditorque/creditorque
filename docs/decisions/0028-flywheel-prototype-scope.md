# 0028 — Flywheel prototype: standalone package, scripted agents, JSON output, downgrades only

Status: accepted    Date: 20261121T2118

## Context
The flywheel prototype design (system v0.2.1, `docs/design/flywheel/`) left four questions open
before code: where the code lives, whether v0 agents are language models or scripts, how the
prototype is shown, and which events it predicts. The prototype must close one full turn on mock
data (Design 08) without disturbing the real-data pipelines.

## Options
1. **Code location.**
   (a) Inside the p1–p5 packages: reuses their pipelines, but every prototype change risks
   breaking a real-data module.
   (b) A standalone `flywheel/` package reusing only `common.pit` and `p2_research_validation`:
   free to change daily, at the cost of some duplicated plumbing.
2. **Agents.**
   (a) LLM agents from the start: tests the real interface early, but runs are slow, cost quota
   and are not deterministic, so a failure cannot be pinned on the loop.
   (b) Scripts for all of v0 behind the same interface, the Idea agent moved to `claude -p` once
   the skeleton passes: deterministic and free, but may hide what only a model would expose.
3. **Output.**
   (a) A Prototype page on the site: easy to show, but a page to build and keep in step while
   the contracts still move.
   (b) Command line plus JSON reports only: nothing extra to maintain; seen only by people who
   run it.
4. **Events.**
   (a) Downgrade, call and tender: closer to the real platform, but three targets and label
   pipelines before the loop has turned once.
   (b) Downgrade only: one target closes the loop; calls and tenders wait.

## Decision
1(b), 2(b), 3(b), 4(b). A standalone package can change daily without breaking real-data modules,
while sharing the one PIT invariant and the one referee. Scripted agents make the skeleton
deterministic and free, so a failure points at the loop rather than at a model. Nothing in the
first turn reads a page, and JSON is what a page would render later. One event type is enough to
close the loop.

## Consequences
- `flywheel/` sits beside p1–p5 in the dependency order: it may import `common` and p2, nothing
  imports it.
- The agent interface must be fixed before the scripts are written, so the LLM swap touches one
  class.
- The site shows nothing of the prototype until a later decision.
- We will know it was wrong if p2 cannot score an event-probability signal with a thin adapter,
  or if the scripted Idea agent passes the skeleton but the `claude -p` swap needs changes
  outside the Idea agent (a contract problem the scripts hid).
