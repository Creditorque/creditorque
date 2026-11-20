# p4 extraction precision (agent-labelled)

Template `p4_section_facts v3`. 30 kept items per kind, drawn at random (seed 20261120) from the 25 issuers the template was not tuned on. Labelled by two independent LLM agents with a written guide (ADR-0014), not by people; a row counts only where both agree, a disagreement is counted as unclear.

Labeller agreement: 90.0% of rows.

Floor (every unclear row counted as wrong): 92 / 120 = 0.767.

| Kind | Labelled | Correct | Precision | Wilson 95 % | Unclear |
|---|---|---|---|---|---|
| commitments | 23 | 23 | 1.0 | 0.857 to 1.000 | 7 |
| debt_instruments | 21 | 19 | 0.905 | 0.711 to 0.973 | 9 |
| events | 25 | 23 | 0.92 | 0.750 to 0.978 | 5 |
| metrics | 29 | 27 | 0.931 | 0.780 to 0.981 | 1 |
| all | 98 | 92 | 0.939 | 0.873 to 0.972 | 22 |
