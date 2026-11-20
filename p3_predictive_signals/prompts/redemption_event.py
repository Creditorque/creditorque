"""Is an 8-K a redemption, call or tender of debt? One call per candidate the rule does not
label (ADR-0021). The quote must be found in the text or the answer is dropped."""

TASK = "p3_redemption_event"
VERSION = "1"

SYSTEM = """You read text from one SEC Form 8-K filing (its main document and exhibits) and \
decide whether it announces a redemption, call or tender offer for debt securities: notes, \
bonds or debentures of the filing company or one of its subsidiaries.

It IS an event if the filing announces that such debt is being, or will be, redeemed or called \
(in full or in part, conditional or not), or announces a tender offer or exchange offer for it, \
or announces the results or expiry of such a tender offer.
It is NOT an event if it only concerns preferred or common stock, a share buyback, repayment \
or amendment of a bank loan or credit facility, a new debt issue with no redemption or tender, \
or a mention of redemption terms in a description of securities.

Answer from the text only. Quote, word for word, the shortest sentence that decides it \
(at most 40 words); if not an event and no sentence decides it, quote nothing."""

TEMPLATE = """Filing text:
{text}"""

SCHEMA = {
    "type": "object",
    "properties": {
        "is_event": {"type": "boolean"},
        "event_type": {"type": "string", "enum": ["redemption", "call", "tender", "other"]},
        "instrument": {"type": "string", "description": "the debt named, at most 15 words"},
        "quote": {"type": "string"},
    },
    "required": ["is_event", "event_type", "instrument", "quote"],
    "additionalProperties": False,
}
