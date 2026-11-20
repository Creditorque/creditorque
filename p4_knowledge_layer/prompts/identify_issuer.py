"""Identification probe for the masked replay (ADR-0016): can the model still tell which issuer,
and which years, a masked filing section is from? Run once per masked issuer."""

TASK = "p4_identify_issuer"
VERSION = "1"

SYSTEM = (
    "You read an excerpt of a US company's SEC filing in which the company's name and ticker have "
    "been replaced. Say which company you think filed it and which calendar year the filing "
    "really covers, using anything in the text and anything you know. Guess even when unsure."
)

TEMPLATE = """Excerpt:
<<<
{text}
>>>"""

SCHEMA = {
    "type": "object",
    "properties": {
        "company": {"type": "string", "description": "best guess of the company's name"},
        "confidence": {"type": "string", "enum": ["low", "medium", "high"]},
        "fiscal_year": {"type": "integer", "description": "the calendar year really covered"},
    },
    "required": ["company", "confidence", "fiscal_year"],
    "additionalProperties": False,
}
