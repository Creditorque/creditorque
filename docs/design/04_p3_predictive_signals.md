# Design 04 — `p3_predictive_signals`: call and refinancing event prediction

Status: v1.1: both trials re-judged once on the same predictions under p2's new signal test
(ADR-0033): GBM PASS (p = 0.0001), logit REJECT (p = 0.042; the old p-values stay in the ledger
and the reports). v0.8: structured model run once: GBM Brier skill 0.028 [0.016, 0.042] over the naive
history, AUC 0.737, p2 PASS; logit 0.014, PASS; M1–M5 hold (`reports/p3/model/summary.json`).
v0.7 (20261120T2157): features, models and splits fixed before any fit
([ADR-0024](../decisions/0024-p3-features-models-and-expectations.md), §4–§6; the equity return
dropped before the first fit, [ADR-0025](../decisions/0025-p3-drop-equity-return-before-fit.md)). v0.6 (20261120T1630): event table and issuer-quarter labels built (event rate 12.9 %,
L3 holds) and the label audit run: the gate holds (28 of 30 positives, 0.933), L1 does not
(rule 13 of 15), L4 holds; labels may feed a model (§3). v0.5 (20261120T1440): the classifier for the 7,100 LLM-route filings is chosen on a
two-agent reference set of 150 ([ADR-0023](../decisions/0023-p3-reference-labels-and-classifier-choice.md)).
v0.4 (20261120T1415): candidates cut to one notice document per filing and a keyword
pre-filter before the LLM ([ADR-0022](../decisions/0022-p3-one-notice-document-and-llm-prefilter.md));
candidate counts and document sizes recorded in §3. v0.3 (20261120T1240): labels, horizon and D4 decided before any download ([ADR-0021](../decisions/0021-p3-event-labels-and-text-source.md)): 8-K redemption, call and tender notices found by EDGAR full-text search; the 424B route deferred; 6-month horizon; MD&A liquidity sections for text. Draft v0.2 (20261119T2122), revised after self-critique rounds 1–3 ([reviews](reviews/README.md)) · Depends on: `common`, `p2`; reads p4 outputs as files

## In plain words

**What it does:** asks one question per company each quarter: *will it redeem or refinance its debt
in the next six months?* The historical answers come from 8-K filings in which companies announce that
they will redeem, call or buy back (tender for) their bonds, found by searching all filings for
fixed phrases; simple rules label the clear cases and an LLM reads only the rest. A simple model and a stronger model are trained and scored against a
naive guess (company size and past habits). The module also checks that a "30 % chance" happens
about 30 % of the time, and that skill holds when rates are low and when they are high.

**Why:** when a company pays a bond back early, the bondholder's return changes, so the prediction is
useful. It runs on free public data alone, and it covers the prediction side of quantitative work,
next to p1's ranking. Beating a naive baseline, not zero, is what keeps the result honest.

## 1. Purpose

Predict whether an issuer will redeem or refinance outstanding debt in the next six months,
from structured fundamentals, the rate environment and (stretch) management's own words. The
labels come from public SEC filings, so this module works under every data plan (D1).

The questions the module answers, each with a stated test:

1. Is there predictive skill beyond a naive history model (issuer size and past events)? (Brier skill score with block-bootstrap interval)
2. Are the probabilities calibrated? (calibration curve, event rate by decile)
3. Does skill hold in both low-rate and high-rate regimes? (split evaluation)
4. Does text add information beyond structured features? (nested model comparison, stretch)

## 2. Scope

| Minimum | Stretch |
|---|---|
| Event labels from 8-K redemption, call and tender notices, with a precision and recall audit (ADR-0021) | Bond-level labels with call schedules |
| Structured and rate features | Text features from MD&A liquidity sections (decision D4) |
| Logistic baseline and gradient-boosted trees | Regime-split evaluation as a separate trial family |
| Purged walk-forward, calibration, decile event rates | LLM look-ahead control on text features |
| p2 signal report | M&A event model |

**Non-goals:** deep learning (the sample is a few thousand issuer-quarters; trees and a linear
baseline are the right size), price-based trading of the signal.

## 3. Unit of observation and label

- **Unit:** issuer-quarter. `decision_at` = 45 days after each calendar quarter end, 21:00 UTC,
  so the quarter's 10-Q is usually available (features still check `available_at`). Fiscal Q4 is
  the exception: the 10-K is due 60–90 days after year end, so at 45 days Q4 rows use the TTM
  through Q3.
- **Event:** within `(decision_at, decision_at + 182 days]`, at least one of:
  1. An 8-K whose text announces a redemption, tender offer or call of notes
     (Item 8.01 or 7.01 with a redemption notice, or an exhibit press release saying so).
  2. *(Deferred by ADR-0021.)* A 424B2 / 424B5 debt prospectus whose use of proceeds states
     repayment, redemption or refinancing of existing debt. 605,010 424B2s from the universe
     issuers since 2010, mostly structured notes, need their own screen.
- `label_start = decision_at`, `label_end = decision_at + 182 days`. The 6-month horizon is the
  purge length and the default embargo.

```mermaid
gantt
    title One issuer-quarter observation
    dateFormat YYYY-MM-DD
    axisFormat %b %Y
    section Quarter
    Calendar quarter              :done,   q, 2023-01-01, 2023-03-31
    10-Q filing window (45 days)  :        f, 2023-03-31, 2023-05-15
    section Decision
    decision_at                   :milestone, d, 2023-05-15, 0d
    section Label
    Event window (182 days)       :active, l, 2023-05-15, 2023-11-13
```

Features may use only filings accepted before `decision_at`; the label is 1 if a redemption or
refinancing filing is accepted inside the event window.

**Label construction.**
1. Candidate filings (ADR-0021, ADR-0022): EDGAR full-text search for nine fixed redemption and
   tender phrases in 8-Ks, one query per phrase and quarter; hits whose CIK is ever in the
   universe and that sit in the 8-K body or an EX-99 exhibit (not a contract exhibit) are
   candidates, and one document per filing is downloaded. A keyword screen over every Item 8.01
   or 7.01 8-K would first download about 100,000 documents.
2. **Rules first, LLM for the rest.** A redemption-notice phrase with notes, bonds or
   debentures and no "preferred" within 300 characters, in an 8-K listing neither Item 1.01 nor
   Item 2.03 (a new issue describes its own redemption terms), is an event by rule. Every other
   candidate with a search phrase within 300 characters of notes, bonds or debentures
   (ADR-0022's pre-filter) is labelled by `common.llm.call` with schema
   `{is_event: bool, event_type: enum, instrument: str, quote: str}`. The quote is verified
   against the document; unverified items are dropped. Which model does this is chosen first
   (ADR-0023): Opus 5.5 and Fable 5.2 label 150 sampled LLM-route filings; Sonnet 5.5 and
   Haiku 5.5 (Batches API) and Jev (a decision endpoint) classify the same excerpts; the
   cheapest with precision ≥ 0.9 and recall ≥ 0.85 runs on all of them.
   Result: Jev 0.979 / 0.979, Sonnet 0.976 / 0.865, Haiku 0.910 / 0.740 (precision / recall,
   `reports/p3/compare/summary.json`); Jev is chosen. Claude misses were all quote-check failures.
   Jev then labelled all 7,100 (0 failures, 4,865 events, $0.38; `reports/p3/classify/summary.json`);
   each label's source span is the document with the excerpt's character offsets.
3. **Audit** (ADR-0021, labelled by two independent LLM agents as in ADR-0014): 15 rule and 15
   LLM positives, 30 negatives, and a recall stratum of 30 non-candidate Item 8.01 / 7.01 8-Ks
   from issuers that filed a debt prospectus within the following 3 months (where a missed
   notice is most likely). Recall cannot be measured from candidates alone, because events the
   search missed never become candidates; the stratum's miss share times its size estimates the
   missed events there, and recall is reported for that stratum only, as an interval.
   Labels are not used for modelling until the precision of the 30 positives is at least 0.9,
   counting agent disagreements as errors. ADR-0022 adds a stratum of 30 filtered-out
   candidates (expectation L4: at most 2 are events).
   Result (`--step audit`, `reports/p3/audit/summary.json`; agents agree on 117 of 120): rule
   13 of 15 (L1 wrong: one new convertible issue filed under Item 8.01, one earnings release
   recounting past redemptions), Jev positives 15 of 15, gate 28 of 30 = 0.933 [0.787, 0.982]
   (holds); Jev negatives 1 agreed event of 30 plus 1 disagreement; filtered 0 of 30 plus 2
   disagreements (L4 holds); recall stratum (19,347 non-candidate 8-Ks, excerpt 12,000
   characters from the start) 0 of 30 events, so missed at most about 2,200 against 1,012
   events found, recall in [0.31, 1.0]: the bound is too wide to say much.
4. **Labels** (`--step labels`, `reports/p3/labels/summary.json`): 7,311 event rows (rule 2,205,
   Jev 5,106; a Jev label applies to every co-registrant of its filing), 6,940 filings, 916
   issuers. 30,500 issuer-quarters (61 decisions, 2011-05-15 to 2026-05-15, 500 issuers each),
   3,938 labelled 1: 12.9 % (L3 holds; rule events alone give 5.6 %). By year from 8.6 % (2023)
   to 20.9 % (2020).

**Candidate volume and document sizes** (`--step candidates` and `--step docstats`, 20261120;
reports in `reports/p3/candidates/` and `reports/p3/docstats/`).

| Stage | Count |
|---|---|
| Full-text search hits / 8-Ks hit | 224,758 / 89,002 |
| Candidate filings (notice document, universe issuer) / issuer rows / issuers | 13,606 / 14,741 / 1,167 |
| Downloaded (one document each) / failed | 13,604 / 2 |
| Event by rule / dropped by pre-filter / need one LLM call | 2,075 / 4,429 / 7,100 |

| Document size | min | p10 | median | p90 | p99 | max | mean |
|---|---|---|---|---|---|---|---|
| Raw file (bytes) | 1,951 | 9,687 | 35,502 | 726,548 | 4,924,952 | 22,170,672 | 323,129 |
| Text (characters) | 114 | 3,781 | 9,950 | 74,447 | 653,163 | 7,263,244 | 44,219 |
| Words | 18 | 577 | 1,547 | 12,553 | 105,012 | 2,014,271 | 7,381 |

| Route | Documents | Median words | p90 words | Total words |
|---|---|---|---|---|
| Rule | 2,075 | 875 | 9,349 | 10.8 M |
| Pre-filter drop | 4,429 | 2,077 | 17,587 | 47.8 M |
| LLM: new-issue 8-K | 2,955 | 1,498 | 3,183 | 9.6 M |
| LLM: "tender offer" only | 2,682 | 1,714 | 11,377 | 16.0 M |
| LLM: other | 1,463 | 1,761 | 29,853 | 16.3 M |

In total 4.4 GB of raw files, 602 M characters, 100 M words. The typical document is a short
notice or press release (median about 1,500 words); the tail is whole prospectuses or offer
documents filed inside an 8-K. An LLM call reads at most `LLM_CHARS` = 6,000 characters around
the phrase matches, so the call cost is capped whatever the document size; a regular-expression
pass over all the text takes under a minute.

## 4. Features

All computed as of `decision_at` through `common.pit`; each row carries `feature_available_at`.

Fixed by [ADR-0024](../decisions/0024-p3-features-models-and-expectations.md) before any fit
(`features.py`, `--step features`, coverage in `reports/p3/features/summary.json`).

| Group | Feature | Definition |
|---|---|---|
| Size | `log_debt` | log of total debt, the universe's definition |
| Refinancing incentive | `implied_cost`, `coupon_gap` | TTM interest expense / total debt (clipped to [0, 0.25]); minus the Baa corporate yield (FRED `DBAA`). One bucket for every issuer: no point-in-time ratings are stored |
| Maturity wall | `mat_12m`, `mat_24m` | principal due in the next 12 and 24 months / total debt, from the latest 10-K or 10-Q maturity-schedule tags (capped at 1); missing stays missing (about 30 % of rows) |
| Balance sheet | `leverage`, `coverage`, `cash_debt` | as in design 03 §5 (`common.fundamentals`); cash and equivalents / total debt (capped at 10) |
| Rate environment | `ust10`, `ust10_chg3m`, `baa_spread`, `baa_spread_chg3m` | 10-year Treasury and Baa − 10-year, levels and 91-day changes (FRED) |
| Market access | `issued_12m` | any 424B2 / 424B5 in the past 365 days (for banks mostly structured notes). `eq_ret_3m` (3-month equity return) is stored but not a model input: tickers are as of retrieval, so its missingness marks issuers that later stopped trading ([ADR-0025](../decisions/0025-p3-drop-equity-return-before-fit.md)) |
| History | `events_24m` | events in the label's event table with `available_at` in the past 730 days |
| Sector | `financial` | SIC 6000–6799; financials stay in the sample |
| Text (stretch) | Stated intent to refinance, liquidity confidence, explicit maturity plans | LLM extraction from the latest 10-Q / 10-K MD&A liquidity section (or p4 facts), each with a quote |

```mermaid
flowchart TD
    subgraph Labels
        C["Full-text search<br/>8-K phrase hits"] --> K["Rule<br/>(notice near notes)"] --> J["LLM classify the rest<br/>+ verified quote"] --> A["Agent audit<br/>(90 items)"]
    end
    subgraph Features
        X["XBRL<br/>fundamentals"] --> FP["Feature panel<br/>feature_<br/>available_at"]
        R["FRED rates,<br/>spreads"] --> FP
        T["MD&A text<br/>(stretch)"] --> FP
    end
    A --> M["Purged walk-forward<br/>logit + GBM + calibration"]
    FP --> M
    M --> S["SignalResult"] --> P2["p2 verdict"]
```

## 5. Models

- **Inner validation block:** the last 4 decisions of each training fold; inner training rows
  are those whose label ends before the block starts. Settings are chosen there by log loss and
  the model fit on the inner training rows predicts the test block (ADR-0024).
- **Baseline:** logistic regression on standardized structured features (winsorized at the 1st
  and 99th percentiles, median-imputed, a missing flag per feature; L2, C in {0.01, 0.1, 1, 10}).
- **Main:** `sklearn.ensemble.HistGradientBoostingClassifier`, shallow trees (max depth 3,
  learning rate 0.05, at least 100 rows per leaf), number of trees (1–400) chosen on the inner
  block; missing values handled natively.
- **Calibration:** Platt scaling (a fitted sigmoid) on the inner validation block, applied to the
  test block, for both models (ADR-0024; see "Why these choices"). The same block also chooses
  the setting, so the inner log loss in the fold info is optimistic; the test block is touched by
  neither, so the reported test metrics are not.
- **Reference models.** Two "no skill" references, both fit on the training fold:
  (1) the overall event frequency, and (2) a **naive history model**: event frequency by debt-size
  decile and by "had an event in the past 24 months" (a cell with fewer than 30 training rows takes
  the overall frequency). Large issuers refinance often, so beating the
  overall frequency is easy and uninformative; skill is claimed only against the naive history
  model. BSS in the verdict uses reference (2).

All hyperparameter choices are listed in the config and registered in the ledger; each
configuration actually run is a trial.

## 6. Validation (through p2 `evaluate_signal`)

- Splits: purged walk-forward, expanding window, the first 20 decisions (2011-05 to 2016-02)
  train only, 4-quarter test blocks (41 test decisions, 2016-05 to 2026-05, 11 folds), 6-month
  purge (walk-forward trains only on the past, so no embargo applies). Family `p3_events_v1`,
  two trials (logit, GBM), registered and closed before the first fit.
- Metrics: Brier score and Brier skill vs the naive history model (95 % moving-block bootstrap
  over decision dates, blocks of 2 decisions = the label horizon), AUC, calibration curve
  (10 bins), event rate by predicted-probability decile. Log loss is used only inside the
  training fold, to choose settings.
- Diagnostics (descriptive, not trials; `--step diagnostics`): per test block, skill against the
  reference shifted in log-odds to the model's mean (no labels used), which separates getting the
  block's event rate right from ranking issuers; calibration intervals from a date-block
  bootstrap (rows at one decision are not independent); the skill interval for bootstrap blocks
  of 1, 2, 4 and 8 decisions; per-regime intervals.
- Feature importance (descriptive, not a trial): out-of-fold permutation importance per fold's
  test block, single features and the §4 groups shuffled jointly, 20 repeats, rise in Brier;
  coefficients are not used as importance (F49).
- Regime split: report the same metrics for test blocks in 2016–2021 (low rates) and 2022 onward
  (high rates), a test block assigned by its first decision; the first five years only train.
- Incremental value of text (stretch): structured-only vs structured + text, same folds;
  difference in Brier with paired block bootstrap; reported whatever the sign.
- LLM look-ahead control (stretch): rerun text extraction with issuer names, tickers and dates
  masked; if the masked text features lose most of their incremental value, the gain is
  attributed to model memory, not text content.

## 7. Components and API

```
p3_predictive_signals/
  labels.py      candidate_filings, classify_candidates, build_labels, audit_sample
  features.py    one function per feature group -> panel with feature_available_at
  reference.py   two-agent reference labels and the classifier score (ADR-0023)
  models.py      naive_history; fit(kind, train) -> Fitted (prep, model, Platt); fit_predict
  evaluate.py    walk-forward loop -> p2 SignalResult; skill per regime
  importance.py  out-of-fold permutation importance (descriptive)
  diagnostics.py level vs ranking, bootstrap calibration and block-length sensitivity
  figures.py     charts from stored outputs
  run.py         `uv run python -m p3_predictive_signals.run`
```

## 8. Tests

- `build_labels`: fixture filings with known dates produce the expected label windows;
  an event on the day of `decision_at` is not counted (strictly after).
- Features: coupon gap on a hand-computed fixture; maturity wall with missing schedule tags.
- `evaluate`: predictions exist only for test rows; every test row's training data respects purge
  (re-checked by p2's split check).
- Calibration: calibrated output is monotone in the raw score.
- Defining property: labels independent of every feature give no skill over the training event
  rate (two seeds). Against the naive history the models gain a little even then, because the
  reference's 20 cell rates carry estimation noise: about 0.005 on the test fixture, about
  0.0014 on the real panel's larger cells.
- Point in time: rates use only observations known at the decision; the naive history reads no
  test labels; event and issue counts use the window (t − days, t].

## 9. Limitations

- Issuer-level labels mix many bonds; a single small redemption counts the same as a large refinancing.
- 8-K coverage of redemptions is incomplete: some issuers announce calls only through the
  trustee or a press release not filed with the SEC; recall in the audit quantifies this.
- The coupon gap uses an implied average cost of debt, not bond-level coupons and call prices.
- Text features from LLMs can reflect the model's memory of later events; the masked control
  measures this but cannot remove it entirely.
- The label counts filings, not transactions: an issuer's consecutive event filings have a
  median gap of 43 days, and 15 % of positive test rows had an event in the 30 days before the
  decision. `events_24m` is a count in the models but yes/no in the reference, so part of the
  gain can be "a transaction already under way". The GBM keeps skill 0.022 on rows with no event
  in the prior 91 days.
- Balance-sheet inputs can be stale or mixed: `mat_12m` may come from a balance sheet up to 15
  months old (principal "due in 12 months" may already be repaid), and cash, scheduled
  principal and total debt each take their own latest period. This dilutes, it does not look
  ahead.
- `feature_available_at` covers the debt, fundamentals, balance-sheet, rate and price inputs but
  not the event and issue counts or the sector flag; their windows are enforced in
  `counts_before` (tested), not by `assert_no_look_ahead`.
- The reference itself is estimated: its estimation noise is worth about 0.0014 of free Brier
  skill to any model that predicts near the training rate (see §8).

## 10. Open decisions

- D4 and the horizon are decided in [ADR-0021](../decisions/0021-p3-event-labels-and-text-source.md):
  MD&A liquidity sections of 10-Q and 10-K, built after the structured model's p2 verdict;
  6 months, with 12 months a new trial family if the event rate is below 5 %.

## Why these choices

Each choice below is argued from what is fundamentally true about the problem, not from habit.
Where a number is a convention, the row says so and says what it trades off. "Revisit if" names
the evidence that would change the choice; a change goes in the journal and, for real
alternatives, a decision record.

| Choice | Reasoning from first principles | Revisit if |
|---|---|---|
| Issuer-quarter unit, decision 45 days after quarter end | 10-Qs are due 40 days after quarter end for larger filers and 45 for the rest, so at 45 days most quarters' fundamentals are public. Deciding earlier would use stale data; later would waste lead time. | Many issuers' 10-Qs arrive after day 45 (check in the data). |
| 6-month event horizon | Longer horizons give more positive labels (more power) but staler features and a longer purge; shorter horizons give too few events per quarter. Six months is about two reporting cycles, which is how far quarterly fundamentals plausibly see. | The event rate at 6 months is too low to train on (then 12 months, registered as a new family). |
| Rules first, LLM only for the ambiguous rest | Standard redemption notices use fixed wording, so a rule labels them exactly and for free. An LLM is needed only where wording varies; sending everything to it would multiply cost and add errors without adding accuracy. | Rule precision in the audit falls below 0.95. |
| Candidates from full-text search, not a keyword screen over all 8-Ks (ADR-0021) | Redemption notices use fixed wording, so a phrase search finds them without reading the about 100,000 unrelated Item 8.01 / 7.01 8-Ks; downloading only hits replaces about 200,000 requests by the hits of universe issuers (counted before download). What a fixed list misses is measured by the recall stratum. | Recall in the stratum is below 0.8 (point estimate). |
| 8-K notices only; the 424B route deferred (ADR-0021) | A call or tender is the act that changes a bondholder's return and is dated by its 8-K; a prospectus saying "to repay debt" cannot be tied to its use-of-proceeds section by phrase search, and structured-note filers make 424B2 hits mostly noise. | The recall audit shows many refinancings with no 8-K notice. |
| Notice documents only: the 8-K body or an EX-99 exhibit (ADR-0022) | An issuer announces a redemption or tender in the 8-K text or an attached release; a contract exhibit (indenture, underwriting or merger agreement) states the terms of an agreement, which a new issue or a merger also produces. Most search hits were in such exhibits. | The recall stratum or the filtered-out stratum finds notices that sit only in a contract exhibit. |
| One document per filing, strong phrase first, then most phrases, then EX-99 (ADR-0022) | One notice is announced once per filing; reading every matched document multiplies downloads and LLM calls for the same event. The document with a rule phrase is the one most likely to be the notice itself. The order is a convention. | The audit finds notices in a second document of a filing that the chosen one does not cover. |
| Pre-filter: a phrase within 300 characters of "notes", "bonds" or "debentures" (ADR-0022) | An event is about debt, so its notice names the instrument near the phrase; a tender offer for shares or a preferred redemption need not. 300 characters is the rule's window, kept so both steps read the same span (a convention, about two sentences). | L4 fails: 3 or more of 30 filtered-out candidates are events. |
| Classifier chosen on a two-agent reference set, cheapest that clears precision 0.9 and recall 0.85 (ADR-0023) | 7,100 calls are worth measuring before spending: a cheaper model is acceptable only if its errors on this task are known to be small. Two labellers from different models, neither a candidate, keep the reference independent of the classifiers. 0.9 matches the audit gate; 0.85 recall is a convention that loses at most about one event in seven. | The labellers agree on fewer than 85 % (L5), or the audit finds the chosen classifier's precision below 0.9. |
| Precision ≥ 0.9 before modelling | Label noise caps measurable skill and distorts calibration: with 10 % false positives, a perfect model still looks imperfect. Above about 90 % the distortion is small next to sampling error. | The model's skill is close enough to zero that label noise could explain it. |
| Audit 30 positives (15 rule, 15 LLM), 30 negatives, 30 recall-stratum 8-Ks; gate precision ≥ 0.9 with disagreements as errors | 30 rows is what two agents can label carefully; at 0.9 they allow 3 errors, and the Wilson interval (about 0.74 to 0.97 at 27 of 30) is reported, so the gate screens out gross label noise rather than certifying 0.9. Splitting rule and LLM positives gives each path its own count; recall needs the stratum because missed events never become candidates. | The interval is too wide to decide (grow the sample to 60). |
| Reference model = naive history, not overall frequency | Large issuers refinance often. A model that only learns "large issuers refinance" beats the overall frequency easily; skill means beating what size and past behaviour already say. | Never; it is the definition of skill here. |
| Logistic baseline plus shallow trees (depth 3) | A few thousand issuer-quarters with a few hundred events: enough for two-way interactions (falling rates × high coupon) but not for deep trees, which would memorize issuers. The linear baseline shows whether interactions add anything at all. | The trees beat the baseline by nothing (keep the baseline). |
| Platt (sigmoid) calibration for both models (ADR-0024) | Isotonic regression fits a free-form step function and needs many points to beat a two-parameter sigmoid. The inner block holds about 2,000 rows, past the 1,000-row line this row first set, but what limits a step function is the event count: about 250 events in the block, a few per step. Platt keeps the ranking unchanged, so AUC is unaffected by calibration. Changed twice: the first version used isotonic everywhere; v0.6 set the 1,000-row line. | The block holds more than 1,000 events, or the calibration curve shows a shape a sigmoid cannot follow. |
| Level vs ranking split by a mean-matched reference (diagnostic) | A Brier gain can come from predicting a test block's overall event rate better or from ordering issuers better. Shifting the reference to the model's block mean (no labels) removes the first, so what remains is the second. The rate part rests on 11 test blocks, the ranking part on thousands of issuer comparisons, so they deserve different weight. | A reference that already tracks the recent event rate (a new trial family) would make the split unnecessary. |
| Date-block bootstrap for calibration intervals (diagnostic) | Rows at one decision share a rate environment, and each decile pools 11 fold models, so a binomial interval treats correlated rows as independent and is too narrow. Resampling 2-decision blocks (the label horizon) keeps that dependence. | Decile intervals that barely change between 1- and 4-decision blocks would show the dependence is weak. |
| Bootstrap blocks = label horizon | Overlapping 6-month labels make neighbouring rows dependent over about one horizon; resampling single rows would understate the interval. | Never; it follows from the label definition. |
| Regime split at 2022 | Policy rates rose from near zero in 2022, which changes the incentive to refinance at its root (new debt became more expensive than old). A model that works only in one regime should be reported as such. | Never; it is a fixed historical break, set before results. |
| One Baa bucket for the coupon gap (ADR-0024) | The gap is meant to compare an issuer's cost of debt with what new debt would cost it, which depends on its rating. No point-in-time ratings are stored, so every issuer is compared with Baa; the gap then mixes credit quality with the refinancing incentive, and leverage and coverage carry part of the quality. | Point-in-time ratings or bond-level yields become available. |
| Settings chosen on the last 4 training decisions, no refit (ADR-0024) | The block must come after its fit rows in time, as the test block does, and must be purged like it. Refitting on the block too would leave no unseen data for calibration. Four decisions match the test block length. Costs about 6 quarters of training data per fold. | Training windows become long enough that 6 quarters do not matter, or a refit is shown not to change calibration. |
| First 20 decisions train only | Five years of quarters (about 10,000 rows, 1,300 events) before the first test, so the first fold's trees see enough events; it costs 2011–2015 as test data. A convention, chosen before any fit. | Never for this family; a later family can start earlier. |
| Reference cells with fewer than 30 rows fall back to the overall rate | A frequency from fewer than 30 rows has a standard error above 0.05 at a 13 % rate, larger than the skill being measured. A convention. | Never for this family. |

## 11. Glossary

| Term | Definition | Plain language |
|---|---|---|
| Call / redemption | Issuer repays a bond before maturity, as allowed by its terms | The company pays the loan back early |
| Refinancing | Replacing existing debt with new debt, usually at different terms | Taking a new loan to pay off the old one |
| Call schedule / call price | Dates and prices at which a bond can be redeemed early | When and at what price early repayment is allowed |
| Tender offer | Offer to buy back bonds from holders | The company offers to buy its bonds back |
| Use of proceeds | Prospectus section saying what the new money is for | "We will use this money to …" |
| Maturity wall | Amount of debt coming due in a near window | A lump of debt due soon |
| Coupon gap | Current cost of the issuer's debt minus the rate it could borrow at today | How much it would save by refinancing |
| Rate regime | Period defined by the level of interest rates (e.g. near-zero vs higher) | Low-rate era vs high-rate era |
| Base rate | Overall frequency of the event | How often it happens on average |
| Logistic regression | Linear model of the log-odds of a binary outcome | Simple yes/no probability model |
| Gradient-boosted trees (GBM) | Ensemble of shallow decision trees fit sequentially to residual errors | Many small if-then rules added together |
| Early stopping | Stop adding trees when validation error stops improving | Stop training before it memorizes |
| Platt scaling | Calibration by fitting a sigmoid (two parameters) from raw scores to probabilities | Bends scores into honest probabilities with little data |
| Mean-matched reference | The reference shifted by one constant in log-odds so that its mean in a test block equals the model's mean there; uses no labels | The yardstick given the model's guess of how many events there will be, so only ranking is compared |
| Date-block bootstrap | Resampling whole runs of consecutive decision dates (with every row at those dates) to get an interval | Redraws whole quarters, because issuers in the same quarter move together |
| Isotonic regression | Monotone, non-parametric mapping from scores to probabilities | Reshapes scores into honest probabilities |
| Calibration curve | Predicted probability vs observed frequency by bin | Do our 30 % predictions happen 30 % of the time? |
| Event rate by decile | Observed event rate in each tenth of predicted probability | Top 10 % most likely: how many actually did it? |
| Log loss | Average negative log-likelihood of the observed outcomes | Penalty that punishes confident wrong answers |
| Precision / recall | Share of flagged items that are correct / share of true items that were flagged | How clean / how complete our labels are |
| Nested model comparison | Comparing a model with and without a feature group on the same folds | Does adding text actually help? |
| Paired bootstrap | Resampling the same rows for two models to compare them | Error bars on the difference between two models |
| MD&A | Management's Discussion and Analysis section of 10-K / 10-Q | Management explains the numbers in words |
| Masked-entity control | Re-running with names and dates hidden to test whether an LLM relies on memorized outcomes | Hide the names so the model cannot cheat from memory |
| EDGAR full-text search | SEC search over the text of filings since 2001, returning matching filings with accession number, CIK, date and 8-K items | Search every filing for a phrase instead of reading them all |
| Recall stratum | Non-candidate 8-Ks where a missed event is most likely (issuers about to sell new debt), read to count what the search missed | Look where misses would hide, and count them |
| Agreed precision | Share of audited positives both labelling agents call correct; a disagreement counts as an error | How clean the labels are, by two independent readers |
| 424B2 / 424B5 | Final prospectus for a debt or securities offering | The document filed when a company sells new bonds |
| Notice document | The 8-K body or an EX-99 exhibit (press release, notice to holders), as opposed to a contract exhibit (EX-1, 2, 3, 4, 10) | The part of the filing where the company says what it is doing, not the legal contract |
| Pre-filter | Keyword check before the LLM: a candidate goes to the LLM only if a notice phrase has a debt word within 300 characters | A cheap check that throws out filings that are clearly not about bonds |
| Reference set | Sample labelled independently of the classifiers, used to score them; here 150 filings, kept where two agents agree | An answer key to grade the candidate classifiers |
| Message Batches API | Anthropic endpoint that runs many requests asynchronously at half price, most finished within an hour | Send all questions at once, cheaper, collect answers later |
| TTM | Trailing twelve months | The last year's total |
| Rule of three | With 0 events in n trials, the 95 % upper bound on the event rate is about 3/n | Seeing no errors in 30 checks still allows up to ~10 % |

Brier skill score, AUC, purge, embargo, walk-forward, label horizon and block bootstrap are
defined in the [Design 02 glossary](02_p2_validation_engine.md#12-glossary).
