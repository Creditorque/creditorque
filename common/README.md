# common — point-in-time data layer

Fetchers, storage and as-of views shared by every module. Every row carries `available_at`,
the first moment the information could have been known. Design: `docs/design/01_common_data_layer.md`.

Reproduce: `uv run python -m common.run` (all steps) or `--step fred|edgar|universe|master|prices`.
EDGAR steps need `SEC_USER_AGENT` (name and contact) in `.env`.

| Module | What |
|---|---|
| `pit.py` | `as_of`, `latest_as_of`, `assert_no_look_ahead` |
| `calendar.py` | NYSE trading days, month-end `decision_times`, `next_trading_close` |
| `store.py` | `read_table` / `write_table` for `data/pit/*.parquet` (required columns, no null `available_at`) |
| `fetch/http.py` | Cached, rate-limited GET with backoff; `data/fetch_log.jsonl` |
| `fetch/fred.py` | Treasury and Moody's Aaa/Baa yields (`macro_series`) |
| `fetch/prices.py` | Daily prices as dated snapshots (`prices`) |
| `fetch/edgar.py` | Company-facts bulk archive; per-company submissions (`security_master`); filing index (8-K items, `available_at`), filing documents and exhibits |
| `text.py` | Filing HTML to visible plain text (`html_to_text`), shared by p3 and p4 |
| `llm.py` | The one LLM entry point: `claude -p` with a JSON Schema, content-hash cache in `data/llm_cache/`, one retry |
| `xbrl.py` | Company facts → `xbrl_facts` (first-reported flag, restatements as rows) |
| `universe.py` | Top 500 issuers by debt at each month end (`universe`) |
| `bonds.py` | Open-source TRACE monthly panel → `bond_returns` (ADR-0011) |
| `cusip_map.py` | Issuer CUSIP → CIK by name (`issuer_cusip_map`) |
| `fetch/osbap.py`, `fetch/form13f.py` | Bond panel download; 13F issuer names |

