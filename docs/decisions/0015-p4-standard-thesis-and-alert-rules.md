# 0015 — p4 standard thesis, alert rules and replay expectations (pre-registered)

Status: accepted    Date: 20261120T0936

## Context
Design 05 §6–7 asks for theses written by an analyst and alert rules over the fact store, then
a replay of the ADR-0013 event against a control issuer. No person writes theses in this
prototype, and the assistant that would write one for the event issuer may already know how the
event ended. A thesis written for that one issuer could be tuned to fire, knowingly or not.

## Options
1. A thesis per issuer, written by the assistant. Most realistic, but the event issuer's thesis
   cannot be shown to be free of hindsight.
2. One standard thesis, the same for all 30 issuers, with conventional thresholds, written and
   committed before any alert is computed; the other 28 issuers give the false-alarm base rate.
3. No thesis; alerts on any metric change. No falsifiable statement, every change would alert.

## Decision
Option 2. `p4_knowledge_layer/theses/standard.toml` (TOML rather than YAML: the standard
library reads it, no new dependency):

- **Premise `liquidity_covers_maturities`:** `cash + revolver_availability >=
  debt_maturing_next_12m`. No free parameter: debt due within a year must be payable without
  new financing.
- **Premise `leverage_ceiling`:** `net_leverage <= 6.0`. 6.0x is a convention, not derived.
- **Falsifier events:** `default_or_bankruptcy`, `covenant_amendment`, dated at most 200 days
  before the checkpoint (older events recounted in a filing are not news). Rating actions are
  left out: the extracted event has no direction.
- **Staleness:** a premise uses the latest period at which all its metrics are known, at most
  200 days old (one filing lag of up to 90 days plus a missed quarter); figures from different
  periods are never mixed. No such period: the premise is unknown and does not alert.
- **Alert rules** (`alerts.py`): premise breach (false after true or unknown), falsifier event
  first recorded, commitment at risk (leverage or debt target due within 183 days and the
  latest figure more than 10 % above it, Design 05 §6), contradiction (one metric, issuer and
  period with values more than 5 % apart). Contradiction is a data-quality alert and does not
  count as a credit warning.
- **Entity resolution** (`resolve.py`): a view, not a rewrite of the store. Metric by (issuer,
  metric, period), the latest recorded value wins; instrument by (issuer, coupon, maturity year)
  only when both are stated; commitment by (issuer, metric, target, deadline); event by
  (issuer, type, date).

**Replay measures.** Lead time = days from the first relevant alert (premise breach, falsifier,
commitment at risk) of the event issuer to the event's availability time. False alarms = the
control's relevant alerts and the share of the other 28 issuers with any relevant alert.

**Expectations, written before the replay ran** (reported whatever the outcome):
- E1: the event issuer has at least one relevant alert, the first at least 90 days before the
  event.
- E2: the control issuer has fewer relevant alerts than the event issuer.
- E3: fewer than half (at most 13) of the other 28 issuers have any relevant alert.
- E4: contradictions are common (at least one issuer in three has one), because extraction
  errors and different definitions (cash with or without restricted cash) both produce them.

## Consequences
- The thesis is crude by design; a sound credit view would add sector-specific premises. The
  replay tests the machinery (sourced facts, point in time, rules) more than the thesis.
- The thresholds were still chosen by an agent that may know the outcome; the base rate over
  28 issuers is the check on that, and the masked-input replay (Design 05 §7) the check on the
  extractor.
- Wrong if: E3 fails by a wide margin (most issuers alert): then the alert stream carries no
  information about this event whatever E1 says.
