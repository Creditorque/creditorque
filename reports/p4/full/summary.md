# p4 extraction, 30 issuers

Template `p4_section_facts v3`, model claude-sonnet-5-5; documents known at 2020-04-15 (ADR-0013).

Replay event (ADR-0013 rule): issuer 20520, 8-K Item 1.03 filed 2020-04-15; control issuer 1437107. Documents: the 24 months before it.

| Measure | Value |
|---|---|
| Issuers | 30 |
| Documents | 612 |
| Sections found / looked for | 648 / 668 |
| Sections cut at the length cap | 28 |
| LLM calls (failed) | 648 (0) |
| Median seconds per call | 5.1 |
| Cost at list price, USD | 31.39 |
| Items returned | 4224 |
| Items dropped, quote not found | 81 (1.9%) |
| Items kept whose value is not in the quote (flagged) | 71 |
| Items kept, by kind | {'debt_instruments': 1636, 'events': 1291, 'metrics': 984, 'commitments': 232} |

| Form | Documents | Sections found / looked for |
|---|---|---|
| 10-K | 56 | 104 / 112 |
| 10-Q | 171 | 159 / 171 |
| 8-K | 385 | 385 / 385 |
