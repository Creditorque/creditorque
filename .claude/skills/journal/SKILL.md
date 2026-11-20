---
name: journal
description: Append an entry to the engineering journal (docs/journal.md) and, when a choice between real alternatives was made, a decision record in docs/decisions/. Use after any decision, experiment result, failure, fix, scope cut or surprising finding, and when the user says "log this", "journal", "record this decision".
---

# Journal entries and decision records

The journal is the raw material for the story of how the system evolved, so it must be
honest, specific and linked to evidence.

## Journal entry (`docs/journal.md`, append at the end)

```text
## <YYYYMMDDTHHMM ET> — <short title>
Context:  why this came up (one or two sentences)
Tried:    what was done; link commits (short hash), reports, ledger trial ids
Result:   what happened, with numbers (Sharpe, DSR, PBO, precision, counts, runtimes)
Learned:  what changes because of it
Next:     the follow-up
Tags:     decision | experiment | failure | fix | process | cut
```

Rules:
- Get the time with `TZ=America/New_York date '+%Y%m%dT%H%M'`.
- Never edit or delete an earlier entry; correct it with a new entry that references it.
- Failures get the same detail as successes: what was expected, what happened, why.
- Numbers come from reports or the ledger, not memory. If a number is not yet measured, say so.
- Neutral content rules from `CLAUDE.md` apply: no organizations or people, and no mention of who the work is for.
- One entry per meaningful step, not per commit. Typical length: 6–10 lines.

## Finding (`docs/findings.toml`)

When the entry records something tried (experiment, method, fix, rule change), also append a
`[[finding]]` with the next id: `date`, `area`, `title`, `tried`, `result`, `outcome`
(`worked` | `failed` | `mixed` | `caught`), `gist` (the one-line lesson) and `evidence`
(repository paths, ADR ids, commits). Failed ideas get a finding too. Then run `make site`.

## Decision record (`docs/decisions/NNNN-title.md`)

Write one when at least two real options were considered. Use the template in
`docs/decisions/README.md`, add a row to its index table, and link the record from the journal
entry's Tags line. Accepted records are never edited; a change of mind is a new record with
`Status: accepted`, and the old one gets only its status line changed to `superseded by NNNN`.

## At the end of the build

The journal, decision records, git log and ledger together are the source for a
"how this system evolved" document: phases, key decisions, failures and what they changed.
Build that document from these sources only; do not reconstruct events from memory.
