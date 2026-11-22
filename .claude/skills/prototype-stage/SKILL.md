---
name: prototype-stage
description: Rules for the flywheel prototype while it is pre-1.0 (all mock data, walking skeleton first). Use when designing, reviewing or building any flywheel component, when adding a field to a contract, when cutting a new design snapshot, or when the user asks "is this too much", "simplify", or "bump the version".
---

# Prototype stage (flywheel, pre-1.0)

This stage has one goal: one full turn of the five stages on mock data, passing the
acceptance test in the current design snapshot (`docs/design/flywheel/`). Later stages add
their own skills; keep this one short.

## Simplicity test (apply to every part before adding it)

A part belongs in v0 only if a stage of the first full turn reads its output, or the
acceptance test needs it. Otherwise it goes on that component's "Not yet" list, with the
condition that brings it back. Check for these, which v0.1.0 had:

- the same number computed in two places (compute it once, where it is consumed);
- a second place that advances time (only the kernel clock `turn(t)` does);
- a store or service that no stage of the turn reads;
- a contract field that no v0 stage produces or reads;
- a mock-data round trip (generate text, then parse it back) that tests nothing;
- an acceptance test that only passes with look-ahead or on a lucky seed (state rates over seeds).

## Fixed rules

- Mock world only; it plants one known cause plus pure noise, stated one way.
- Every record has `available_at`; every read goes through `as_of(t)`.
- One referee (`flywheel/judge.py`, ADR-0034; the flywheel imports nothing from the older modules), one ledger, one clock.
- Scripted agents sit behind the same interface the LLM version will use.
- English only in the repo: no Chinese version of any file is tracked; a Chinese copy, if
  wanted, goes in the ignored `private.docs/`.
- Deepen one stage at a time, only after the skeleton runs; each step gets a journal entry
  and a finding (`journal` skill, `docs/findings.toml`, `make site`, `make test`).

## Versioning (one system version, one version per component)

Seven components (world, kernel, know, explore, signal, invest, learn) each have
`docs/design/flywheel/VERSION.<component>`; the system has `docs/design/flywheel/VERSION`.
A contract belongs to the component that produces it.

1. Pick the part for each changed component: major = a contract field removed or renamed
   (from 1.0.0 on); minor = a new part, a contract field or a scope change (before 1.0.0,
   removals too); patch = wording or a fix with no contract change.
2. `make flywheel-component C=<component> PART=<part>` for each changed component, then
   `make flywheel-version PART=<largest part>` (patch if no component changed); it prints the
   stem `<YYYYMMDDTHHMM>_v<A.B.C>`.
3. Write new snapshot files `<stem>_flywheel_prototype_en.html` with each component's
   version in its heading; never edit old ones. In the README, update the Components table
   (version and a Changes entry), mark the previous snapshot row superseded, add the new row on top.
4. Run the denylist scan (`sh .githooks/pre-commit` on staged files) before any commit.

1.0.0 means the walking skeleton passes its acceptance test.
