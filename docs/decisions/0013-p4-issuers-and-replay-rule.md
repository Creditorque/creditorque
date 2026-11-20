# 0013 — p4 issuers, sectors (D2), pilot set and replay-event rule

Status: accepted    Date: 20261120T0830

## Context
Design 05 left open D2 (the two sectors) and the rule that picks the replay event. Both must be
fixed before any extraction or replay runs, or the demo can be steered toward a flattering case.
The data layer has the monthly universe of the 500 largest debt issuers (2010-08 on) and each
issuer's EDGAR filing index, whose 8-K rows list item numbers.

## Options
1. Sectors from the latest universe (2026-10), replay on a recent event. Recent filings are
   inline XBRL and easy to parse, but few in-scope issuers have had a credit event since.
2. Sectors and issuers fixed from the universe at a past date, replay inside a stated window after
   it. Issuers are chosen without knowing which of them later failed (point in time), at the cost
   of older filing formats.
3. Pick a well-known default and the issuers around it. Most vivid; pure selection bias.

## Decision
Option 2.

- **Sectors (D2):** SIC major groups 48 (communications: telecom, cable, broadcasting) and 13
  (oil and gas extraction): both carry high leverage and refinance often.
- **Issuers:** at the universe decision date of 2019-06 (end of June 2019), the 15 largest issuers
  by total debt in each sector, after dropping an issuer whose total debt equals that of a
  larger issuer in the same sector (a subsidiary reporting its parent's consolidated debt).
  30 issuers. The universe uses only data available at that date.
- **Pilot:** the 30 issuers sorted by universe rank; positions 1, 7, 13, 19, 25 (every sixth).
  Documents known at 2019-06-30: the latest 10-K and the latest 10-Q.
- **Replay event:** the earliest 8-K reporting Item 1.03 (bankruptcy or receivership) filed by
  one of the 30 issuers between 2019-07-01 and 2021-06-30. Ties: earlier acceptance time.
- **Control issuer:** the issuer in the same sector, with no Item 1.03 8-K in the window, whose
  2019-06 universe rank is closest to the event issuer's (ties: the larger issuer).
- **If no issuer has an Item 1.03 8-K in the window,** the replay is reported as "no event under
  the rule"; the rule is not widened after looking.

## Consequences
- Honest limit on selection: the sectors and the 2019–2021 window were chosen knowing that 2020
  brought many defaults in energy and some in telecom. Within that choice the event is fixed by
  the rule. The replay can therefore show *that* alerts fired with evidence and lead time versus a
  control; it cannot estimate how often such alerts precede defaults.
- Item 1.03 misses distressed exchanges and missed payments that never reach bankruptcy; it was
  chosen because it is mechanical and checkable from the filing index.
- SIC codes are as retrieved in 2026, not as of 2019 (the same limit as ADR-0012).
- 2018–2019 filings are mostly HTML without inline XBRL; some large filers put MD&A and the
  financial statements in an Exhibit 13 instead of the 10-K body. The pilot measures how often
  sections are found.
- Wrong if: the pilot finds the needed sections in fewer than half of the pilot documents; then
  the document window moves later and a superseding record states why.
