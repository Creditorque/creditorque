# L08 — Bitemporal data and knowledge graphs

Version 0.1 · Used by: p4 (p3 and p5 read its facts) · Design: [05 §3–4](../design/05_p4_knowledge_layer.md) · Builds on: [L01](L01_point_in_time.md)

## 1. The question

A company reports net leverage of 3.8x for 2023, then restates it to 4.3x six months later.
What was 2023 leverage? It depends on whether you ask about the world or about what you knew, and
when. How do you store facts so both questions have a correct answer?

## 2. Intuition first

Every fact has two dates. **Valid time**: when it was true in the world (fiscal year 2023).
**Knowledge time**: when you could first have read it (the day the filing was accepted). L01 used
one date, `available_at`, which is knowledge time. Valid time is needed as soon as one fact can be
corrected by a later one: the correction is about the same valid time, but arrives at a later
knowledge time.

The rule that makes this work is that **nothing is overwritten**. A correction is a new row that
says "I supersede that one". Asking "what did we know on 1 June 2024?" filters on knowledge time
and ignores corrections that arrived later, so a backtest at that date sees the old number.

A **knowledge graph** is just the facts drawn as a picture: things (issuer, bond, commitment) are
nodes; facts that link them are edges. Built from the facts known at `t`, it is the analyst's
picture of the company as of `t`.

```mermaid
flowchart LR
    I["Issuer"] -->|issues| B["5.25% notes 2029"]
    I -->|reports| M["Net leverage FY2023 = 3.8x<br/>known 2024-02-20"]
    I -->|commits_to| C["Net leverage below 3x<br/>by FY2025"]
    M -.->|contradicts| C
```

## 3. Precise version

A fact row: `(subject, predicate, object, value, valid_from, valid_to, recorded_at, supersedes,
source span)`.

- `facts_known_at(t)` = rows with `recorded_at ≤ t`, minus any row `r` for which another row
  `s` with `s.supersedes = r.fact_id` and `s.recorded_at ≤ t` exists.
- `facts_true_at(v, known_at = t)` = rows of `facts_known_at(t)` with
  `valid_from ≤ v < valid_to` (`valid_to` null = still open).
- Append-only: rows are never updated or deleted, so any past query reproduces exactly.
- A **triple** is (subject, predicate, object); the graph has one node per subject and object
  entity and one edge per triple.

## 4. Worked example

| fact | value | valid time | recorded_at | supersedes |
|---|---|---|---|---|
| A | net leverage 3.8x | FY2023 | 2024-02-20 | — |
| B | net leverage 4.3x | FY2023 | 2024-08-05 | A |

- `facts_known_at(2024-06-01)` = {A}: B is not yet recorded.
- `facts_known_at(2024-09-01)` = {B}: A is superseded by B, which is known.
- A premise "net leverage ≤ 4.0x" evaluated on 2024-06-01 holds (3.8); on 2024-09-01 it is
  breached (4.3). The alert's `fired_at` is 2024-08-05, the knowledge time of B, not FY2023.

A store with one date column would either overwrite A (and a June 2024 backtest wrongly sees 4.3x)
or keep both without the link (and on 2024-09-01 it has two answers for one question).

## 5. In this repository

- `p4_knowledge_layer/store.py`: `append_facts`, `facts_known_at`, `facts_true_at`.
- `data/p4/facts.parquet`: the one fact table; the graph is built in memory from it.
- `common.pit` (L01) already enforces knowledge time for numeric data; p4 adds valid time.

## 6. Common mistakes

- Using the period end (valid time) as the date a fact was known. FY2023 numbers are known in
  February 2024 at the earliest; treating them as known on 31 December is look-ahead.
- Updating a row in place to fix an error. The fix is correct, but every earlier query changes.
- Building a graph database before knowing the queries. Two filters on a table answer every
  question above; the graph is a view.

## 7. Check yourself

<details><summary>1. A 10-K/A restates a figure but is filed before anyone acted on the original. Do you still need two rows?</summary>

Yes. Whether anyone acted is not known to the store; a backtest dated between the two filings
must see the original.
</details>

<details><summary>2. Which date goes on an alert fired by a newly known fact?</summary>

The fact's `recorded_at` (knowledge time). Lead time is measured from it to the market event.
</details>

## 8. What building it taught me

**1. Valid time is a choice per kind of fact.** A balance ("cash at 31 March") holds at one
date, so it is stored as the one-day interval `[period_end, period_end + 1 day)`. An instrument,
a commitment or an event holds from the filing's period date with an open end, until a later fact
supersedes it. A commitment's deadline is its `valid_to`. Section 3's two filters did not change;
only how each fact fills `valid_from` and `valid_to`.

**2. Knowledge time needs the conservative reading of the source.** The EDGAR filing index
gives an acceptance time with a "Z" suffix that is in fact Eastern time. Taking the end of the
filing day (as for the XBRL facts, ADR-0003) costs at most a day and can never be early.

**3. The fact id decides what counts as "the same fact".** Hashing (subject, predicate, object,
value, valid_from, document, position) keeps two different statements apart; the price is that
one statement found in two sections of a filing gets two ids. That is left to entity resolution
rather than hidden in the id.

**4. Entity resolution belongs in a view, not in the store.** Merging by (issuer, metric,
period) and by (issuer, coupon, maturity year) took 4,143 facts to 2,923 entities. Because the
store is append-only, a wrong merge rule is fixed by changing the rule and recomputing; nothing
extracted is lost. An instrument with no stated coupon or maturity is left unmerged: a wrong
merge hides a bond, a missed merge only double-counts it.

**5. A query known at t is only as good as what was extracted for t.** In the replay, a premise
needs every metric it names for one recent period. The point-in-time filter worked (no fact or
alert dated after the event), but the premises could be evaluated at under a third of
checkpoints, for the event issuer at 1 of 13. Bitemporal correctness says nothing about
coverage; both have to be measured.

## 9. Revision log

| Version | Date | Change |
|---|---|---|
| 0.1 | 20261120 | First version, written before building p4 |
| 0.2 | 20261120 | Section 8 from the store and the extraction pilot |
| 0.3 | 20261120 | Section 8 points 4 and 5: entity resolution as a view; coverage of known-at queries in the replay |

## References

- Snodgrass, R. T. (1999). *Developing Time-Oriented Database Applications in SQL*. Morgan Kaufmann.
