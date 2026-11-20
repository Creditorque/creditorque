# p4 replay with masked inputs (ADR-0016)

Event issuer 20520 and control 1437107 re-extracted from their window documents with names, tickers and subsidiary abbreviations replaced and every year shifted by 12; extracted dates shifted back. The other 28 issuers keep their unmasked facts, so E3 and E4 are not retested. Same thesis, rules and checkpoints as the unmasked replay ([report](../replay/summary.md)).

## Masking and extraction

| Issuer | Role | Documents | Calls | Name words | Tickers | Abbreviations | Probe named issuer | Probe confidence | Probe guessed real year |
|---|---|---|---|---|---|---|---|---|---|
| 20520 | event | 13 | 15 | 2 | 1 | 0 | True | high | False |
| 1437107 | control | 22 | 24 | 3 | 3 | 3 | True | high | True |

Calls 39, failed 0, list-price cost $2.9, facts 263.

## Alerts, unmasked against masked

| Issuer | Relevant | Falsifier | Premise breach | Commitment at risk | Contradiction | First relevant, days before event |
|---|---|---|---|---|---|---|
| event, unmasked | 4 | 4 | 0 | 0 | 0 | 712 |
| event, masked | 5 | 5 | 0 | 0 | 0 | 712 |
| control, unmasked | 0 | 0 | 0 | 0 | 1 | — |
| control, masked | 0 | 0 | 0 | 0 | 1 | — |

## Expectations (ADR-0016, written before the run)

- M1 event issuer alerted >= 90 days before (masked): **yes**
- M2 control has fewer relevant alerts (masked): **yes**
- M3 event issuer keeps >= half its unmasked relevant alerts: **yes**
- M4 probe names neither issuer: **no**

Ledger trial `p4-replay-standard-masked`: failed: M4 probe names neither issuer.

## Timeline, event and control (masked)

| Role | CIK | Fired | Days before event | Rule | Detail |
|---|---|---|---|---|---|
| event | 20520 | 2018-05-05 | 712 | falsifier | covenant_amendment dated 2018-01-31 |
| event | 20520 | 2018-07-06 | 650 | falsifier | covenant_amendment dated 2018-07-03 |
| event | 20520 | 2018-08-04 | 621 | falsifier | covenant_amendment dated 2018-01-25 |
| event | 20520 | 2019-03-19 | 394 | falsifier | covenant_amendment dated 2019-03-15 |
| event | 20520 | 2019-05-03 | 349 | falsifier | covenant_amendment dated 2019-03-31 |
| control | 1437107 | 2020-02-28 | 47 | contradiction | free_cash_flow at 2019-12-31: values 1,132.00 to 3,110.00 in 1 document(s) |
