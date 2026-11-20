# p5_autonomous_research — Autonomous research agent

A closed loop on top of p1–p4: propose a credit-factor hypothesis, write it as code, run it through the p1 backtest and p2 validation, write survivors back to p4 and log the reason for every rejection.

- Generator and judge are separated (the judge is a deterministic statistics program)
- Every hypothesis counts toward the run's trial count used by DSR / PBO
- Funnel: proposed → implementable → passed validation → written back
