# Engineering journal

A running record of how this platform was built: what was decided, what was tried, what failed,
and what was learned. Entries are appended, never edited after the fact; a later entry corrects
an earlier one. Decisions with real alternatives also get a record in [`decisions/`](decisions/README.md).

Entry format:

```text
## <YYYYMMDDTHHMM ET> — <title>
Context:  why this came up
Tried:    what was done (with links to commits, reports, or ledger trials)
Result:   what happened, including numbers
Learned:  what changes because of it
Next:     the follow-up
Tags:     decision | experiment | failure | fix | process
```

---

## 20261119T2030 — One platform, five modules, one referee
Context: five research directions (systematic credit, event prediction, knowledge layer, research
agent, validation) and about 18 working hours.
Tried: designed them as layers of one platform sharing a point-in-time data layer and a single
validation engine, instead of five independent demos. Scaffolded the repository, `common.pit`
(as-of filter and look-ahead guard) with 5 tests, CI on GitHub Actions.
Result: scaffold commit; CI green.
Learned: sharing the data layer and the referee is what makes the scope fit the time; it also
makes the story consistent: every result faces the same tests.
Next: guardrails before any research code.
Tags: decision — see [ADR-0001](decisions/0001-one-platform-shared-layers.md)

## 20261119T2041 — Guardrails before code
Context: the repository will be shared; raw data, secrets and private notes must never be committed.
Tried: four layers: `.gitignore`; a git pre-commit hook scanning staged files against an untracked
term list; a Claude Code pre-tool hook blocking history rewrites, skipped hooks and force-adds; a
read-only release-auditor agent.
Result: the pre-commit hook blocked its first real commit, because a hook script was not formatted.
Learned: a check that fails on day one is working; fix the input, never bypass the check.
Next: project rules in `CLAUDE.md`, skills and reviewer agents.
Tags: process, fix

## 20261119T2048 — The guard blocked its own edit
Context: extending the Bash guard to also block `+refspec` pushes and branch deletion.
Tried: edited the guard through a shell heredoc whose text contained the very pattern being blocked.
Result: the guard denied the command. Edited the file directly instead and moved the test cases
into a table-driven script, `tests/hooks/test_guard_bash.sh` (14 cases), now run in CI.
Learned: a pattern-matching guard sees command text, not intent. Test it with a table of
should-block and should-allow cases rather than ad-hoc commands.
Next: design documents before the validation engine.
Tags: failure, fix

## 20261119T2110 — Contracts before code: design documents
Context: five modules will be built by different sessions in a short time; the interfaces must be
fixed first or the pieces will not fit.
Tried: one overview with shared contracts (time conventions, identifiers, data shapes passed
between modules) and one design document per module, each with minimum and stretch scope,
method, tests, limitations and open decisions.
Result: `docs/design/00`–`07`. Four decisions left open with deadlines (D1–D4).
Learned: writing the p2 demo cases down first exposed a calibration question: a "200 random
strategies" demo only shows a best Sharpe near 1.2 if the sample is about 60 months; with 240
months the best of 200 noise strategies is closer to 0.6. Sample length is now stated in the design.
Next: ADRs for the decisions already made; build p2.
Tags: decision — see [ADR-0002](decisions/0002-p2-first-owns-contracts.md),
[ADR-0003](decisions/0003-conservative-available-at.md)

## 20261119T2120 — Readable by non-specialists
Context: the design documents used ASCII diagrams and assumed the reader knows the jargon.
Tried: replaced ASCII art with Mermaid diagrams (flowcharts, a Gantt chart for purged k-fold, ER
diagrams, a bitemporal timeline) and added a glossary with a plain-language column to each document.
Result: every design document now ends with a glossary; GitHub renders the diagrams inline.
Learned: a diagram of the purge and embargo windows explains them faster than a paragraph.
Next: start this journal and the decision records as a habit, not an afterthought.
Tags: process

## 20261119T2119 — Pre-commit review of the design: five contradictions
Context: before committing the design documents, three independent read-only reviews checked
technical correctness, clarity, and the repository rules; the diagrams were also rendered to PNG
and inspected rather than trusted to look right.
Tried: fixed every finding at confidence ≥ 80.
Result: real defects found and fixed:
1. Layer numbers contradicted the import rule: the knowledge layer was drawn below the
   validation engine but imports it. Layers are now defined by the import graph
   (common → p2 → p1/p3/p4 → p5), and the diagrams read bottom-up with the foundation at the bottom.
2. The label-timing bias check (`label_start <= decision_at` → FAIL) would have failed every valid
   row, because p3 defines `label_start = decision_at`. Now strictly `<`.
3. The verdict flowchart and the verdict table disagreed (DSR 0.9 with PBO 0.7: REJECT in the
   table, INCONCLUSIVE in the chart). The chart now applies the REJECT conditions first.
4. DSR's expected-maximum formula is undefined at N = 1; the convention SR0 = 0 is now explicit
   and carried into the function spec.
5. A data-flow edge (p4 facts → p3) distorted the rendered layer layout; it is now described in
   text instead of drawn as a layer link.
Plus clearer ER relation names, a two-clock table for the bitemporal example, and glossary gaps.
Learned: diagrams and tables that describe the same rule drift apart unless one is derived from
the other; a rule stated twice needs a check that both say the same thing. Rendering diagrams
before committing catches layout claims that the source text cannot show.
Next: three rounds of self-critique of the design, each with a different lens.
Tags: failure, fix, process
