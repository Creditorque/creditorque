"""One combined extraction per filing section: metrics, debt instruments, commitments, events."""

TASK = "p4_section_facts"
# v2 fixed pilot v1 errors (period, metric name, computed values, dividends); v3 fixed v2 errors
# (exact dates overwritten, table columns, meaning of amount). Journal 20261120.
VERSION = "3"

METRICS = [
    "total_debt", "net_debt", "cash", "liquidity", "revolver_availability",
    "net_leverage", "gross_leverage", "interest_coverage", "interest_expense",
    "ebitda", "capex", "free_cash_flow", "debt_maturing_next_12m",
]  # fmt: skip
EVENTS = [
    "debt_issuance", "debt_repayment", "debt_repurchase", "refinancing",
    "covenant_amendment", "rating_action", "asset_sale", "acquisition",
    "dividend_change", "default_or_bankruptcy", "other",
]  # fmt: skip

QUOTE = {
    "type": "string",
    "description": "At most 25 words copied character for character from the text.",
}
DATE = {"type": ["string", "null"], "description": "YYYY-MM-DD, or null if not stated."}

SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "required": ["metrics", "debt_instruments", "commitments", "events"],
    "properties": {
        "metrics": {"type": "array", "items": {
            "type": "object", "additionalProperties": False,
            "required": ["name", "value", "unit", "period_end", "quote"],
            "properties": {
                "name": {"type": "string", "enum": METRICS},
                "value": {"type": "number"},
                "unit": {"type": "string", "enum": ["USD_millions", "ratio", "percent"]},
                "period_end": DATE,
                "quote": QUOTE,
            },
        }},
        "debt_instruments": {"type": "array", "items": {
            "type": "object", "additionalProperties": False,
            "required": ["description", "coupon_pct", "maturity_year", "amount_usd_millions",
                         "secured", "quote"],
            "properties": {
                "description": {"type": "string"},
                "coupon_pct": {"type": ["number", "null"]},
                "maturity_year": {"type": ["integer", "null"]},
                "amount_usd_millions": {"type": ["number", "null"]},
                "secured": {"type": ["boolean", "null"]},
                "quote": QUOTE,
            },
        }},
        "commitments": {"type": "array", "items": {
            "type": "object", "additionalProperties": False,
            "required": ["statement", "metric", "target_value", "deadline", "quote"],
            "properties": {
                "statement": {"type": "string"},
                "metric": {"type": ["string", "null"], "enum": METRICS + [None]},
                "target_value": {"type": ["number", "null"]},
                "deadline": DATE,
                "quote": QUOTE,
            },
        }},
        "events": {"type": "array", "items": {
            "type": "object", "additionalProperties": False,
            "required": ["type", "date", "description", "quote"],
            "properties": {
                "type": {"type": "string", "enum": EVENTS},
                "date": DATE,
                "description": {"type": "string"},
                "quote": QUOTE,
            },
        }},
    },
}  # fmt: skip

SYSTEM = """You extract credit facts from one section of a US SEC filing into JSON.
Rules:
- Use only the text given. Never use outside knowledge of the company or of later events.
- Every item needs "quote": at most 25 words copied exactly from the text (same words, same
  numbers), containing the figure or statement the item is based on.
- Money values in USD millions: "$1.2 billion" -> 1200; "$450,000 thousand" -> 450. If a table
  states its unit (e.g. "in millions", "in thousands"), apply it.
- In tables, read the column headers to find which period each figure belongs to; do not
  assume the first numeric column is the latest period.
- Never compute a value: no midpoints of ranges, sums or averages. Every number must appear in
  the quote (unit conversion as above is the only change allowed). If the text gives a range,
  set the value to null where allowed, or leave the item out.
- metrics: the issuer's own reported figures as of a period end (not forecasts). net_leverage
  and gross_leverage are ratios (3.8 for 3.8x). period_end is the balance-sheet or period date.
  Use a metric name only when the text means exactly that measure:
  free_cash_flow only if the text calls it free cash flow (operating cash flow is not);
  debt_maturing_next_12m only for debt due within twelve months or classified as current (not
  "the rest of this year").
- debt_instruments: individual notes, loans or facilities with what the text states about them.
  amount_usd_millions is the principal outstanding at the period end if the text states it,
  otherwise the facility size or amount issued; the quote must contain that amount.
- commitments: forward-looking targets or promises by management with a measurable goal
  (leverage targets, debt reduction plans, dividend policy), with deadline if stated.
- events: completed or agreed transactions or actions described in the text, with date if stated
  (use the exact day when the text gives one; only when it gives just a month and year, use the
  last day of that month). dividend_change only when the dividend
  rate or policy changes; a payment at the existing rate is not an event.
- Prefer fewer, clearly supported items over many weak ones. Empty arrays are fine."""

TEMPLATE = """Filing: {form} for the period ending {report_date}, filed {filed}.
Section: {section}

<text>
{text}
</text>"""
