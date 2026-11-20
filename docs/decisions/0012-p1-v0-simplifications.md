# 0012 — p1 v0 simplifications to Design 03

Status: accepted    Date: 20261120T1030

## Context
Design 03 §6 specifies quintiles within duration terciles, costs of 20 bps (IG) and 50 bps (HY),
and an exit rule (last price, else 40 % recovery). The v0 build had to fit p2's cost check (one
cost rate) and the data at hand (no ratings history, no exit reasons). The deviations were written
into Design 03 §12 and committed (214cc92) before any backtest ran; the quant review asked for a
decision record because the ledger hypotheses do not mention them.

## Options
1. Build the full §6 spec before the first run (per-name costs need a p2 change; the exit rule
   needs exit reasons from 8-K and Form 15).
2. Run v0 with stated simplifications, report them with every result, and count any later run
   with the full spec as new trials.

## Decision
Option 2. v0: plain quintiles on excess returns over duration-matched Treasuries (no terciles);
flat 30 bps one way (IG/HY blend by the 75 % IG share, rounded up); a held position with no next
return is booked at 0 (bonds: default events are in the panel; 3–5 % of held positions have no
return); financials excluded; sectors and tickers as of retrieval.

## Consequences
- The flat cost under-charges high-yield-heavy legs (value Q5) and over-charges IG-heavy ones.
- Booking a missing exit return at 0 understates losses of defaulted names held without a
  default-event return: a short Q1 leg gains less than it should, a long leg loses less.
- Current SIC codes put sectors slightly ahead of time; current tickers bias plan C (p2 FAIL).
- A rerun with terciles, per-rating costs, or the exit rule is a new family, registered first.
- Wrong if: a rerun with the full spec changes the sign of any bond gross Q5 − Q1 result.
