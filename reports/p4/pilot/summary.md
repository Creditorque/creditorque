# p4 extraction pilot

Template `p4_section_facts v3`, model claude-sonnet-5-5; documents known at 2019-06-30 (ADR-0013).

| Measure | Value |
|---|---|
| Issuers | 5 |
| Documents | 10 |
| Sections found / looked for | 15 / 15 |
| Sections cut at the length cap | 0 |
| LLM calls (failed) | 15 (0) |
| Median seconds per call | 5.6 |
| Cost at list price, USD | 0.54 |
| Items returned | 143 |
| Items dropped, quote not found | 0 (0.0%) |
| Items kept whose value is not in the quote (flagged) | 2 |
| Items kept, by kind | {'debt_instruments': 53, 'metrics': 46, 'events': 35, 'commitments': 9} |

| Issuer (CIK) | Form | Sections found | Missing |
|---|---|---|---|
| 732717 | 10-K | liquidity, debt_note | — |
| 732717 | 10-Q | liquidity | — |
| 1570585 | 10-K | liquidity, debt_note | — |
| 1570585 | 10-Q | liquidity | — |
| 20520 | 10-K | liquidity, debt_note | — |
| 20520 | 10-Q | liquidity | — |
| 45012 | 10-K | liquidity, debt_note | — |
| 45012 | 10-Q | liquidity | — |
| 821189 | 10-K | liquidity, debt_note | — |
| 821189 | 10-Q | liquidity | — |
