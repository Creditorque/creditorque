# 0010 — Bond data plan C: issuer-level credit panel (D1)

Status: accepted    Date: 20261120T0630

## Context
p1 needs a monthly credit return and a value factor per entity. The data must be public, free,
point in time, and obtainable within the build window (the p1 floor is a quintile sort tonight).
The `CreditPanel` interface (Design 03 §4) keeps the choice swappable later.

## Options
1. **A: ETF holdings history.** Real bonds, prices and weights. Funds publish today's holdings;
   a multi-year history means per-date downloads or web-archive snapshots with gaps, terms of use
   to check, and bond-to-issuer mapping by hand. Evaluated prices are smoothed (more autocorrelation,
   the p2 limit in ADR-0009 item 4). High schedule risk.
2. **B: public trade data.** Free public dissemination covers recent trades only; full history is
   licensed. Not obtainable for free at the needed depth.
3. **C: issuer-level model.** Rating-bucket index returns and spreads (FRED), fundamentals (SEC
   XBRL), equity prices. All free, scriptable, and with clear release times. The return is a proxy,
   not a bond return, so results are labelled "pipeline demonstration".

## Decision
Option C. It is the only option whose data is certain to exist, end to end, today. A and B fail on
availability, not on quality.

## Consequences
- `common` builds no `bond_panel`; p1 uses `IssuerPanel`; factors marked (A/B) in Design 03 §5 are
  dropped, and value uses market leverage and distance to default.
- p3 is unaffected; p5's catalog excludes bond spreads (review round 2, item 6).
- Risk to check at fetch time: if FRED's rating-bucket index history is shorter than the backtest,
  fall back to the long-history Moody's Aaa/Baa yield series and record it in the journal.
- Wrong if: the issuer proxy return barely varies across issuers in a rating bucket (the
  cross-section is then mostly equity noise). Revisit with plan A as a later upgrade.
