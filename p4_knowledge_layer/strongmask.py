"""Stronger masking of the direction excerpts (ADR-0019).

ADR-0016's masker replaces the issuer's own names, tickers and defined terms; people, lenders,
counterparties, subsidiaries, places and products stay, and the model named the issuers anyway.
This module masks more of an excerpt that ADR-0016's masker has already processed, by a rule
that does not depend on knowing what identifies whom:

- **Rare capitalised words.** A capitalised word (a token with an upper-case letter) identifies
  an issuer only if few issuers use it. A word is kept if it appears in the window filings of at
  least ``MIN_ISSUERS`` of the 30 issuers (``generic_words``); every other capitalised word is
  replaced by ``Name1``, ``Name2``... in order of first appearance in the excerpt.
- **Contacts.** E-mail addresses, web addresses and phone numbers are replaced by ``[contact]``.

``LEVELS`` adds more in a fixed order, used only if the identification probe still names the
issuer at the level before (the ladder is fixed here, before any probe runs):

1. rare capitalised words and contacts;
2. also currency amounts (``$275 million`` becomes ``[amount]``); ratios and percentages stay,
   because a covenant's direction is read from them;
3. also month and day of dates (``January 25, 2030`` becomes ``[month] 2030``).
"""

from __future__ import annotations

import calendar
import re
from collections import Counter

from p4_knowledge_layer import mask

LEVELS = (1, 2, 3)
MIN_ISSUERS = 10  # a third of the 30 issuers
KEEP = {mask.PLACEHOLDER, mask.TICKER_PLACEHOLDER}

# Apostrophes and hyphens end a token, so "Issuer's" keeps its placeholder and "Quill-Rig" is
# judged word by word.
_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9&]*[A-Za-z0-9]|[A-Za-z]")
_CONTACT = re.compile(
    r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+"  # e-mail
    r"|(?:https?://|www\.)\S+"  # web address
    r"|\(?\b\d{3}\)?[-. ]\d{3}[-. ]\d{4}\b"  # phone number
)
_AMOUNT = re.compile(r"[$£€]\s?\d[\d,]*(?:\.\d+)?(?:\s?(?:million|billion|thousand|mm|bn))?", re.I)
_MONTHS = "|".join(calendar.month_name[1:])
_DATE = re.compile(rf"\b(?:{_MONTHS})(?:\s+\d{{1,2}}(?:st|nd|rd|th)?)?,?(?=\s+\d{{4}}\b)")


def _capitalised(text: str) -> set[str]:
    return {t for t in _TOKEN.findall(text) if any(c.isupper() for c in t)}


def generic_words(
    texts_by_issuer: dict[int, list[str]], min_issuers: int = MIN_ISSUERS
) -> set[str]:
    """Capitalised words found in the texts of at least ``min_issuers`` issuers."""
    n: Counter = Counter()
    for texts in texts_by_issuer.values():
        n.update(set().union(*map(_capitalised, texts)) if texts else set())
    return {w for w, k in n.items() if k >= min_issuers}


def strong(text: str, generic: set[str], level: int) -> str:
    """Mask an excerpt already masked by ``mask.Masker`` (ADR-0016) at ``level`` (1 to 3)."""
    if level not in LEVELS:
        raise ValueError(f"level must be one of {LEVELS}")
    text = _CONTACT.sub("[contact]", text)
    if level >= 2:
        text = _AMOUNT.sub("[amount]", text)
    if level >= 3:
        text = _DATE.sub("[month]", text)
    names: dict[str, str] = {}

    def sub(m: re.Match) -> str:
        w = m.group(0)
        if w in generic or w in KEEP or not any(c.isupper() for c in w):
            return w
        return names.setdefault(w, f"Name{len(names) + 1}")

    return _TOKEN.sub(sub, text)


def residual(text: str, generic: set[str]) -> int:
    """Capitalised words left that are neither generic nor a placeholder (should be 0)."""
    left = _capitalised(text) - generic - KEEP
    return len({w for w in left if not re.fullmatch(r"Name\d+", w)})
