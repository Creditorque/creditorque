"""The point-in-time fields a p5 expression may use: p1's bond-plan panel (ADR-0031).

Each field is already known at its decision date (``feature_available_at`` <= ``decision_at``),
so any expression over them that only looks backwards is point in time.
"""

FIELDS = {
    "leverage": "total debt / EBITDA, trailing 12 months (50 if EBITDA <= 0, capped at 50)",
    "coverage": "EBIT / interest expense, trailing 12 months (capped at 20)",
    "fcf_debt": "(operating cash flow - capex) / total debt, trailing 12 months",
    "rel_spread": "issuer bond spread minus the median spread of all panel bonds that month",
    "duration": "modified duration of the issuer's bonds, size-weighted",
    "ig_share": "share of the issuer's bond amount rated investment grade (0 to 1)",
    "dspread_6_0": "change in the issuer's bond spread over the last 6 months",
    "dspread_7_1": "change in the issuer's bond spread from 7 months ago to 1 month ago",
}
