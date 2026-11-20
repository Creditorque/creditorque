# 0017 — p4 thesis v2: undated periodic-report events are not falsifiers (pre-registered)

Status: accepted    Date: 20261120T1130

## Context
The quant review of p4 (journal 20261120T1050) found a dating error in the falsifier rule of
ADR-0015. `extract.items_to_facts` dates an event at the document's report date when the text
states no date. For an 8-K that is the "date of report", the date of the earliest event
reported, so the fallback is a reasonable date. For a 10-Q or 10-K the report date is the period
end. An old amendment retold without a date in each quarterly report gets a new period-end date
every quarter. It passes the 200-day staleness filter and fires again, because the event entity
is keyed by (issuer, type, date). Of the 1,291 extracted events, 134 come from a 10-Q or 10-K
with no stated date (76 and 58); 12 from 8-Ks. No extracted date is month-only: each is a full
date or missing.

ADR-0015's rules may not be changed after its result. A corrected rule is a new trial.

**What is already known.** This trial is not blind. The reviewer counted the effect while
reviewing: 9 of the 30 falsifier alerts that came from 10-Q/10-K filings rest on such undated
events, and without them E3 moves from 22 to 21 of 28, still failing. Design 05 §7.1 asked that
a v2 thesis be written "before anyone looks at which events would fire"; for this one rule that
condition cannot be met. v2 is therefore a **correction** of a known error, logged as a trial so
the count stays honest, not new evidence that the alerts work or fail.

## Options
1. Leave ADR-0015's result as the final word and record the error as a limitation. Honest, but
   the committed result keeps a known mechanical error.
2. Drop undated events from 10-Qs and 10-Ks as falsifiers; keep everything else in ADR-0015
   unchanged. One rule, no free parameter.
3. Date undated periodic-report events at the filing's availability time. The event would then
   fire once, but as news on the day an old event is retold; the filing gives no evidence of
   when it happened.
4. A full v2 thesis now: also directed falsifiers (relief from a breach vs routine extension), a
   staleness limit on commitments. More useful, but it would be written by someone who has seen
   which issuers fire, and would mix a correction with new design choices.

## Decision
Option 2, as `p4_knowledge_layer/theses/standard_v2.toml`: ADR-0015's thesis copied unchanged
plus `require_stated_date_in = ["10-Q", "10-K"]`. A falsifier event from a 10-Q or 10-K counts
only if its date is stated in the text (`date_stated`). Whether a date was stated is not kept in
the fact store; `replay.date_provenance` takes it from the extracted items
(`data/p4/full_items.parquet`), joined on the source span (document, offsets, predicate), which
is unique for every event item (checked; all 1,291 event facts match).

Also, from the same review:
- **Inputs hash.** The trial registers `inputs_sha256`, a hash of the fact ids, each event's
  form and `date_stated`, the thesis file, the alert parameters and the event. Completion
  refuses a run whose inputs differ from those registered.
- **Tests** for the 200-day filter, the undated-event fallback (fires under v1, not v2), the
  point-in-time prefix property (alerts up to t1 equal the alerts up to a later t2 cut at t1)
  and the provenance join.

Trial `p4-replay-standard-v2-unmasked`, family `p4_replay` (its third trial), step
`--step replay_v2`, report `reports/p4/replay_v2/`. No LLM call: the facts are those already
extracted.

**Expectations: ADR-0015's E1–E4, restated word for word** (reported whatever the outcome):
- E1: the event issuer has at least one relevant alert, the first at least 90 days before the
  event.
- E2: the control issuer has fewer relevant alerts than the event issuer.
- E3: fewer than half (at most 13) of the other 28 issuers have any relevant alert.
- E4: contradictions are common (at least one issuer in three has one), because extraction
  errors and different definitions (cash with or without restricted cash) both produce them.

Expected from the review's count: E3 fails (about 21 of 28); E1, E2, E4 as in ADR-0015 unless
the event issuer's own alerts were among the undated ones.

## Consequences
- The replay's verdict will stand on a rule without the known dating error. If E3 still fails,
  the failure belongs to the thesis (undirected falsifiers that fire on most issuers), not to
  the dating.
- Undated amendments in periodic reports are lost as signals, including real new ones whose
  date the filing omits; the count of such events is reported.
- Directed falsifiers and a staleness limit on commitments remain for a v3 thesis, to be written
  as a new ADR before its effect is counted.
- Wrong if: undated periodic-report events turn out to be mostly new events (sampled quotes
  describe events in the reporting quarter); then dating at the period end was closer to right
  and option 3 or a quarter-level date should replace this rule.
