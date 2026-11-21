# 0025 — p3: drop the equity return and fix four details before the first fit (pre-registered)

Status: accepted    Date: 20261120T2245    Amends: [0024](0024-p3-features-models-and-expectations.md)

## Context
A methodology review of the ADR-0024 code ran before any model was fit or any trial registered.
It found one look-ahead path and four places where the code and ADR-0024 differ. No feature has
been compared with a label.

The look-ahead: `security_master` stores each issuer's ticker as of retrieval (2026), and prices
were fetched for those tickers only. An issuer acquired, taken private or deregistered after a
decision usually has no ticker today, so `eq_ret_3m` is missing for its whole history. A change
of control often triggers a tender or redemption of its notes, so "return missing" would mark
the issuers that later had an event, from information not known at the decision.
`assert_no_look_ahead` cannot see it: a missing value carries no timestamp.

## Options
1. Keep `eq_ret_3m` and impute it. The trees can still separate the imputed value.
2. Fetch point-in-time ticker histories first. Not in the data layer; a separate project.
3. **Drop `eq_ret_3m` from the model inputs (it stays in the stored panel) and run the rest of
   ADR-0024 unchanged.**

## Decision
Option 3, and four corrections:
- **Maturity and cash tags** come from the latest balance sheet in any 10-K or 10-Q, not 10-Ks
  only. Point in time either way; this records what the code does, and more issuers report it.
- **Regimes (M5)** are assigned by test block, by the block's first decision, so no block is
  split across 2021 and 2022.
- **M2** requires p2's verdict to be PASS (its checks and the Benjamini–Hochberg correction across
  the two trials), not only both lower bounds above 0.
- **Run guards.** The model step refuses to start unless the labels and the feature panel match
  row for row and the test span is the 41 decisions from 2016-05-15; a trial left registered but
  incomplete by a crash is not retried: it is abandoned and a new family registered.

The `financial` flag uses today's SIC code, which is known for 99.6 % of rows; an issuer that
moved across the 6000–6799 line has today's class throughout. Rare, and its missingness does not
depend on later events, so it stays.

Expectations M1–M5 are unchanged; 15 features enter the models.

## Consequences
- Market access is represented by `issued_12m` only.
- `eq_ret_3m` can return in a later family once tickers are point in time.
