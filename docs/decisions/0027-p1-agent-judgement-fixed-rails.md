# 0027 — p1: agents judge and build the book; costs, limits and accounting stay fixed code

Status: accepted    Date: 20261121T1910

## Context
Systematic Credit v0 scores issuers on classic factors and found no edge after costs (24 trials,
all rejected). The judgement that might add an edge (covenant loopholes, management credibility,
refinancing plans, whether a thesis premise still holds) takes analyst hours that no team has for
a whole universe; language-model agents can read every issuer. Two hazards come with them: an
agent can try hundreds of variants in a night, and a model asked about past years already knows
how they ended.

## Options
1. **Agents operate only.** Agents propose, build, run and report strategies through the fixed
   engine; all investing logic stays formulas. Safe and easy to validate, but the edge is limited
   to what formulas capture, and v0 says that is not enough.
2. **Agents judge and build the book, inside fixed rails.** Level 2: agent judgements on filings,
   calls and news enter as factors. Level 3 (target): an agent writes a thesis per position and
   proposes entries and exits. Accounting, trading costs, issuer and sector limits, liquidity and
   diversification stay fixed code that checks every proposal; the PM approves the rules and limits.
3. **The agent runs the book end to end**, sizing and trading included. Most autonomy, but no
   fixed layer between a model error and money, and nothing reproducible to audit.

## Decision
Option 2, reached in steps: level 1 first (the agent loop over the existing engine), then level 2,
then level 3. The name Systematic Credit stays: the rails are systematic even when the judgement is
not. Every agent trial is logged in the ledger and discounted by the Evaluator. An agent book is
judged against the rules-based book over the same dates, after costs, by paper trading forward
from its start date and by backtests only on dates after the model's training cutoff. Masked
backtests (names and dates hidden) are reported as a weak check, never as the proof, because
sector, size and numbers can still identify an issuer.

## Consequences
- Evidence for levels 2 and 3 accumulates slowly (forward time), not from a quick backtest.
- The thesis format is shared with the Knowledge Engine, so a broken premise can propose an exit.
- The v0 rules-based strategies become the baseline the agent book must beat after costs.
- Revisit if paper-traded agent books fail to beat the rules-based book after costs over a
  pre-set horizon, or if masking is shown to remove hindsight on a held-out post-cutoff set.
