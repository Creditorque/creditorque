# p4 replay: pilot-issuer confound check

The extraction prompt was tuned on the five pilot issuers, which include the event issuer but not the control. Checks, no LLM call (Design 05 §7.1):

- Event-issuer relevant alerts from the documents the prompt was tuned on: 0 of 4.
- Yield, median per issuer:

| group | issuers | facts | documents | facts per document |
|---|---|---|---|---|
| other | 25 | 130.0 | 16.0 | 8.4 |
| pilot | 5 | 118.0 | 13.0 | 6.12 |

- Recall proxy for `covenant_amendment`: sentences in the extracted sections that mention an amendment or waiver of a credit agreement, facility, indenture or covenant (each distinct sentence once), and those stating a date from 2017-09-28 on (early enough to fire in the window). A keyword proxy: it bounds a miss, it does not measure recall.

| cik | role | pilot | amend_sentences | amend_sentences_in_window | covenant_amendment_facts | falsifier_alerts |
|---|---|---|---|---|---|---|
| 1437107 | control | False | 6 | 0 | 0 | 0 |
| 20520 | event | True | 46 | 20 | 13 | 4 |
| 6769 | other | False | 1 | 0 | 0 | 0 |
| 18926 | other | False | 56 | 13 | 9 | 4 |
| 45012 | other | True | 0 | 0 | 0 | 0 |
| 72207 | other | False | 5 | 0 | 1 | 1 |
| 87347 | other | False | 0 | 0 | 0 | 0 |
| 101778 | other | False | 38 | 6 | 1 | 1 |
| 101830 | other | False | 65 | 16 | 10 | 8 |
| 314808 | other | False | 24 | 5 | 9 | 6 |
| 732712 | other | False | 0 | 0 | 1 | 0 |
| 732717 | other | True | 24 | 10 | 3 | 3 |
| 732834 | other | False | 0 | 0 | 0 | 0 |
| 773910 | other | False | 7 | 4 | 2 | 2 |
| 797468 | other | False | 26 | 9 | 4 | 2 |
| 821189 | other | True | 0 | 0 | 0 | 0 |
| 895126 | other | False | 25 | 15 | 4 | 3 |
| 1001082 | other | False | 4 | 4 | 2 | 1 |
| 1090012 | other | False | 5 | 2 | 2 | 1 |
| 1091667 | other | False | 17 | 6 | 2 | 2 |
| 1105705 | other | False | 2 | 2 | 0 | 0 |
| 1157806 | other | False | 7 | 3 | 5 | 3 |
| 1166691 | other | False | 20 | 8 | 4 | 3 |
| 1308161 | other | False | 36 | 15 | 5 | 5 |
| 1400891 | other | False | 8 | 2 | 3 | 4 |
| 1451505 | other | False | 18 | 4 | 4 | 4 |
| 1560385 | other | False | 8 | 0 | 1 | 1 |
| 1570585 | other | True | 33 | 5 | 3 | 3 |
| 1609253 | other | False | 20 | 10 | 9 | 5 |
| 1702780 | other | False | 56 | 15 | 1 | 1 |
