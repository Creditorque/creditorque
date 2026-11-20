# 0021 — p3 event labels from full-text search, horizon and text source (D4) (pre-registered)

Status: accepted    Date: 20261120T1240

## Context
Design 04 §3 labels an issuer-quarter 1 if a redemption or refinancing filing (an 8-K notice or
a 424B debt prospectus whose use of proceeds repays debt) is accepted in the 182 days after the
decision. It assumed that a form filter and a keyword screen leave a few thousand candidates.
The filing indexes of the 1,324 issuers ever in the universe, from 2010-06-01, show otherwise:

- 241,559 8-Ks; 57,395 list Item 8.01 and 60,100 Item 7.01, so a keyword screen would first
  download about 100,000 documents plus their exhibits;
- 605,010 424B2 prospectuses, most from a few issuers that file structured notes (median 12
  424B2/424B5 per issuer, 99th percentile 1,073, maximum 129,504).

One query of EDGAR full-text search (the phrase "notice of redemption", 8-Ks filed in one
quarter) returned 530 hits with accession number, CIK, filing date and 8-K items.
D4 (the text source for the stretch text features) and the horizon (6 or 12 months) are open.

**What is already known.** Only filing counts by form and item, and the hit count of one search
query. No label, feature or model exists for p3.

## Options
1. Download every Item 8.01 or 7.01 8-K and its exhibits and screen by keyword, as designed.
   About 200,000 requests; most documents are unrelated (earnings releases, investor slides).
2. **Full-text search for fixed redemption phrases in 8-Ks, quarter by quarter; download only
   the hits of universe issuers; label them by rule, the rest by one LLM call each.** The 424B
   route is left out of the minimum.
3. Option 2 plus 424B prospectuses whose use of proceeds repays debt. The full-text search cannot
   tie "repay" to the use-of-proceeds section, and structured-note filers make 424B2 phrase hits
   mostly noise, so this needs its own screen.
4. Labels from 8-K items alone (Item 2.03, a new direct financial obligation), with no text. Free,
   but it labels new borrowing, not repayment of old debt.

## Decision
Option 2.

- **Event.** An 8-K (not an amendment) of an issuer in the universe that announces a
  redemption, call or tender offer for notes, bonds or debentures of the issuer or a subsidiary.
  Redemptions of preferred or common stock, share buybacks and repayment of bank loans are not
  events. The event time is the 8-K's `available_at`.
  - First-principles basis: a call or tender is the observable act that changes a bondholder's
    return; issuers must disclose material redemptions, and an 8-K is the dated public record.
    Refinancing by new issuance alone (the 424B route) is left for later; the recall audit
    measures part of what this misses.
- **Candidates.** EDGAR full-text search, form 8-K, one query per phrase and calendar quarter
  from 2009-04-01 (so the 24-month event history of the first rows, 2011Q1, is complete); a
  quarter that reaches the search's 10,000-hit cap is split into months. Phrases fixed now: "notice of redemption", "redemption notice", "notice of
  full redemption", "notice of partial redemption", "conditional notice of redemption", "called
  for redemption", "redeem all", "will redeem", "tender offer". A hit is a candidate if its CIK
  is ever in the universe; the event is assigned to every universe CIK on the filing
  (co-registrants). The documents the search matched (main document or exhibit) are downloaded.
- **Rules first.** A candidate is an event by rule if (case-insensitive) its text has "notice
  of (full |partial |conditional )?redemption" or "called for redemption" with "notes", "bonds"
  or "debentures" and no "preferred" within 300 characters either side, and the 8-K lists
  neither Item 1.01 nor Item 2.03. A new-issue 8-K (Items 1.01, 2.03) summarises the
  redemption terms of the notes it creates in the same words, so it goes to the LLM. Every
  other candidate gets one LLM call (`common.llm`) with schema
  `{is_event, event_type: redemption|call|tender|other, instrument, quote}`; the quote must be
  found in the text or the item is dropped and counted.
- **Rows.** Issuer-quarter: `decision_at` = 45 days after each calendar quarter end, 21:00 UTC;
  the issuers are those in the universe at the latest month-end decision on or before
  `decision_at`; quarters from 2011Q1 to the last quarter whose 182-day window has ended.
  Label 1 if an event is in `(decision_at, decision_at + 182 days]`.
- **Horizon: 6 months (182 days).** Two reporting cycles is as far as quarterly fundamentals
  plausibly see; 12 months doubles the purge for more positives, and is a new trial family if
  the event rate is too low (L3 below).
- **D4: MD&A liquidity sections of 10-Q and 10-K** for the stretch text features, built only
  after the structured model has a p2 verdict. They are public, complete, and p4 already cuts
  them; call transcripts are not a public source.
- **Audit** (ADR-0014's method: two LLM agents label independently from a written guide, seed
  20261120 for every draw):
  - positives: 15 rule positives and 15 LLM positives (all LLM positives if fewer), so each
    path gets its own precision; 30 negatives (LLM non-events), whose share of missed events is
    reported;
  - recall stratum: 30 non-candidate Item 8.01 or 7.01 8-Ks of universe issuers that filed a
    424B2 or 424B5 debt prospectus in the following 3 months, where a missed notice is most
    likely. The estimate covers that stratum only: missed = (misses / 30) × stratum size,
    recall = candidate events in the stratum / (those + missed), with a Wilson interval on the
    miss share carried through.
  - **Gate:** no label feeds a model until the precision of the 30 positives is at least 0.9,
    counting a row where the agents disagree as an error. With 30 rows that allows at most 3
    errors; the Wilson 95 % interval is reported beside it.
- **Budget.** The LLM count is the number of non-rule candidates, reported before any call; a
  run over 200 calls waits for approval.

**Expectations (written before any candidate is downloaded):**
- L1: rule precision on the 15 audited rule positives is at least 0.95 (none wrong).
- L2: precision of the 30 audited positives is at least 0.9, disagreements counted as errors
  (the gate).
- L3: the event rate per issuer-quarter is between 5 % and 40 %. Below 5 %, a 12-month horizon
  is registered as a new family; above 40 %, the event is too common to be informative at the
  issuer level and the definition is revisited in a new record.

## Consequences
- The label is narrower than design 04 §3: redemptions, calls and tenders announced by 8-K.
  Design 04 is updated in the same commit.
- Full-text search is an EDGAR endpoint not used before; it is added to `docs/data_sources.md`
  and its responses are cached like every other fetch, so a rerun reads the cache.
- A redemption announced only by press release or trustee notice, with no 8-K, is missed; the
  non-candidate audit stratum estimates part of that.
- Wrong if: the recall stratum's point estimate of recall is below 0.8, which means the phrase
  list misses a common wording; then the list is extended in a new record and the audit
  repeated. Recall outside the stratum is not measured.
