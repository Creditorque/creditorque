# 0004 — Equal-weight factor composite, no fitted weights

Status: proposed    Date: 20261119T2110

## Context
p1 combines four factor groups into one score. Weights could be fitted to past returns.

## Options
1. **Fitted weights (regression or optimization on past returns).** Can raise in-sample
   performance; adds parameters that are themselves trials, raising N and the risk of overfitting.
2. **Equal weights across groups.** No fitting; robust in the factor-investing literature;
   leaves some in-sample performance on the table.

## Decision
Option 2 for the minimum version. The 8 pre-declared variants (winsorization, sector neutrality,
momentum skip) are registered as one family so p2 can measure overfitting across them.

## Consequences
- Fewer trials, more credible DSR and PBO.
- If equal weights fail validation, that is reported as is; fitted weights would be a new family.
