# 0011 — Add real bond returns from the open-source TRACE panel (amends 0010)

Status: accepted    Date: 20261120T0745

## Context
ADR-0010 chose plan C (issuer-level modelled returns) because no free bond-return history was
known. A free one exists: the Open Source Bond Asset Pricing monthly panel, built by academic
authors from TRACE trades (Aug 2002 – Mar 2025, 53,389 bonds, 7,839 issuers). It includes default
returns, duration-matched Treasury returns, spreads, durations and an investment-grade flag. It
has no CIK, only 6-digit issuer CUSIPs. The site states no license; the README says no proprietary
data is distributed and asks for a citation.

## Options
1. **Keep plan C only.** Simple; every result stays a modelled proxy.
2. **Replace plan C with the panel.** Real returns, but issuers without matched bonds (46 % of
   universe-months) would drop out, and the end date (Mar 2025) cuts the sample.
3. **Add the panel beside plan C.** `BondPanel` on matched issuers, `IssuerPanel` for all; p1
   reports both, and the comparison tests the proxy.

## Decision
Option 3. Issuer CUSIPs are linked to CIKs by name through SEC Form 13F data sets and SEC
current and former names. A CIK gets a CUSIP only when ≥ 80 % of all 13F reports for that
CUSIP carry its name; otherwise the CUSIP is dropped. The forward return
is `ret_vw_bgn` (first trade of the next month to its last), which starts after the month-end
decision; `ret_vw` starts up to five sessions before it and is kept for comparison only.

## Consequences
- Coverage: 822 CIKs matched; 54 % of universe-months (Aug 2010 – Mar 2025) have bond returns.
  Unmatched are mostly stockless subsidiaries and agencies.
- p1's bond sample ends in Mar 2025; plan C continues to the present.
- The raw panel is never committed or published; reports cite the authors.
- The panel's bond filters were applied by its authors in 2025 (a vintage, not point in time).
- Wrong if: the name match is materially wrong (spot checks pass; a hand audit of 50 random
  matches is in the backlog), or plan C and bond results disagree in sign (then plan C is
  reported as failed, not tuned).
