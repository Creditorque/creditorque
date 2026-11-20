# Design self-critique, round 2: feasibility

Lens: about 18 working hours, free public data, an LLM called through a subscription CLI. Which
parts of the design would not finish, or would finish on data that quietly breaks a promise?

| # | Finding | Severity | Change | Where |
|---|---|---|---|---|
| 1 | Universe construction needs fundamentals for several thousand filers; per-company API calls at 8/s are slow and fragile. | major | Use the SEC nightly bulk archives for company facts and submissions. | Design 01 §6 |
| 2 | Free price sources often lack delisted tickers, so defaulted and acquired issuers lose equity history: survivorship bias re-enters through the equity factors. | major | Coverage reported by exit status; equity factors flagged when exited-issuer coverage is low. | Design 01 §10 |
| 3 | Classifying every 8-K with the LLM is tens of thousands of calls. | blocking | Rules for standard redemption notices; LLM only for the ambiguous remainder. | Design 04 §3 |
| 4 | p4 extraction had no call budget; one call per task per section would be ~4× the estimate. | major | One combined schema per section; ~840 calls for 30 issuers, ~70 min; re-estimated after the pilot. | Design 05 §5 |
| 5 | No module stated its external-call or runtime budget, so overruns would surface late. | major | Budget table per module, re-measured at each pilot. | Design 00 §7.1 |
| 6 | p5's feature catalog silently assumed bond spreads exist; under plan C they do not. | minor | Catalog depends on D1, and the generator is told which fields exist. | Design 06 §4 |

Considered and kept:
- p4 before p3 in the build order, although p3 labels do not depend on p4: p4's extraction runs
  overnight unattended, so starting it earlier uses idle time.
- 500 names rather than fewer: the bulk archives make the size nearly free for fundamentals; the
  binding constraint is price coverage, which is now measured.
