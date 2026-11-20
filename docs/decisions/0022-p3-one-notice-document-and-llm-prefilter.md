# 0022 — p3 candidates: one notice document per filing, and a pre-filter before the LLM (pre-registered)

Status: accepted    Date: 20261120T1345    Amends: [0021](0021-p3-event-labels-and-text-source.md)

## Context
ADR-0021's search returned 224,758 hits in 89,002 8-Ks. Its candidates were 26,384 filings of
universe issuers with 43,258 matched documents. The rule can settle at most about 6,500 of
them (a notice phrase in an 8-K that is not a new issue), so about 20,000 would each need an
LLM call, a hundred times the approval line, and the download alone takes about two hours.
Most hits are in contract exhibits: EX-4 (indentures), EX-10 (material contracts), EX-3
(charters), EX-2 (merger agreements), EX-1 (underwriting agreements). These state redemption or
tender terms; they do not announce one.

**What is already known.** Hit and candidate counts by phrase, 8-K item and exhibit type; about
4,600 documents were downloaded before the run was stopped. No document text was read, no rule
or LLM result exists.

## Options
1. Keep ADR-0021: about 46,000 downloads and about 20,000 LLM calls.
2. Rule only, no LLM: about 6,500 filings. Debt tender offers and notices in other words are lost.
3. **One notice document per filing and a keyword pre-filter before the LLM.**

## Decision
Option 3. Everything in ADR-0021 not named here stands (phrases, rule, rows, horizon, audit
gate, expectations L1–L3, the 200-call approval line).

- **Notice documents only.** A hit counts only if it is in the 8-K body or an EX-99 exhibit
  (press release, notice to holders). A filing whose only hits are in contract exhibits is not
  a candidate. Basis: an issuer announces a redemption or tender in the 8-K text or an attached
  release; a contract exhibit filed with an 8-K describes terms of an agreement, which a new
  issue (Items 1.01, 2.03) or a merger also produces.
- **One document per filing**, chosen in this order: a document matched by one of the notice
  phrases the rule uses; then the most distinct phrases; then an EX-99 exhibit over the body;
  then the file name. This leaves 13,606 filings (14,741 issuer rows, 1,167 issuers).
- **Pre-filter.** A candidate that is not an event by rule is sent to the LLM only if one of the
  nine phrases has "notes", "bonds" or "debentures" within 300 characters either side (the
  rule's window). Every other candidate is a non-event by filter. The number of LLM calls is
  reported before any call.
- **Audit addition.** 30 filtered-out candidates (seed 20261120) join the audit as their own
  stratum; their share of real events is reported with a Wilson interval.

**Expectation (written before any document text is read):**
- L4: at most 2 of the 30 filtered-out candidates are events. Wrong if 3 or more: the filter
  drops real events, and the filter is revised in a new record before labels are used.

## Consequences
- Recall falls where the notice sits only in a contract exhibit, or in a second document of the
  same filing that the chosen one does not cover; the recall stratum of ADR-0021 and the
  filtered-out stratum measure part of this.
- About 13,600 downloads instead of about 46,000; the LLM count is known after the download.
