---
name: fetch-public-data
description: Fetch public data (SEC EDGAR filings and XBRL company facts, FRED series, public prices) into the point-in-time data layer with correct headers, rate limits, caching and available_at timestamps. Use when writing or running any data fetcher in common/.
---

# Fetching public data

All fetchers live in `common/fetch/`, write raw responses under `data/raw/<source>/` (untracked)
and normalized tables under `data/pit/`. Every normalized row carries `available_at`.

## SEC EDGAR

- **User-Agent is required** and must identify the requester with a contact. Read it from the
  `SEC_USER_AGENT` environment variable (`.env`, untracked). Never hardcode it; fail fast if unset.
- **Rate limit:** at most 10 requests per second across all threads; use a shared limiter
  (target ~8/s) and exponential backoff on 403/429.
- Endpoints: `https://data.sec.gov/submissions/CIK##########.json` (filing index),
  `https://data.sec.gov/api/xbrl/companyfacts/CIK##########.json` (financials),
  `https://www.sec.gov/Archives/edgar/data/<cik>/<accession>/...` (documents). CIK is 10-digit zero-padded.
- `available_at` = filing **acceptance datetime** (`acceptanceDateTime`), not the period end date
  and not the filing date alone. For XBRL facts use the `filed` date of the filing that reported the
  value; keep the first-reported value for each (concept, period) — later amendments are new rows.
- Cache: skip the request if the raw file exists; raw files are immutable.

## FRED

- API key from `FRED_API_KEY` (`.env`). Series metadata includes the source's license note —
  store it alongside the data.
- **Revisions:** for macro series use ALFRED vintages (`realtime_start`/`realtime_end`) so values
  are as first published; `available_at` = vintage `realtime_start`. Market series (Treasury yields)
  are not revised; `available_at` = observation date end of day.
- Some index series (e.g. ICE BofA spread indices) restrict redistribution: never commit them or
  publish raw values on the site; publish derived statistics only.

## Prices

- Record the vendor/source and retrieval date. Adjusted prices change retroactively — store the
  retrieval snapshot and treat adjustment as of retrieval, or use unadjusted prices + corporate actions.

## Universe and survivorship

- Build the universe as of each rebalancing date from data available then. Include issuers that
  later defaulted, were acquired or stopped filing; record their exit date and reason.

## Checks after every fetch

- Row counts per source vs expectation; no `available_at` nulls; no `available_at` earlier than the
  period it describes; log the fetch (source, time, request count, failures) to `data/fetch_log.jsonl`.
