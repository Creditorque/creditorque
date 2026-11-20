# common — point-in-time data layer

Fetchers, cleaning and as-of storage shared by every module. Each record carries
`available_at`, the first moment the information could have been known.

- `pit.py` — `as_of`, `latest_as_of`, `assert_no_look_ahead`

Planned sources: SEC EDGAR (XBRL company facts, 10-K / 10-Q / 8-K / 424B text), FRED
(Treasury yields, credit spread indices), public equity prices.
