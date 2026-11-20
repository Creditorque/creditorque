# Data sources

Public sources only. Raw files live in `data/` (untracked) and are never redistributed; reports
and the site show derived statistics only.

| Source | Used for | Access | Notes |
|---|---|---|---|
| SEC EDGAR company-facts bulk archive | Fundamentals (`xbrl_facts`), universe | Free; contact User-Agent required | `available_at` = end of filing date (Design 01 §13) |
| SEC submissions indexes | Names, former names, SIC, current tickers | Free; same User-Agent | |
| SEC EDGAR full-text search (`efts.sec.gov`) | p3 candidate redemption and tender 8-Ks (ADR-0021) | Free; same User-Agent and rate limit | Hits carry accession, CIK, filing date and 8-K items; responses cached per query |
| SEC Form 13F data sets | Issuer CUSIP → name, for the CUSIP–CIK match | Free | One fourth-quarter set per year, 2013–2025 |
| FRED (public CSV endpoint) | Treasury yields, Moody's Aaa/Baa yields | Free, no key | ICE BofA series not used (3-year history, redistribution limits) |
| Yahoo public chart endpoint | Daily equity and ETF prices | Free, no service guarantee | Adjusted as of retrieval; ratios only are point in time |
| Open Source Bond Asset Pricing, monthly panel (public beta) | Real bond returns (`bond_returns`, ADR-0011) | Free download; no license stated | Cite below. Aug 2002 – Mar 2025 |

## Citation

Dickerson, A., Robotti, C., & Rossetti, G. (2026). *The Corporate Bond Factor Replication Crisis:
A New Protocol.* Working Paper. Data from the Open Source Bond Asset Pricing site.
