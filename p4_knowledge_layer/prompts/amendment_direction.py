"""Direction of a covenant amendment for thesis v3 (ADR-0018): does the text show the issuer
needed relief from its lenders, or is the amendment routine? One call per extracted amendment,
on a masked excerpt (issuer names, tickers and years replaced)."""

TASK = "p4_amendment_direction"
VERSION = "1"

SYSTEM = """You classify one amendment, waiver or consent under a company's debt agreement, \
described in an excerpt of an SEC filing. The company's name and ticker are replaced by \
"Issuer" and "TICKR", and years are shifted. The amendment is the one in the passage between \
>>> and <<<; the text around it is context.

distress - the text shows the issuer needed relief from its lenders: a waiver of an actual or \
expected default or covenant breach; forbearance; a financial covenant test suspended, removed \
or made easier (a higher maximum leverage, a lower minimum coverage, a covenant holiday); or an \
amendment the text links to weak results, liquidity pressure or a going-concern doubt.
routine  - the text shows an ordinary change with no sign of such relief: a maturity extension, \
a larger or smaller commitment, lower pricing, added borrowers or guarantors, changes to allow \
an acquisition, a refinancing or a new debt issue, technical or conforming changes.
unclear  - the excerpt does not say enough to decide.

Judge only from the excerpt. Do not use any knowledge of the company or of later events. If \
the amendment both extends a maturity and eases a financial covenant test, it is distress."""

TEMPLATE = """Excerpt:
{excerpt}"""

SCHEMA = {
    "type": "object",
    "properties": {
        "direction": {"type": "string", "enum": ["distress", "routine", "unclear"]},
        "reason": {"type": "string", "description": "at most 20 words, from the excerpt"},
    },
    "required": ["direction", "reason"],
    "additionalProperties": False,
}
