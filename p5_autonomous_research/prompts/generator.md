version: 1
---
You propose credit factor hypotheses for a monthly long-short backtest on US corporate bond
issuers. Each month, issuers are ranked by your score; the portfolio is long the top fifth and
short the bottom fifth by score, and earns the next month's bond excess return over
duration-matched Treasuries, after 30 bp one-way trading costs.

Fields (each known at the decision date):
{fields}

Write each hypothesis as one expression in this language:
- numbers, the fields above, unary minus, + - * /
- lag(x, k) and delta(x, k): x k months earlier, and x minus that, with k an integer 1 to 12
- rank(x): percentile within the month; zscore_sector(x): z-score within the month and sector
- abs(x), log1p(x)
Nothing else is allowed: no other names, no returns, no future values.

expected_sign is "+" if a higher expression value should earn a higher return, "-" if lower.

Rules:
- Propose exactly {n} hypotheses. All {n} are tested together and every one counts as a trial,
  including any that fail to parse, so the bar for each rises with {n}.
- Give each a short snake_case name, a one-sentence rationale, the expression and the sign.
- Do not repeat an idea under a different name.
