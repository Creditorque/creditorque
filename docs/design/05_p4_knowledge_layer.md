# Design 05 — `p4_knowledge_layer`: bitemporal facts, theses and alerts

Status: v0.10 (20261120T1226): stronger-masking probe had no power (positive control named the issuer in 0 of 13 excerpts); trial abandoned before relabelling and the single-event thesis thread stopped at v3 (§7.5, [ADR-0020](../decisions/0020-p4-stop-thesis-thread-at-v3.md)). v0.9 (20261120T1202): stronger-masking check of v3 pre-registered: rare capitalised words masked, probe ladder first, all 98 amendments relabelled ([ADR-0019](../decisions/0019-p4-v3-stronger-masking-check.md)); not run yet. v0.8 (20261120T1148): thesis v3 run, E1–E4 met, a conditional pass resting on one amendment of the event issuer; a stronger-masking check is required before it counts (§7.4). v0.7 (20261120T1126): thesis v3 pre-registered, covenant amendments directed by one LLM call per item on a masked excerpt (§6, [ADR-0018](../decisions/0018-p4-thesis-v3-directed-amendments.md)); not run yet. v0.6 (20261120T1135): thesis v2 run, one rule changed (undated events in a 10-Q or 10-K are not falsifiers); E3 still fails, 21 of 28 (§6, §7.3, [ADR-0017](../decisions/0017-p4-thesis-v2-falsifier-dating.md)). v0.5 (20261120T1035): masked replay done, masking did not hide the issuers (§7.2, [ADR-0016](../decisions/0016-p4-masked-replay.md)). v0.4.1 (20261120T1005): pilot-issuer confound checked, not found (§7.1). v0.4 (20261120T1000): entity resolution, standard thesis, alert rules and the unmasked replay done (§7.1, [ADR-0015](../decisions/0015-p4-standard-thesis-and-alert-rules.md)). v0.3 (20261120T0830): D2 and the replay rule decided in [ADR-0013](../decisions/0013-p4-issuers-and-replay-rule.md); extraction pilot done (§5.1). Earlier: draft v0.2 (20261119T2122), self-critique rounds 1–3 ([reviews](reviews/README.md)) · Depends on: `common`, `p2` (replay evaluation) · Feeds: p3, p5

## In plain words

**What it does:** for about 30 companies, an LLM reads their filings and extracts facts: debt
amounts and maturities, leverage, and promises management made (for example "net leverage below
3× by year-end"). Every fact keeps the exact quote it came from and two dates: when it was true and
when it could have been known. An analyst writes an investment thesis as checkable conditions
("this works only while leverage stays under 4×"); when a new filing breaks a condition, or a
promise is missed, the system raises an alert with the evidence. A replay of a real past event
shows the alert would have fired in time using only what was known then.

**Why:** much of credit analysis is reading documents and tracking whether the story still holds.
Doing that with an LLM is trustworthy only if every fact is sourced and time-stamped, because a
model "remembers" what happened later. This module shows an LLM used carefully and auditably.

## 1. Purpose

Turn issuer filings into structured, sourced, time-stamped facts; let an analyst state an
investment thesis as explicit premises over those facts; and raise an alert, with evidence,
when a new filing weakens a premise. Every fact answers two questions: when was it true, and
when could we have known it.

## 2. Scope

| Minimum | Stretch |
|---|---|
| 30 issuers in two leverage-heavy sectors (decision D2) | 50 issuers |
| Extraction from 10-K, 10-Q and 8-K, each fact with a verified quote | Earnings-call transcripts |
| Bitemporal fact store | Interactive graph view on the site |
| Thesis objects with premises and falsifiers | Macro theme linkage (several themes) |
| Alert rules: premise breach, commitment missed, contradiction | Peer contagion alerts |
| One historical replay of a real past event | Point-in-time replay of several events |
| Extraction accuracy table on an agent-labelled sample (ADR-0014) | |

**Non-goals:** a graph database server, real-time ingestion, sentiment scores without a source quote.

## 3. Ontology

| Entity | Key attributes |
|---|---|
| `Issuer` | `issuer_id` (CIK), name, sector |
| `DebtInstrument` | issuer, description, coupon, maturity, amount, secured / unsecured, call terms (if stated) |
| `Metric` | issuer, name (net leverage, liquidity, capex, …), value, unit, period |
| `Commitment` | issuer, statement (e.g. leverage target), target value, deadline, source |
| `Event` | issuer, type (refinancing, downgrade, covenant amendment, asset sale, M&A, default), date |
| `MacroTheme` | name (e.g. "rates higher for longer"), exposure rule |
| `Thesis` | issuer, direction, premises[], falsifiers[], owner, created_at |
| `Premise` | thesis, testable condition over facts (e.g. `net_leverage <= 4.0` by FY end), status |


```mermaid
erDiagram
    ISSUER ||--o{ DEBT_INSTRUMENT : issues
    ISSUER ||--o{ METRIC : reports
    ISSUER ||--o{ COMMITMENT : commits_to
    EVENT }o--|| ISSUER : affects
    ISSUER }o--o{ MACRO_THEME : exposed_to
    ISSUER ||--o{ THESIS : "subject of"
    THESIS ||--|{ PREMISE : has
    METRIC }o--o{ PREMISE : "supports / contradicts"
    EVENT }o--o{ PREMISE : "supports / contradicts"
```

Relations: `issues`, `reports`, `commits_to`, `affects`, `supports`, `contradicts`, `exposed_to`.

## 4. Bitemporal fact store

One table, `data/p4/facts.parquet`; rows are never updated in place.

| Column | Meaning |
|---|---|
| `fact_id` | First 16 hex characters of sha256 of (subject, predicate, object, value, valid_from, doc_id, char_start). Value and position are included so that two different statements in one filing never share an id; the same statement found twice in one filing (two sections) does get two ids, and entity resolution merges them |
| `subject`, `predicate`, `object` | Triple; `object` is a value or another entity id |
| `value`, `unit` | Numeric facts |
| `valid_from`, `valid_to` | When the fact holds in the world (valid time); `valid_to` null = open |
| `recorded_at` | When it became knowable = `available_at` of the source document (knowledge time) |
| `doc_id`, `char_start`, `char_end`, `quote` | Source span; `quote` ≤ 25 words, verified |
| `extractor`, `template_version`, `call_id` | Provenance of the extraction |
| `supersedes` | `fact_id` of the fact this one corrects, if any |

**Queries.** `facts_known_at(t)`: rows with `recorded_at <= t`, minus rows superseded by a fact
also known at `t`. `facts_true_at(v, known_at=t)`: of those, rows with
`valid_from <= v < valid_to`. A restatement adds a row with a later `recorded_at` and
`supersedes`; querying at an earlier `t` still returns the original fact.


Example: a leverage figure restated in a later filing.

```mermaid
timeline
    title Knowledge time of one fact (valid time FY2023)
    2024-02-20 : 10-K accepted : fact A recorded : net leverage FY2023 = 3.8x
    2024-08-05 : 10-K/A accepted : fact B recorded : FY2023 restated to 4.3x : supersedes A
```

| Query | Valid time asked | Known at | Returns |
|---|---|---|---|
| What was FY2023 leverage? | FY2023 | 2024-06-01 | A: 3.8x |
| What was FY2023 leverage? | FY2023 | 2024-09-01 | B: 4.3x |

Both facts have the same valid time (fiscal year 2023); they differ in knowledge time
(`recorded_at`). A backtest at June 2024 must see 3.8x.

The graph used by alerts and the site is built in memory (dictionary of adjacency lists, or
`networkx` if added) from `facts_known_at(t)`; it is a view, not a second store.

## 5. Extraction pipeline

```mermaid
flowchart TD
    D["Filings known at t<br/>(10-K, 10-Q, 8-K)"] --> SP["Section split"]
    SP --> EX["LLM extraction<br/>(schema per task)"]
    EX --> QV{"Quote found<br/>in text?"}
    QV -->|no| DR["Drop + count"]
    QV -->|yes| ER["Entity resolution"]
    ER --> FS[("Bitemporal<br/>fact store")]
    FS --> TH["Evaluate thesis premises"]
    TH --> AL["Alerts with evidence"]
```

1. **Select documents** per issuer from the EDGAR filing index: every 10-K, 10-Q and
   credit-relevant 8-K accepted in the 24 months before the replay date (`run.py`). An 8-K is
   credit-relevant if it reports item 1.01, 1.02, 1.03, 2.03, 2.04, 2.06, 3.01, 3.03, 4.02 or
   8.01; results (2.02) and Reg FD (7.01) 8-Ks are left out because their item text only points
   to a press release. An 8-K's Exhibit 99.1 is appended to its text, as Exhibit 13 is for a 10-K.
   Amended forms (10-K/A, 10-Q/A) are left out in v0.
2. **Section split:** MD&A "Liquidity and Capital Resources" and the debt note (10-K); the
   liquidity part of Part I Item 2 (10-Q); an 8-K is one section (`8k_items`, at least 300
   characters). Rule-based on headings (`sections.py`).
   A 10-K that incorporates MD&A and the financial statements from an Exhibit 13 has that
   exhibit's text appended. Risk factors are left out in v0 (§5.1).
3. **Extract** with `common.llm.call` per section, task-specific schemas: metrics, debt instruments,
   commitments, events. Each item must include a `quote`.
4. **Verify quotes** against the section text; unverified items are dropped and counted.
5. **Resolve entities** (`resolve.py`), a view over the store, never a rewrite of it: metric by
   (issuer, metric, period), the latest recorded value wins and values more than 5 % apart are a
   contradiction; instrument by (issuer, coupon, maturity year) only when both are stated;
   commitment by (issuer, metric, target, deadline); event by (issuer, type, date). Result on
   the 4,143 facts: 2,923 entities (§7.1).
6. **Write facts** with `recorded_at` = document acceptance time.

**LLM budget.** One combined schema per section (metrics, instruments, commitments and events
in a single call) rather than one call per task. Window: the 24 months before the replay date or
the latest filing. Per issuer that is about 2 10-Ks, 6 10-Qs and 10 8-Ks; with 3, 2 and 1 sections
respectively that is about 28 calls, so about 840 calls for 30 issuers. At an assumed 20 seconds
per call and 4 calls in parallel, about 70 minutes. The 5-issuer pilot measures the real latency
and the budget is re-estimated before scaling.

Rollout: 5 issuers first, inspect, fix templates (bumping `template_version`), then the rest in
batches of 10. All calls cached, so a template fix re-runs only the affected task.

### 5.1 Pilot result (20261120, [report](../../reports/p4/pilot/summary.md))

Five issuers (ADR-0013), latest 10-K and 10-Q known at 2019-06-30, model Sonnet via `claude -p`.

| Template | Sections found | Calls | Items | Quote not found | Errors found on inspection |
|---|---|---|---|---|---|
| v1 | 12 / 15 | 12 | 115 | 1 | 4 of 114 kept: a 9-month amount as "next 12 months", operating cash flow as free cash flow, a midpoint computed from a range, a dividend payment typed as a change |
| v2 | 14 / 15 (Exhibit 13 added) | 14 | 142 | 0 | the new month-end date rule overwrote 3 exact dates; 1 amount ambiguous (drawn vs outstanding); 3 quotes without the number |
| v3 | 14 / 15 | 14 | 136 | 0 | 2 values not inside their quote (facility sizes inferred from "fully available"; flagged by `value_in_quote`, kept); every exact event date matches; 1 event type wrong in a skim |

Measured cost: median 5.8 s per call; 14 calls in 24 s wall time with 4 in parallel; $0.036 per
call at list price. The §5 budget (840 calls) is therefore about 25 minutes and $30, not 70
minutes. The inspection was done by the assistant while tuning, on the same items, so it is a
training-set check and is not reported as accuracy (L09 §6); precision is measured at scale on
issuers the templates were not tuned on, by independent labels (§8; agent-labelled, ADR-0014).

The table is the tuning history. The pilot report now shows a rerun with the fallback
headings of §5.2: 15 / 15 sections, 143 items, 0 quotes not found, 2 values flagged.

Risk factors were dropped from v0: they are long, mostly generic, and the commitments and debt
facts the alerts need are in MD&A and the debt note.

### 5.2 Extraction at scale (20261120, [report](../../reports/p4/full/summary.md))

All 30 issuers, template v3 unchanged, documents accepted in the 24 months before the replay date
(the event under the ADR-0013 rule is an 8-K Item 1.03 filed 2020-04-15; §7).

| Measure | Value |
|---|---|
| Documents (10-K / 10-Q / 8-K) | 56 / 171 / 385 |
| Sections found / looked for (10-K, 10-Q, 8-K) | 104 / 112, 159 / 171, 385 / 385 |
| LLM calls, failed | 648, 0 |
| Wall time, cost at list price | about 15 minutes (864 s for the first 627 calls, 47 s for the 21 added), $31.39 |
| Items returned, quote not found (dropped) | 4,224, 81 (1.9 %) |
| Items kept, value not in quote (flagged) | 4,143, 71 (1.7 %) |
| Kept by kind | 1,636 debt instruments, 1,291 events, 984 metrics, 232 commitments |
| Sections cut at the 60,000-character cap | 28 (21 of them 8-Ks with long press releases) |

Two fixes during the run, neither to the template: (1) `value_in_quote` did not accept amounts
written in whole dollars ("$750,000,000" for 750) and flagged 259 items; after the fix 60, then
71 with the added sections. (2) Five issuers' 10-Qs had no "Liquidity and Capital Resources"
heading; a fallback heading list, tried only when the standard heading is absent, found 19 more
10-Q and 2 more 10-K sections, including all of the control issuer's 10-Qs. Two issuers' 10-Qs
are still missed. The quote failure rate (1.9 %) is higher than in the pilot (0 of 136) and
is the first rate measured outside the tuning set; precision still needs the labelled sample (§8).

## 6. Theses and alerts

A thesis is a small TOML file under `p4_knowledge_layer/theses/` (TOML: the standard library
reads it). A premise test is one comparison between sums of metric names and numbers, parsed
with `ast` so a thesis file cannot run code. In v0 one **standard thesis** applies to every
issuer ([ADR-0015](../decisions/0015-p4-standard-thesis-and-alert-rules.md)): no person writes
theses here, and one written for the event issuer by an agent that may know the outcome could not
be shown free of hindsight.

```toml
name = "standard"
direction = "positive"
max_age_days = 200

[[premises]]
id = "liquidity_covers_maturities"
test = "cash + revolver_availability >= debt_maturing_next_12m"

[[premises]]
id = "leverage_ceiling"
test = "net_leverage <= 6.0"

[falsifiers]
events = ["default_or_bankruptcy", "covenant_amendment"]
```

A premise is evaluated on the latest period at which every metric it names is known and that is
at most `max_age_days` old; figures from different periods are never mixed, and with no such
period the premise is unknown and does not alert.

Alert rules run each time a new document's facts are written:

| Rule | Fires when | Evidence attached |
|---|---|---|
| Premise breach | A premise evaluates false where at the previous checkpoint it was true or unknown | The fact(s) and quotes |
| Falsifier | A falsifier event is first recorded, dated at most `max_age_days` before the checkpoint (an old event recounted in a filing is not news); thesis v2: an event from a 10-Q or 10-K also needs a date stated in the text (ADR-0017); thesis v3: a covenant amendment also needs the direction label `distress` (ADR-0018) | The event fact and quote |
| Commitment at risk | A commitment's deadline is within 2 quarters and the latest metric is off target by > 10 % | Commitment quote, latest metric quote |
| Contradiction | Two facts for one metric entity (issuer, metric, period) known at the same time disagree by more than 5 % (categorical contradictions: not built in v0) | Both quotes |
| Theme exposure (stretch) | A macro theme rule (e.g. "maturities > 25 % of debt in 24 months and floating share > 30 %") newly matches an issuer | The matching facts |
| Peer contagion (stretch) | An event at one issuer and a peer shares the exposure that drove it | Event and peer facts |

Each alert records `fired_at` = the checkpoint at which it fired, which is the `recorded_at` of the newest triggering fact, so its timeliness can be
measured against the market event. Contradiction is a data-quality alert: it does not count as
a credit warning in the replay. The rules run at each **checkpoint**, the `available_at` of each
of an issuer's documents, on the facts known then (`alerts.py`).

## 7. Historical replay (acceptance demo)

The event is chosen by a rule written down before any replay runs, not by browsing for a case
where the system looks good. The rule ([ADR-0013](../decisions/0013-p4-issuers-and-replay-rule.md)):
the earliest 8-K reporting Item 1.03 (bankruptcy or receivership) filed by one of the 30 issuers
between 2019-07-01 and 2021-06-30. Item 1.03 was chosen because it is mechanical and checkable
from the filing index; it excludes distressed exchanges and missed targets that never reached
bankruptcy. The **control issuer** is the same-sector issuer with no Item 1.03 8-K in the window
whose 2019-06 universe rank is nearest (ties: the larger issuer); it is replayed the same way and
its alerts are the false-alarm baseline. If no issuer qualifies, the replay reports "no event
under the rule"; the rule is not widened after looking. Without the control, an alert stream that fires on
everything would look prescient. Replay:
for each filing date in the 24 months before the event, run extraction and alerts on documents
known at that date only. Output: a timeline of alerts with dates and quotes, and the lead time
between the first relevant alert and the event.

Caveat stated on the page: the LLM may know the outcome. The replay is repeated with issuer
names, tickers and dates masked in the inputs, and both timelines are shown.
The masking rule (names, tickers, subsidiary abbreviations; years shifted +12), the
identification probe and expectations M1–M4 are pre-registered in
[ADR-0016](../decisions/0016-p4-masked-replay.md); only the event and control issuers are
re-extracted masked (`--step masked`).

### 7.1 Replay result, names not masked (20261120, [report](../../reports/p4/replay/summary.md))

Thesis, rules and expectations E1–E4 were committed (1ed3bfe) before any alert was computed;
the code implementing them (`resolve.py`, `theses.py`, `alerts.py`, `replay.py`) was committed
with the result, so only the rules, not implementation details, are provably earlier. No LLM
call: the replay reads the facts of the full extraction, which used only documents available
before the event. Names were not masked. Ledger: trial `p4-replay-standard-unmasked`, family
`p4_replay` (p2's DSR and PBO need a return series and do not apply to one event; the ledger
keeps the trial count).

| Measure | Event issuer | Control | Other 28 issuers |
|---|---|---|---|
| Premise breach | 0 | 0 | 1 (1 issuer) |
| Falsifier | 4 (3 distinct amendments) | 0 | 63 (21 issuers; 60 covenant amendments, 3 defaults) |
| Commitment at risk | 0 | 0 | 1 (1 issuer) |
| Contradiction (data quality) | 0 | 1 | 20 |
| First relevant alert, days before event | 712 | none | — |

| Expectation (ADR-0015) | Met |
|---|---|
| E1 event issuer alerted, first at least 90 days before | yes |
| E2 control has fewer relevant alerts | yes |
| E3 at most 13 of the other 28 alerted | **no: 22 of 28** |
| E4 contradictions at one issuer in three or more | yes |

**Reading.** ADR-0015 set E3 as the test of whether the alerts carry information, and it fails
by a wide margin: 22 of 28 other issuers also alert. The cause is the falsifier rule: 21 of the
22 alert only through `covenant_amendment`, an event extracted without direction (relief from a
breach and a routine extension look the same), the flaw for which rating actions were left out.
The 22nd alerts only through a commitment read wrongly ("no debt at closing" of a different
entity taken as a debt target of 0). The 3 default alerts are at an issuer that did go bankrupt
inside the window, before the event window: not false alarms.

E1 and E2 carry little on top of that. All event-issuer alerts are covenant amendments (3
distinct: one January 2018 amendment was dated the 31st by one filing and the 25th by another,
and resolution keys events on the exact date), and the 2019 one is a revolver maturity
extension, neutral or positive for credit. The 712 days is the first checkpoint in the 24-month
window and the amendment predates the window, so the lead time is censored by the window and
says nothing about timing. With 22 of 28 peers alerting, a control with no alert happens about
one time in five by chance. The event issuer is one of the five pilot issuers the template was
tuned on; the control is not, and the control has no covenant-amendment facts at all.

Confound check (`--step confound`, [report](../../reports/p4/confound/summary.md), no LLM call):
was the control's silence an extraction miss? Three answers, all no. (1) None of the event
issuer's 4 alerts comes from the documents the template was tuned on. (2) Pilot issuers do not
yield more: median 6.1 facts per document against 8.4 for the other 25. (3) A keyword recall
proxy (sentences in the extracted sections that mention an amendment or waiver of a credit
agreement, facility, indenture or covenant) finds 6 distinct such sentences at the control and
none states a date from which an amendment could fire in the window; read by hand, they all
retell one 2017 amendment that is older than the window. The event issuer has 20 dated in-window
sentences. So no dated in-window amendment was found in the control's extracted sections, and
the confound does not explain E2 as far as this proxy can see. It cannot show a true negative:
it reads only the sections the splitter found (the control's 10-Qs matched only through fallback
headings), and it recognises only "Month D, YYYY" dates, not "in March 2019" or "the 2019
Amendment" (quant review 20261120T1050). The proxy also shows misses elsewhere (one non-pilot peer: 15
dated in-window sentences, 1 fact), which lowers peers' alert counts, so if anything it makes
E3 look better than it is.

The premises, which could carry a signal, were never tested: they could be evaluated at 28 %
(liquidity) and 18 % (leverage) of checkpoints, for the event issuer at 1 and 0 of 13, because
the metrics a premise needs are rarely extracted for one common period (net leverage is stated by
6 issuers). The thresholds are therefore untested, not cleared. E4 passes exactly at its
boundary (10 of 30).

Verdict: the machinery works (sourced facts, point in time, rules, base rate); this thesis on
these facts does not separate the event issuer from its peers. Rules stay as registered; a v2
thesis (directed falsifiers, event dates resolved by month, a staleness limit on commitments) is
a new ADR and a new trial, written before anyone looks at which events would fire.

### 7.2 Masked replay (20261120, [report](../../reports/p4/replay_masked/summary.md))

The event and control issuers' 35 window documents were re-extracted (39 calls, 0 failed,
$2.90 at list price including the probe) with name words, tickers and subsidiary abbreviations
replaced and every year shifted +12, then replayed with the other 28 issuers' facts unchanged
(ADR-0016, pre-registered in 92e9af8; ledger trial `p4-replay-standard-masked`).

| | Relevant alerts | First, days before event |
|---|---|---|
| Event, unmasked → masked | 4 → 5 | 712 → 712 |
| Control, unmasked → masked | 0 → 0 | — |

M1, M2 and M3 pass: the same covenant amendments, on the same dates, fire under masking (a
fifth alert is the March 2019 amendment dated the 15th by one section and month-end by another,
the same dating noise as in §7.1). M4 fails: given the longest masked section, the probe named
both issuers with high confidence, and for the control also the real year. The text still
carries people's names, the address, products and acquisitions. As registered, a pass of M1–M3
with M4 failing is not evidence against memory: the model could still tell whom it was reading.

What the run does show: the dates came back identical after the +12 shift and back, so the
extracted events follow the text's dates, and every fact still has its quote verified in the
masked text, so every fact rests on a real text span. That bounds memory less than it seems:
an event's type and date are labels the model assigns and are not checked against the quote,
so a model that knows the issuer could still type a routine extension as a covenant amendment
or move a date into the window (quant review 20261120T1050). A
stronger test needs stronger masking (people, address, products, counterparties), with the
probe run first and masking extended until the probe fails, before any extraction call.

### 7.3 Thesis v2 replay (ADR-0017, 20261120T1135, [report](../../reports/p4/replay_v2/summary.md))

One rule differs from §7.1: an event extracted from a 10-Q or 10-K without a stated date is
not a falsifier, because its fallback date is the period end and a retold old event would fire
again each quarter. The fact store does not keep whether a date was stated; the replay takes
it from the extracted items, joined on the source span. E1–E4 are ADR-0015's, unchanged. The
trial is a correction, not a blind test: the quant review had already counted the effect
(E3 about 21 of 28).

Result: as previewed. E1, E2, E4 met; E3 failed, 21 of 28 other issuers alert (was 22). Falsifier
alerts fall from 67 to 59 across all issuers (the review had counted 9 alerts from 10-Q/10-K
filings; v2 removes 8); the event issuer keeps its 4 falsifier alerts, the first 712 days before
the event, and the control stays at zero. 20 of 28 peers still have a falsifier alert, and 53 of
the peers' 55 falsifier alerts are covenant amendments (2 default or bankruptcy, at 1 issuer):
the failure belongs to the undirected amendment falsifier, not to its dating. Trial
`p4-replay-standard-v2-unmasked`, inputs hash recorded at registration and completion.

### 7.4 Thesis v3 replay, directed amendments (ADR-0018, 20261120T1148, [report](../../reports/p4/replay_v3/summary.md))

One rule differs from §7.3: a covenant amendment is a falsifier only with the direction label
`distress`. Labels: 98 items, one call each (20 in the pilot, 78 after it), prompt version 1,
unchanged after the pilot review (no pilot label was wrong against the definitions; 3 of 20
were `unclear`). All labels: routine 81, unclear 12, distress 5, no failed call.

| Role, items (issuers) | distress | routine | unclear |
|---|---|---|---|
| event issuer, 13 (1) | 2 | 8 | 3 |
| control issuer, 0 | — | — | — |
| other issuers, 85 (22 of 28) | 3 (3) | 73 (22) | 9 (5) |

Result: E1–E4 met. The event issuer has 1 relevant alert, 712 days before the event; the control
has none; 6 of 28 other issuers have a relevant alert (v2: 21): 4 with a falsifier (3 directed
amendments, 1 default or bankruptcy), 1 premise breach, 1 commitment at risk. Sensitivity
(pre-registered, not the verdict): with `unclear` counted as distress, 9 of 28. Trial
`p4-replay-standard-v3-directed`, inputs hash 0fee3cf74df3… at registration and completion; the
ledger records `passed`, which ADR-0018 reads as "separates, pending a look-ahead check".

What the pass rests on (checked against the labels, counts only in the report):
- **One amendment.** The event issuer's 2 `distress` items are one amendment (dated about two
  years before the event) retold in 5 filings. Its 5 labels are distress 2, unclear 2,
  routine 1: the same change read from 5 excerpts gets 3 different labels. Against the
  definitions `distress` is right (a leverage test replaced by a test over secured debt only is
  made easier, and one excerpt also says the maximum ratio was raised earlier); the `routine`
  label missed the "made easier" clause. E1 holds because the first retelling was labelled
  `distress`; had it been the other way round, the first alert would come later or not at all.
- **Lead time.** The alert fires 712 days before the event, from a change made two years
  earlier. E1 asks only for at least 90 days; an alert that early is weak as a warning.
- **Peers.** Of the 3 peer `distress` labels, 2 are covenant relief granted in the three
  months before the event date; 1 eases a leverage ratio to allow an acquisition, which the
  definitions call distress (any eased test is distress) though the excerpt names the purpose.
- **Memory.** The model chose the labels; masked excerpts still carry lender, counterparty and
  subsidiary names (ADR-0016's known limit). Per ADR-0018 the pass counts only after a
  stronger-masking trial shows the event issuer's labels do not depend on recognising it.

### 7.5 Stronger-masking check of v3 (ADR-0019, 20261120T1226): no power, stopped

| Probe on the event issuer's 13 excerpts | Named | Named, high confidence | Real year guessed |
|---|---|---|---|
| ADR-0018 masking (positive control) | 0 | 0 | 0 |
| Strong masking, level 1 | 0 | 0 | 0 |

26 calls. Level 1 passes, so S1 holds as written, but the positive control fails: at about 800
to 1,000 characters the probe cannot name the issuer even with lender and subsidiary names left
in, so a pass shows nothing about recognition. Trial `p4-replay-standard-v3-strongmask` is
registered and abandoned before any relabelling ([ADR-0020](../decisions/0020-p4-stop-thesis-thread-at-v3.md)).
v3 stands as "separates this one event, look-ahead not ruled out".
Learned: a probe's positive control has to pass before its treatment result means anything, and
whether a label comes from memory cannot be settled on one event; only more events can.

## 8. Evaluation

- **Extraction accuracy:** 30 extracted items per type from the 25 non-pilot issuers, labelled
  by two independent LLM agents from a written guide ([ADR-0014](../decisions/0014-p4-precision-labelled-by-agents.md);
  no person labels in this prototype): precision (value, unit, period and type correct and
  supported by the quote) with a Wilson interval, the labellers' agreement, and the quote
  verification rate. Reported as a table with sample sizes, marked agent-labelled.
  Result (20261120, [report](../../reports/p4/precision/summary.md)): agreement 90 % of rows;
  on the 98 agreed rows precision 0.939 (Wilson 0.873 to 0.972); by kind 1.00 commitments
  (n 23), 0.905 debt instruments (n 21), 0.92 events (n 25), 0.931 metrics (n 29). 22 rows
  unclear; counting them all wrong gives a floor of 0.767. Errors seen: a facility the issuer
  lends to another group typed as its own debt, net debt to capitalisation named net leverage,
  `secured` set without support, a value from outside the quote, a computed sum, a wrong event
  type.
- **Alert usefulness (replay):** lead time and the count of alerts that a reader would judge
  irrelevant (false alarms) in the replay window, stated as a count, not a rate, given the sample.

## 9. Components and API

```
p4_knowledge_layer/
  issuers.py     the 30 issuers, pilot five, replay event and control (ADR-0013)
  prompts/       versioned templates and JSON Schemas (section_facts v3)
  sections.py    filing HTML to text, section splitter
  extract.py     per-section extraction via common.llm, quote verification, entity resolution
  store.py       append_facts, facts_known_at, facts_true_at
  resolve.py     entity resolution as a view over the fact store
  theses/        thesis files (standard.toml, ADR-0015)
  theses.py      load theses, parse premise tests, evaluate premises at a checkpoint
  alerts.py      alert rules -> alerts table, per issuer and checkpoint
  replay.py      point-in-time replay of the event, control and base rate
  mask.py        masked inputs: issuer names, tickers, abbreviations, year shift (ADR-0016)
  direction.py   direction labels of covenant amendments on masked excerpts (ADR-0018)
  strongmask.py  stronger masking of those excerpts: rare capitalised words, ladder (ADR-0019)
  confound.py    pilot-issuer confound check (yield, covenant-amendment recall proxy)
  precision.py   labelling sample and precision table (ADR-0014)
  export.py      (not built) JSON for the site: issuer cards, fact timeline, alerts
  run.py         `uv run python -m p4_knowledge_layer.run`
```

Outputs consumed by other modules: `data/p4/facts.parquet` (p3 text features, p5 hypothesis
context) and `reports/p4/` (site).

## 10. Tests

- `facts_known_at`: a restated fact returns the old value before the restatement's `recorded_at`
  and the new value after.
- Quote verification: whitespace and line-break differences pass; a paraphrase fails.
- Premise evaluation on a fixture fact set; alert fires exactly once on the triggering document.
- Replay uses no document with acceptance time after the replay date (assertion inside `replay.py`).
- Point-in-time prefix property: the alerts up to t1 equal the alerts up to a later t2 cut at t1.
- Falsifier dating: an event older than `max_age_days` does not fire; an undated 10-Q event
  retold each quarter fires each quarter under thesis v1 and not under v2; the provenance join
  fails loudly on an event without a matching item.
- Directed amendments (ADR-0018): only a `distress` amendment fires, a default fires whatever its
  label; the label join fails loudly on an amendment without a label; the pilot never draws the
  event or control issuer; a direction excerpt keeps no issuer name and shifts years.
- Stronger masking (ADR-0019): a capitalised word is kept only if enough issuers use it; rare
  words become numbered names consistently, contacts are removed, the ladder adds amounts and
  then dates while ratios and percentages stay; labels from two files are compared per item.

## 11. Limitations

- Extraction precision is measured on a small sample labelled by two LLM agents, not by a person (ADR-0014); the interval is wide, the floor with unclear rows counted wrong is low, and both are reported.
- Rule-based section splitting fails on unusual filing layouts; those sections are skipped and counted.
- Theses are written by a person; the system tests them, it does not originate them (p5 does that,
  for quantitative hypotheses).
- The masked replay reduces, but does not eliminate, the model's knowledge of real outcomes.
- The standard thesis is crude and the same for every issuer; its premises can be evaluated at
  under a third of checkpoints because the metrics they need are rarely extracted for the same
  period (§7.1).
- Covenant amendments are extracted without direction (relief from a breach or a routine
  extension), so as a falsifier they fire on most issuers. Thesis v3 adds a direction label from
  a second LLM call (ADR-0018); the model chooses that label and may recognise the issuer, so a
  v3 pass needs a stronger-masking check before it counts (ADR-0019). That check's probe asks
  the model to name the company; a model that recognises the sector and era without naming the
  issuer passes it. On excerpts it named no issuer even at ADR-0018's masking, so it had no
  power and the check was stopped (§7.5, ADR-0020); look-ahead is not ruled out for v3.

## 12. Decisions

- D2 (sectors), the 30 issuers, the pilot five, the replay event rule and the control issuer:
  [ADR-0013](../decisions/0013-p4-issuers-and-replay-rule.md), written before any extraction ran.
- Thesis v2, falsifier dating, inputs hash: [ADR-0017](../decisions/0017-p4-thesis-v2-falsifier-dating.md).
- Thesis v3, directed covenant amendments: [ADR-0018](../decisions/0018-p4-thesis-v3-directed-amendments.md).
- Stronger-masking check of v3: [ADR-0019](../decisions/0019-p4-v3-stronger-masking-check.md).
- Stop the single-event thesis thread at v3: [ADR-0020](../decisions/0020-p4-stop-thesis-thread-at-v3.md).

## Why these choices

Each choice below is argued from what is fundamentally true about the problem, not from habit.
Where a number is a convention, the row says so and says what it trades off. "Revisit if" names
the evidence that would change the choice; a change goes in the journal and, for real
alternatives, a decision record.

| Choice | Reasoning from first principles | Revisit if |
|---|---|---|
| Two time axes (valid time and knowledge time) | "What was leverage in FY2023?" and "what did we know about it in June 2024?" are different questions whenever filings are restated. One time axis forces a choice between correct history and a correct backtest. | Never. |
| Facts are never updated, only superseded | An update destroys what was known before it; a superseding row keeps both, so any past query can be reproduced. | Never. |
| Every fact carries a verified quote of at most 25 words | An unsourced fact from an LLM cannot be checked. A quote makes every fact checkable by a person in seconds, and the short limit keeps quotation within fair use. | Never. |
| 30 issuers in two sectors | Depth over breadth: the demo needs a replay and a labelled accuracy table, and both need issuers whose filings a person can actually read. Two leverage-heavy sectors give the alerts something to fire on. Estimated at about 28 calls per issuer and 70 minutes; measured (§5.2) about 22 calls per issuer, about 15 minutes and $31 at list price, so the cost does not constrain the count. | Labelling or replay review takes more than a person can read for 30 issuers; or the cost per issuer grows several-fold. |
| One combined extraction call per section | Calls dominate cost and time. One schema covering metrics, instruments, commitments and events per section reads the text once instead of four times. | Accuracy of the combined schema is clearly worse than separate tasks in the pilot. |
| Pilot on 5 issuers before scaling | Template errors are systematic: they repeat on every issuer. Finding them on 5 costs a sixth of finding them on 30. | Never. |
| Contradiction threshold of 5 % | Figures are restated in different units and rounding (millions vs thousands, one decimal); small gaps are formatting. Above 5 % the difference is unlikely to be rounding. | The audit shows many false contradictions from unit handling. |
| A control issuer in the replay | An alert system that fires on everything would look prescient on the one company that later failed. The control's alert count is the false-alarm baseline the replay is judged against. | Never. |
| Replay event chosen by a written rule | Browsing for a case where the system looks good is selection bias with N unknown. A rule written first makes N = 1 true. | Never. |
| Sonnet for extraction, pinned in the cache key | Extraction is careful reading, not reasoning: a smaller model is several times cheaper and faster per call, and every item is checked against its quote anyway. The model name is part of the cache key, so a change of model is a new extraction, never a silent mix. | Labelled precision at scale (§8) is below 90 %. |
| Every number must appear in its quote | A quote proves text exists, not that the number came from it. Requiring the value inside the quote turns "the model computed or recalled this" into a mechanical check (v1 computed a midpoint). The check flags and counts; it does not drop, because an inferred value can be right (v3: 2 such). | Flagged items turn out mostly wrong in the labelled sample: then drop them. |
| 8-Ks filtered by item number | A credit picture changes through new debt, amended agreements, accelerations, impairments, delisting and bankruptcy, which have their own 8-K items; results and Reg FD 8-Ks repeat what the next 10-Q states and would roughly double the 8-K calls. 8.01 is kept because note offerings and tender offers are often filed under it. The item list is a judgement, fixed before extraction. | Replay alerts miss a fact that first appeared in a 2.02 or 7.01 press release. |
| 30 labelled items per kind | The interval width depends on the number labelled, not on the share of the population: at precision near 0.9, n = 30 gives about ±0.1, n = 120 about ±0.05. 30 per kind separates "mostly right" from "often wrong", which is what the alerts need to know; a convention-sized number, not an optimum. | A claim needs a tighter interval, e.g. comparing two template versions. |
| Two independent agent labellers, agreed rows scored | No person labels in this prototype (ADR-0014). One machine labeller has an unknown error rate; two that work independently expose each other's noise as disagreement. Scoring only agreed rows trades a smaller n for less label noise; the floor (unclear counted wrong) bounds what that trade hides. | A person's labels on a subset disagree with the agreed label on more than 10 % of rows. |
| Labellers on a different model from the extractor | A labeller from the same model shares the extractor's reading habits and would repeat its mistakes as "correct". A different model reduces, but does not remove, that correlation (same model family). | Labeller and extractor agree on items a person marks wrong. |
| Stop tuning the template after v3 | Each fix was found on the five pilot issuers; more rounds fit the prompt to those five filings. Accuracy is measured on the other 25. | A systematic error appears at scale; then v4, and the affected items are re-extracted. |
| One standard thesis for all 30 issuers | A thesis written for the event issuer by an agent that may know the outcome cannot be shown free of hindsight. The same thesis on every issuer turns the other 28 into a false-alarm base rate, which a single tailored thesis has no answer to. Costs realism: no sector or issuer premises. | A person writes theses, or a v2 thesis is pre-registered (new ADR). |
| Thesis and expectations committed before the replay | A commit hash before the first alert is the only evidence a reader can check that thresholds were not tuned on the result. | Never. |
| Premise on one period only, at most 200 days old | Cash from June and maturities from December describe no actual moment; a mixed sum can breach or pass by accident. 200 days = filing lag (up to 90) plus one missed quarter; a convention. Costs coverage (§7.1). | Coverage stays low after extraction fixes; then a documented carry-forward rule. |
| Falsifier events only if dated within 200 days | Filings recount old history; an amendment from three years ago is not news at this checkpoint. | Relevant events are found dated just outside the limit. |
| v2: periodic-report events need a stated date (ADR-0017) | A 10-Q or 10-K's report date is the period end, not the event's date; using it makes a retold event new each quarter. An 8-K's report date is the event date, so 8-Ks keep the fallback. Costs: real new events whose date the filing omits are lost. | Sampled undated quotes mostly describe events in the reporting quarter. |
| v3: covenant amendments labelled by direction with one LLM call each (ADR-0018) | A holder's thesis breaks on relief from lenders, not on an amendment as such; the reason for an amendment is in the surrounding sentences, which a 25-word quote or a keyword list often misses. 98 calls is small. Costs: the model chooses the label and may remember the issuer, so a pass is conditional on a masking check. | `unclear` is the majority label, or the pilot review finds the definitions themselves wrong. |
| v3 pilot drawn only from the 28 other issuers | A prompt revised after reading pilot labels is fitted to those items; keeping the event and control issuers out means no revision is fitted to the two issuers the verdict compares. | Never. |
| v3: `unclear` amendments do not fire | The thesis should break on evidence of distress; an amendment whose text gives no reason is not evidence. The opposite choice is reported as a sensitivity. | The sensitivity and the verdict disagree on E3; then the label quality, not the rule, decides. |
| ADR-0019: mask capitalised words used by fewer than 10 of the 30 issuers | A word identifies an issuer only if few issuers use it; counting issuers needs no list of who is who, and a lender common to many issuers is kept because it singles none out. 10 (a third) is a convention. | The probe names the issuer at every level of the ladder. |
| ADR-0019: probe first, on a fixed ladder; labels only after | Masking without measuring it proves nothing (ADR-0016); fixing the ladder in advance and letting only the probe pick the level means no masking choice is made on labels. | Never. |
| ADR-0019: relabel all 98, not just the event issuer's 13 | If stronger masking makes text harder to read, every issuer's `distress` labels fall; only the peers' change separates that from memory. | Never. |
| ADR-0020: stop after the probe, before relabelling | The positive control named none, so the probe cannot show recognition was removed; relabelling would answer a narrower question than registered, and one event cannot separate signal from recall at any masking. | More replay events exist, chosen by a rule written before replay. |
| Replay trial stores a hash of its inputs (ADR-0017) | A ledger entry is evidence only if the run it records can be tied to its inputs; without a hash, a rerun on changed facts or rules would complete the trial silently. | The ledger gains a general inputs check for all trials (then this one moves there). |
| Contradiction not a credit alert | A contradiction says two extracted values disagree, which is mostly extraction or definition noise; counting it as a warning would reward bad extraction. | Contradictions turn out to track real restatements. |
| Entity resolution as a view | A merge rule that is wrong must be fixable without losing what was extracted; a view over an append-only store is recomputed, a rewritten store is not. | Never. |
| Check the pilot confound with a keyword proxy, not by re-extracting or re-picking the control | Re-extracting the control with the same template returns the cached answer; re-picking it after seeing results is a choice made on the outcome. What matters is whether the control's zero is a miss, and that is visible in the text without an LLM call. | The proxy finds dated in-window amendment sentences at the control with no fact. |
| Masked replay of the event and control only, with an identification probe | Masking all 30 issuers costs about 650 calls and E3 already failed unmasked; the open question is whether the event issuer's alerts depend on identity, which two issuers answer. Masking without measuring whether it worked proves nothing, so a probe asks the model to name the issuer. | The probe still names the issuer (it did): stronger masking, probe first. |
| Masked-name rerun of the replay | The LLM may know how the story ended. If alerts survive with names and dates masked, they come from the text; if they vanish, they came from the model's memory. | Never. |

## 13. Glossary

| Term | Definition | Plain language |
|---|---|---|
| Knowledge layer | Structured, sourced store of facts about issuers, events and themes | The team's memory, as data |
| Direction label | One of `distress`, `routine`, `unclear` given to a covenant amendment from a masked excerpt of its filing (ADR-0018) | Was the company asking its lenders for relief, or just tidying the loan? |
| Strong masking | ADR-0019's masking of a direction excerpt: every capitalised word used by fewer than 10 of the 30 issuers replaced by a numbered name, contacts removed, and on a fixed ladder amounts and dates | Hide anything only this company's filings would say |
| Positive control (probe) | The probe run on excerpts known to carry identifying words, to show it can name the issuer at all | Check the test can catch what it is looking for |
| Stated date | An event date written in the source text, as opposed to the report-date fallback used when the text gives none | The filing actually says when it happened |
| Prefix property | Alerts computed up to t1 are exactly the alerts computed up to any later t2, cut at t1 | Knowing more later never changes what you would have said earlier |
| Ontology | Defined set of entity types and relation types | The vocabulary of things and links |
| Entity / relation / triple | A thing / a typed link / (subject, predicate, object) | Noun / verb / one sentence of fact |
| Knowledge graph | Entities as nodes and relations as edges | A map of who is connected to what |
| Bitemporal | Recording both valid time and knowledge (transaction) time | When it was true, and when we found out |
| Valid time | Period in which a fact holds in the world | When it was true |
| Knowledge time (`recorded_at`) | When the fact became knowable to us | When we could have known |
| Supersede | A later fact that corrects an earlier one without deleting it | A correction that keeps the original on file |
| Extraction | Turning document text into structured items | Reading a filing and filling in a form |
| Source span / quote verification | Document position and exact quote backing a fact, checked against the text | Proof it actually says that |
| Entity resolution | Deciding when two mentions refer to the same thing | Knowing "the 2029 notes" and "5.25 % notes due 2029" are one bond |
| Thesis | An investment view stated with premises and falsifiers | Why we like or dislike this credit |
| Premise | A testable condition the thesis depends on | Something that must stay true |
| Falsifier | An observation that would invalidate the thesis | What would prove us wrong |
| Commitment | A management statement of a future target with a deadline | "We will cut debt to 3x by next year" |
| Alert | A generated notice that a premise or commitment is at risk, with evidence | A tap on the shoulder with receipts |
| Peer contagion | Risk spreading to similar issuers after an event at one | Trouble at one company hinting at trouble for its look-alikes |
| Macro theme | A market-wide driver such as rate levels | Big-picture forces |
| Historical replay | Running the system as of past dates with only then-available documents | "What would it have said back then?" |
| Lead time | Time between the first alert and the market event | How early the warning came |
| Distressed exchange | Debt swapped for new debt on worse terms to avoid default | A soft default |
| Covenant | Contractual condition in a debt agreement | A rule the borrower promised to follow |
| CIK | SEC Central Index Key, permanent company identifier | SEC's ID number for a company |
| 10-K/A | An amended annual report | A corrected yearly report |
| Masked replay | Replay with issuer names, tickers and dates hidden from the LLM | Hide the names so the model cannot use hindsight |
| Exhibit 13 | Annual report to shareholders filed as an exhibit to a 10-K; some issuers put MD&A and the financial statements there | The 10-K says "see the attachment" |
| Structured output | The model's answer constrained to a JSON Schema and validated by the caller | A form the model must fill in, checked field by field |
| Template version | Version string of a prompt and schema; part of the cache key | Which edition of the instructions produced this fact |
| Precision | Share of extracted items judged correct among those labelled correct or wrong | Of the facts we checked, how many were right |
| Wilson interval | 95 % confidence interval for a proportion that stays inside [0, 1] and works at 0 or n successes | The honest error bar on a percentage from a small sample |
| Agent-labelled | Labels produced by LLM agents following a written guide, not by a person (ADR-0014) | A machine checked the machine; not a human audit |
| Labeller agreement | Share of sample rows on which the two labellers gave the same label | How often the two checkers saw it the same way |
| Unclear | A row a labeller could not decide from the context shown, or on which the labellers disagree; counted, not scored | "Can't tell", set aside but reported |
| Floor | Precision with every unclear row counted as wrong | The worst case if all the doubtful ones were errors |
| Standard thesis | One thesis applied unchanged to every issuer (ADR-0015) | The same test for everyone, so a hit means something |
| Checkpoint | The `available_at` of one of an issuer's documents, at which alerts are recomputed from facts known then | Each time a new filing arrives |
| Premise coverage | Share of checkpoints at which a premise could be evaluated (all its metrics known for one recent period) | How often the test could be run at all |
| Base rate (false alarms) | Share of issuers without the event that also get an alert under the same rules | How often it cries wolf |
| Pre-registration | Writing down rules and expected results, with a timestamp, before running the test | Calling the shot before taking it |
| Identification probe | One LLM call on a masked text asking which company and year it is; a correct guess means the masking did not hide the issuer | Asking the model "who is this?" to see if the disguise worked |
| Recall proxy | A cheap, rule-based count of places in the text where an item could be, compared with what was extracted; bounds misses, does not measure recall | Counting where the answer could be, to see if the extractor skipped it |
