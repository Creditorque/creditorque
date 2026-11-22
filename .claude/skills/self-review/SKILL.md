---
name: self-review
description: Self-critique plus three review rounds on a code change before it is committed; the pre-commit review gate blocks code commits without the record. Use before every commit that stages code (Python, shell, TypeScript, Makefile, hooks), when the user says "review", "self review", "check for bugs", or when the gate blocks a commit.
---

# Self-review (self-critique + 3 rounds)

The pre-commit hook runs `scripts/review_gate.py check`: if code is staged, a record must exist
at `python3 scripts/review_gate.py path` (`.local/reviews/<hash of the staged diff>.md`,
untracked). Never bypass the hook; if it blocks, do the rounds.

## 0. Self-critique (before any reviewer)

Write down the three to five likeliest ways this change is wrong (an off-by-one in time, a
look-ahead, a test that passes trivially, a silent dtype or NaN path, a contract mismatch). For
each, run something that would show it: a targeted test, or a mutation (break the code on
purpose and confirm a test fails, then restore it).

## 1. Round 1: correctness and bugs

A reviewer agent on the diff (`feature-dev:code-reviewer`; `quant-reviewer` for research code).
Fix every finding with confidence ≥ 80, each with a regression test. Reject a finding only with
a stated reason.

## 2. Round 2: tests and research rules

- Every new public function has unit tests: the normal case, each rejection path, the edges.
- Statistical or generator code: a test against known values and a defining property.
- Each test can fail: at least one mutation check for the central behaviour.
- Research rules (CLAUDE.md): point in time, one referee, time-ordered splits, costs on.

## 3. Round 3: a fresh review of the final staged diff

Stage everything first. A new reviewer agent (not one from rounds 1–2) reads the staged diff
cold. If it finds anything, fix it, restage, and run round 3 again. Only a clean round ends it.

## The record

Write it after staging the final diff (the file name is the diff's hash):

```text
# Review: <one line on the change>
## Self-critique
- <risk> -> <what was run> -> <result>
## Round 1 — correctness
- <finding> -> fixed in <file> / rejected because <reason>
## Round 2 — tests
- <tests added, mutation checks and their result>
## Round 3 — fresh review of the final diff
- <reviewer summary>
Verdict: clean
```

Then `make test` and commit through the `ac` skill. Summarise the rounds in the commit body.
