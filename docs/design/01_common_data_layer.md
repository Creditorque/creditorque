# Design 01 — `common`: point-in-time data layer

Status: prototype v0.3 (20261120): FRED, prices, XBRL and universe built; see §13 for what differs from this draft · v0.2 (20261119T2122) revised after self-critique rounds 1–3 ([reviews](reviews/README.md)) · Depends on: nothing · Used by: every module

## In plain words

**What it does:** downloads public data (SEC filings, interest rates and macro series from FRED,
stock prices) and stamps every row with `available_at`, the first moment anyone could have known
it. Nothing is overwritten: when a company corrects a number, the correction is a new row with its
own date. Every other module asks this layer one question: *what was known on date X?*

**Why:** the most common way a backtest lies is by using the future without noticing, for example a
strategy "trading" in January on a revenue figure published in late February. Doing the
time-keeping once, in one place, makes every module above it honest by default.

**Analogy:** a newspaper archive. You read the paper as it was printed that morning, not a later
edition with the corrections.

## 1. Purpose

Give every module the same answer to "what was knowable at time `t`?". The data layer fetches
public data, stamps every row with `available_at`, stores it immutably, and serves as-of views.
If this layer is right, look-ahead bias can only enter through code that bypasses it, and the
p2 look-ahead check catches that.

## 2. Scope

| Minimum | Stretch |
|---|---|
| EDGAR submissions index, XBRL company facts, filing documents on demand | Full-text section splitter for 10-K / 10-Q (shared with p4) |
| FRED / ALFRED series with vintages | Vintage-aware revisions report |
| Equity prices snapshot (one public source) | Second source and reconciliation |
| Point-in-time universe table with exits | Corporate actions table |
| Shared LLM wrapper with disk cache (`common/llm.py`) | Cost and latency dashboard |
| Fetch log and post-fetch checks | |

**Non-goals:** a database server, streaming ingestion, licensed vendor data.

## 3. Storage layout

```mermaid
flowchart TD
    subgraph Sources["Public sources"]
        E["SEC EDGAR<br/>filings + XBRL"]
        F["FRED / ALFRED<br/>rates, spreads, macro"]
        P["Public prices"]
    end
    H["fetch/http.py<br/>User-Agent · rate limit · retry"]
    R[("data/raw/<br/>immutable responses")]
    N["normalize.py<br/>stamp available_at"]
    T[("data/pit/*.parquet<br/>point-in-time tables")]
    A["pit.as_of / latest_as_of"]
    M["p1 · p2 · p3 · p4 · p5"]
    L[("data/fetch_log.jsonl")]

    E --> H
    F --> H
    P --> H
    H --> R
    H --> L
    R --> N --> T --> A --> M
```

Directory layout:

```text
data/                      (untracked)
  raw/<source>/...         immutable raw responses, path derived from the request
  pit/<table>.parquet      normalized point-in-time tables
  llm_cache/<task>.jsonl   cached LLM responses
  ledger/                  p2 experiment ledger
  fetch_log.jsonl          one line per fetch run
```

Raw files are never modified. Normalized tables are rebuilt from raw files by a deterministic
`normalize` step, so a schema change never requires re-fetching.

## 4. Tables

All timestamps are tz-aware UTC. `available_at` is non-null in every table.

| Table | Key | Main columns | `available_at` |
|---|---|---|---|
| `filings` | `doc_id` | `issuer_id`, `form`, `filed_date`, `accepted_at`, `period_of_report`, `primary_doc_url` | `accepted_at` |
| `xbrl_facts` | (`issuer_id`, `concept`, `unit`, `period_start`, `period_end`, `doc_id`) | `value`, `form`, `fy`, `fp`, `first_reported` | acceptance time of `doc_id` |
| `macro_series` | (`series_id`, `obs_date`, `realtime_start`) | `value`, `realtime_end`, `license_note` | see Design 00 §2 |
| `prices` | (`ticker`, `date`, `snapshot_id`) | `close`, `adj_close`, `volume`, `source`, `retrieved_at` | `date` 16:00 ET |
| `security_master` | (`ticker`, `valid_from`) | `issuer_id`, `valid_to`, `exchange` | `valid_from` |
| `universe` | (`issuer_id`, `entry_at`) | `exit_at`, `exit_reason` (default, acquired, deregistered, other), `sector` | `entry_at` |
| `bond_panel` (plan A only) | (`bond_id`, `as_of_date`) | `issuer_id`, `coupon`, `maturity`, `price`, `yield`, `duration`, `rating_bucket`, `weight` | as-of + 1 business day 09:00 ET |

```mermaid
erDiagram
    UNIVERSE ||--o{ FILINGS : "issuer_id"
    FILINGS ||--o{ XBRL_FACTS : "doc_id"
    SECURITY_MASTER }o--|| UNIVERSE : "issuer_id"
    SECURITY_MASTER ||--o{ PRICES : "ticker + validity"
    UNIVERSE ||--o{ BOND_PANEL : "issuer_id (plan A)"
    UNIVERSE {
        string issuer_id
        timestamp entry_at
        timestamp exit_at
        string exit_reason
    }
    FILINGS {
        string doc_id
        string form
        timestamp accepted_at
    }
    XBRL_FACTS {
        string concept
        date period_end
        float value
        bool first_reported
    }
```

**XBRL first-reported rule.** For each (`issuer_id`, `concept`, `period_end`) the row from the
earliest filing gets `first_reported = True`. Amended values are separate rows with their own
`available_at`. A backtest at time `t` sees the latest value with `available_at <= t`, which is the
value the market saw then, not the restated one.

## 5. Components and API

```
common/
  pit.py          as_of, latest_as_of, assert_no_look_ahead          (exists)
  store.py        read_table(name) / write_table(name, df) with schema validation
  schemas.py      column → dtype maps and required columns per table
  calendar.py     business days (NYSE), month-end decision times, next_trading_close(t)
  universe.py     universe_as_of(t) -> DataFrame
  fetch/
    http.py       session with User-Agent, shared rate limiter, retry with backoff, raw-file cache
    edgar.py      submissions(cik), companyfacts(cik), document(cik, accession, name)
    fred.py       series(series_id, vintages=bool)
    prices.py     daily_prices(tickers, start, end) -> snapshot
  normalize.py    raw → pit tables
  llm.py          call(task, template, inputs, schema) -> validated dict (see §7)
```

Key signatures:

```python
def read_table(name: str, columns: list[str] | None = None) -> pd.DataFrame
def write_table(name: str, df: pd.DataFrame) -> None          # validates schema, atomic replace
def universe_as_of(t: pd.Timestamp) -> pd.DataFrame          # entry_at <= t < exit_at (or open)
def decision_times(start, end, freq="M") -> pd.DatetimeIndex  # month-end 21:00 UTC
def next_trading_close(t: pd.Timestamp) -> pd.Timestamp       # execution time for a decision at t
```

## 6. Fetching rules

- **EDGAR:** `SEC_USER_AGENT` from the environment; fail at import time of the fetcher if unset.
  A process-wide token bucket at 8 requests/second (limit is 10). Backoff on 403/429:
  1 s, 2 s, 4 s, then fail that request and log it. CIKs zero-padded to 10 digits.
- **FRED:** `FRED_API_KEY` from the environment. Macro series fetched with all vintages; market
  series fetched as current values. The series' license note is stored in `macro_series`.
  Series with redistribution limits are flagged `restricted = True`; exporters refuse to write
  their raw values to `site/` or `reports/`.
- **Prices:** each pull is a snapshot with `snapshot_id` and `retrieved_at`. Adjusted closes are
  treated as known at `retrieved_at` (they change retroactively); signals use unadjusted closes
  plus splits where it matters.
- **Bulk files first.** The SEC publishes nightly bulk archives of all company facts and all
  submissions indexes. Universe construction needs fundamentals for several thousand candidate
  filers; one bulk download replaces thousands of API calls and removes rate-limit risk. Per-company
  API calls are used only for updates and for filing documents.
- **Idempotency:** a request whose raw file exists is not re-sent. `--refresh` overrides for
  endpoints that change (submissions index).

## 7. LLM wrapper (`common/llm.py`)

One function used by p3, p4, p5:

```python
def call(task: str, template: Template, inputs: dict, schema: dict, *, model: str | None = None) -> dict
```

1. `call_id = sha256(template.name, template.version, canonical_json(inputs), canonical_json(schema))`.
2. If `data/llm_cache/<task>.jsonl` has `call_id`, return the cached `output` (no subprocess).
3. Otherwise run `claude -p --output-format json` with the rendered prompt; parse; validate
   against `schema` (jsonschema subset: types, required, enums, string length).
4. On invalid output retry once with the validation error appended; on second failure store a
   record with `status = "invalid"` and raise `LLMOutputError`.
5. Append `{call_id, task, template, template_version, inputs_digest, output, status, created_at, latency_s}`.

Source spans: any schema with a `quote` field is checked by `verify_quote(doc_text, quote)`
(whitespace-normalized exact match). Failed quotes mark the item `unverified`; downstream
modules drop unverified items by default.

## 8. Universe construction (shared by p1, p3)

Candidates: US issuers with SEC filings, an equity listing, and reported long-term debt
(`LongTermDebt` or `LongTermDebtNoncurrent` > 0 in XBRL). At each month end the eligible set is
those with a 10-K or 10-Q accepted in the previous 15 months. Ranking for the 500-name cap uses
total debt as of that month end (point in time), so the universe changes over time.

Exits are recorded from filing behaviour: Form 15 (deregistration), 8-K Item 1.03 (bankruptcy),
Item 2.01 completion of acquisition as target, or no periodic filing for 15 months. Issuers
that exit stay in history up to `exit_at` — this is what prevents survivorship bias.

## 9. Validation

- Unit tests: `as_of` boundaries (exist); first-reported XBRL selection; calendar month ends and
  holidays; universe membership on dates before and after an exit; cache key stability for `llm.call`.
- Post-fetch checks (logged, fail the run on violation): no null `available_at`; no
  `available_at < period_end` for XBRL facts; row counts within ±20 % of the previous fetch.
- A tiny fixture dataset under `tests/fixtures/` (synthetic, not real filings) for offline tests.

## 10. Limitations

- Acceptance time is when the SEC received the filing; dissemination can lag by minutes. Daily
  and monthly decisions are unaffected.
- XBRL coverage starts in 2009–2011 depending on filer size; earlier history is not available.
- Free price sources often drop tickers after delisting, so the issuers that defaulted or were
  acquired, exactly the ones that matter for survivorship, may lack equity history. Every run
  reports price coverage split by exit status (still listed / exited); if coverage of exited
  issuers is materially lower, equity-based factors are flagged as survivorship-exposed in the report.
- The price source is a public endpoint without a service-level guarantee; snapshots make runs
  reproducible but not independently verifiable.
- Exit reasons inferred from filings miss private-market restructurings that produce no 8-K.

## 11. Open decisions

- D1 (Design 00) decides whether `bond_panel` exists.
- Price source: chosen during the data check; recorded in `data/README.md`.

## Why these choices

Each choice below is argued from what is fundamentally true about the problem, not from habit.
Where a number is a convention, the row says so and says what it trades off. "Revisit if" names
the evidence that would change the choice; a change goes in the journal and, for real
alternatives, a decision record.

| Choice | Reasoning from first principles | Revisit if |
|---|---|---|
| Store every response raw and immutable; normalize separately | Restatements and revisions mean "the data" changes over time. Only the original response proves what was known at fetch time, and keeping it lets normalization bugs be fixed by re-running, not re-fetching. | Storage becomes a constraint (it will not at this scale). |
| SEC bulk archives before per-company API calls | Universe construction needs several thousand filers. One bulk file replaces thousands of requests, so the rate limit and partial failures stop mattering. | The bulk archives change format or lose history. |
| 8 requests per second against a limit of 10 | Headroom: the limit is enforced per client across all processes, and retries arrive in bursts. 20 % headroom avoids being blocked for the cost of a slightly slower first fetch. | The SEC changes its limit. |
| Eligible if a 10-K or 10-Q was accepted in the last 15 months | An annual filer files once a year and may file up to about 3 months late; 12 + 3 months keeps genuine filers in and drops companies that stopped reporting. | Many genuine issuers are dropped (a sign the grace period is too short). |
| Universe ranked by total debt at each month end | The question is about credit, so size is measured by debt, not equity; ranking at each date (not today) keeps the universe point in time. | Plan A/B data allows ranking by bonds outstanding directly. |
| Exits recorded from filing behaviour | Free price sources drop delisted names, so price data cannot tell who left. Filings (Form 15, bankruptcy 8-K, acquisition 8-K, silence) record the exit at the time it was public. | A licensed source with delisting records is available. |
| Exact quote match for every LLM-extracted item | The main failure of an LLM extractor is a plausible fact that is not in the text. A mechanical string match removes fabricated items at no cost; misreadings that do quote real text are left to the hand audit. | The match rejects many correct items for formatting reasons (then normalize more, never loosen to fuzzy match silently). |

## 13. Prototype v0.3: what was built and what differs

Built: `env.py`, `store.py`, `calendar.py`, `fetch/{http,fred,prices,edgar}.py`, `xbrl.py`,
`universe.py`, `bonds.py`, `cusip_map.py`, `fetch/{osbap,form13f}.py`, `run.py`
(`uv run python -m common.run [--step …]`). Bonds: plan C (ADR-0010) plus the open-source TRACE
panel as `bond_returns` and `issuer_cusip_map` (ADR-0011).

| Draft said | Prototype does | Why |
|---|---|---|
| FRED via API key, ALFRED vintages | Public CSV endpoint, no key; market series only (Treasury yields, Moody's Aaa/Baa yields), so no vintages are needed | p1 under plan C uses no revised macro series. ICE BofA series on FRED keep only 3 years, so they are not used |
| `available_at` of an XBRL fact = acceptance time | End of the filing date (23:59:59 ET) | The bulk archive has filing dates only. Acceptance is never later than that, so the stamp is late by at most a day: conservative (ADR-0003) |
| Universe table with entry/exit intervals and exit reasons | Monthly membership snapshots (`decision_at`, `cik`, `total_debt`, `rank`, `last_filed_at`) | A snapshot per month is point in time by construction. Exit reasons (Form 15, 8-K items) are in the backlog |
| `security_master` with validity intervals | Current ticker, name and SIC per CIK, as of retrieval | Free sources give current tickers only; exited issuers often have none (coverage is reported) |
| Bulk submissions archive | Per-company submissions for universe members only | About 1,000 requests instead of a 1.6 GB file |
| Eligible if a periodic filing in the last 15 months | Also needs a complete debt total (`LongTermDebt`, or noncurrent + current of the same date) from a balance sheet at most 15 months old | An issuer that keeps filing but stopped tagging debt would otherwise be ranked on years-old debt |
| Total debt from `LongTermDebt`, else noncurrent + current | Ranked fallback tag lists for total, noncurrent and current debt (`xbrl.DEBT_*`) | Filers tag the same quantity differently; one of the largest issuers used only `LongTermNotesPayable` and was missing from the universe |
| Candidates: every filer with debt | Issuers whose reported debt reached \$100 M at least once | Smaller table; an issuer below that can't rank in the top 500. The build reports months where the cut could bind |
| Prices from one public source | Yahoo's public chart endpoint, daily, dated snapshots | A second source showed a bot check; that check is not bypassed |
| `bond_panel` from ETF holdings (plan A) | `bond_returns` from the open-source TRACE panel (monthly, Aug 2002 – Mar 2025); `available_at` = next trading day 09:00 ET after the month end | Real traded returns at no cost (ADR-0011). Forward return is `ret_vw_bgn`, which starts after the decision |
| Issuer CUSIP to CIK (not planned) | Name match through Form 13F data sets and SEC current and former names; a CIK wins a CUSIP only with ≥ 80 % of all reports for it and only if it is the sole CIK matched; former names dropped before 2013 are not used; share-class words are stripped from names | No free official CUSIP–CIK table. Stray names typed by 13F filers made a "single match" rule drop large issuers (29 % coverage). Counting all reports keeps a subsidiary's bonds from going to its parent. Hand audit of 50 random links: 5 wrong (old former names, two CIKs sharing a name); after the two rules a fresh sample of 50 had 0 wrong. 729 CIKs linked |
| Unadjusted closes plus splits | `close_raw`: the as-traded price, rebuilt as the split-adjusted close times all later split ratios from the split events the endpoint returns; `close` and `adj_close` are for ratios only | The free endpoint returns adjusted series. Later splits only undo an adjustment made after the fact, so `close_raw` is the price printed that day; market cap uses it |

## 12. Glossary

| Term | Definition | Plain language |
|---|---|---|
| SEC EDGAR | The SEC's public database of company filings | Where US public companies' official reports live |
| 10-K / 10-Q / 8-K | Annual report / quarterly report / current report on a material event | Yearly report, quarterly report, "something important happened" notice |
| Form 15 | Notice that a company is deregistering its securities | The company stops public reporting |
| XBRL | Machine-readable tagging of financial statement values in filings | The spreadsheet hidden inside each filing |
| Company facts API | SEC endpoint returning every XBRL value a company has filed | All of a company's reported numbers in one JSON |
| Acceptance datetime | Time the SEC accepted a filing | The official "received" timestamp |
| Restatement / amendment | A later filing that changes previously reported values | The company corrects old numbers |
| First-reported value | The value as originally filed, before any restatement | What the market saw at the time |
| FRED / ALFRED | Federal Reserve Bank of St. Louis data service / its archive of past data versions | Economic data, and what that data looked like on each past date |
| Vintage | A version of a data series as published on a given date | The data as it read on that day |
| Survivorship bias | Testing only on entities that still exist today | Ignoring the companies that went bust |
| Universe | The set of entities eligible for a strategy at a given date | Which issuers we are allowed to pick from that month |
| Rate limiter (token bucket) | A mechanism that caps requests per second | Polite pacing so the SEC does not block us |
| Exponential backoff | Retrying after waits that double each time | Wait 1 s, 2 s, 4 s before giving up |
| Idempotent fetch | A fetch that has no extra effect when repeated | Re-running never downloads twice |
| Parquet | Columnar file format for tables | A compact, fast table file |
| Snapshot | A copy of data as retrieved at one time | A photo of the data on download day |
| Cache key / hash | A fixed-length fingerprint of the inputs, used to look up a stored result | Same question → same stored answer |
| Data plan A / B / C | The three candidate sources for bond-level history (Design 00 §8, D1) | Which bond data we can actually get |
| ETF holdings file | A fund's published list of the bonds it holds, with prices and weights, as of a date | A bond fund's shopping list, published daily or monthly |
| CUSIP / issuer CUSIP | 9-character bond identifier; its first 6 characters identify the issuer | A bond's ID number; the first part names the company |
| Form 13F | Quarterly report of US equity holdings by large investment managers | Big funds' holdings lists, which also name each security's issuer |
| TRACE | FINRA's reporting system for US corporate bond trades | The official record of bond trades |
| Snapshot membership | The universe stored as one list of members per month end | Each month's list is what we knew that month |
| tz-aware UTC | Timestamps stored with an explicit time zone, normalized to UTC | Every time carries its time zone, so no mix-ups |
