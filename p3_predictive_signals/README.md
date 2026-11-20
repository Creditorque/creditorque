# p3_predictive_signals — Predictive signals

Event prediction for early bond calls / refinancing. Labels come from SEC EDGAR (8-K redemption notices, 424B new-issue prospectuses).

Features: coupon minus current issuance yield, time to call, call price, maturity wall, leverage, cash, rate regime (FRED); management statements on refinancing (LLM-extracted, with source spans).

Validation: purged walk-forward, split by rate regime, incremental value of text features, LLM look-ahead control. Model: gradient-boosted trees, calibrated.
