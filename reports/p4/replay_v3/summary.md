# p4 replay v3: only covenant amendments showing distress fire (ADR-0018)

Event (ADR-0013 rule): issuer 20520, 8-K Item 1.03 filed 2020-04-15; control issuer 1437107. Facts: those extracted from documents available in the 24 months before the event; alerts computed at each document date from facts known then.

Thesis `standard_v3`, the same for every issuer: `liquidity_covers_maturities`: `cash + revolver_availability >= debt_maturing_next_12m`; `leverage_ceiling`: `net_leverage <= 6.0`; falsifier events: default_or_bankruptcy, covenant_amendment.

## Entity resolution

| Kind | Facts | Entities | Merged | Contradictions |
|---|---|---|---|---|
| commitments | 232 | 126 | 106 | 0 |
| debt_instruments | 1636 | 1095 | 541 | 0 |
| events | 1291 | 842 | 449 | 0 |
| metrics | 984 | 860 | 124 | 21 |

## Premise coverage

Checkpoints (one per document date per issuer) at which each premise could be evaluated. Unknown: no period in the last 200 days had every metric it needs.

| Premise | True | False | Unknown | Issuers ever known (of 30) |
|---|---|---|---|---|
| leverage_ceiling | 94 | 0 | 428 | 6 |
| liquidity_covers_maturities | 143 | 5 | 374 | 20 |

Known at, of all checkpoints: event issuer `leverage_ceiling` 0 of 13; `liquidity_covers_maturities` 1 of 13; control `leverage_ceiling` 0 of 12; `liquidity_covers_maturities` 6 of 12.

## Alerts

| Issuer | premise_breach | falsifier | commitment_at_risk | contradiction | First relevant alert, days before event |
|---|---|---|---|---|---|
| event 20520 | 0 | 1 | 0 | 0 | 712 |
| control 1437107 | 0 | 0 | 0 | 1 | — |
| other 28 issuers (total) | 1 | 5 | 1 | 20 | — |

Other issuers with at least one alert: premise_breach 1 of 28, falsifier 4 of 28, commitment_at_risk 1 of 28, any_relevant 6 of 28.

Falsifier alerts by event type: event covenant_amendment 1 (1 issuers); other covenant_amendment 3 (3 issuers); other default_or_bankruptcy 2 (1 issuers).

Covenant-amendment direction labels (ADR-0018): event distress 2 (1 issuers); event routine 8 (1 issuers); event unclear 3 (1 issuers); other distress 3 (3 issuers); other routine 73 (22 issuers); other unclear 9 (5 issuers). Sensitivity, unclear counted as distress (does not change the verdict): 9 of 28 other issuers alerted.

## Pre-registered expectations (ADR-0018)

| Expectation | Met |
|---|---|
| E1 event issuer alerted >= 90 days before | yes |
| E2 control has fewer relevant alerts | yes |
| E3 at most 13 of 28 others alerted | yes |
| E4 contradiction at >= 1 in 3 issuers | yes |

## Timeline, event and control

| Date | Days before | Issuer | Rule | Key | Detail |
|---|---|---|---|---|---|
| 2018-05-05 | 712 | event | falsifier | 20520|event:covenant_amendment|2018-01-31 | covenant_amendment dated 2018-01-31 |
| 2020-02-28 | 47 | control | contradiction | 1437107|free_cash_flow|2019-12-31 | free_cash_flow at 2019-12-31: values 1,132.00 to 3,110.00 in 1 document(s) |
