"""Masked inputs for the masked replay (Design 05 §7, ADR-0016).

The LLM may know how an issuer's story ended. The masked replay re-extracts the event and control
issuers' documents with what identifies the issuer and the period replaced:

- Names: the distinctive words of the issuer's current and former EDGAR names (generic words such
  as "Communications" or "Inc." are kept), matched as whole words in Title or UPPER case.
- Tickers: one- to five-letter symbols on the cover page's exchange row or after "NYSE:" /
  "Nasdaq:", from any of the issuer's documents.
- Defined terms: a quoted abbreviation of 2 to 6 capitals, defined right after a masked name and
  starting with the initial of a name word, e.g. a subsidiary ``... Holdings, LLC ("XYZ")``.
- Years: every four-digit year from 1950 to 2079 not inside a larger number is shifted by
  ``YEAR_SHIFT`` (a multiple of 4, so 29 February stays valid), into years the model has no
  record of. Extracted dates and maturity years are shifted back before they are stored.

What stays: people's names, the address, counterparties, acquired businesses, products and the
numbers, any of which can identify an issuer to a model that knows the sector. Masking reduces
memory, it cannot remove it (Design 05 §11); the identification probe (``run.identify``)
measures whether the model still names the issuer.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import pandas as pd

YEAR_SHIFT = 12
PLACEHOLDER = "Issuer"
TICKER_PLACEHOLDER = "TICKR"
GENERIC = {
    "inc", "incorporated", "corp", "corporation", "co", "company", "companies", "ltd", "llc", "lp",
    "plc", "parent", "holdings", "holding", "group", "the", "and", "of", "communications",
    "utilities", "energy", "oil", "gas", "resources", "petroleum", "exploration", "production",
    "partners", "international", "industries", "services", "networks", "media", "telecom",
    "new", "us", "u.s", "america", "american", "north", "south", "east", "west", "national",
}  # fmt: skip
# Not inside a larger number: no digit, "$" or "." before (a thousands group after a comma has
# three digits, so "31,2019" is a date), and no digit, ",ddd" or ".d" after ("2019,000",
# "2019.5"); a comma before a space is fine.
_YEAR = re.compile(r"(?<![\d$.])(19[5-9]\d|20[0-7]\d)(?!\d|,\d{3}|\.\d)")
_EXCHANGE = re.compile(r"nasdaq|nyse|new york stock exchange", re.I)
_SYMBOL_AFTER = re.compile(r"\b(?:NYSE|NASDAQ|Nasdaq)\s*:\s*([A-Z]{1,5})\b")
_CELL = re.compile(r"(?:^|\|)\s*([A-Z]{1,5})\s*(?=\||$)")
_NOT_TICKER = {"NYSE", "LLC", "INC", "NA", "N/A", "USD", "ITEM"}


def name_words(names: list[str]) -> list[str]:
    """Distinctive words of the issuer's names, longest first."""
    words = {w for n in names for w in re.findall(r"[A-Za-z][A-Za-z&'.-]*[A-Za-z]|[A-Za-z]", n)}
    keep = {w.strip(".").title() for w in words if w.lower().strip(".") not in GENERIC}
    return sorted((w for w in keep if len(w) >= 3), key=len, reverse=True)


def tickers(texts: list[str]) -> set[str]:
    out: set[str] = set()
    for t in texts:
        head = t[:20000]  # the cover page
        for line in head.splitlines():
            if _EXCHANGE.search(line) and "|" in line:
                out |= set(_CELL.findall(line))
        out |= set(_SYMBOL_AFTER.findall(t))
    return out - _NOT_TICKER


def shift_years(text: str, k: int = YEAR_SHIFT) -> str:
    return _YEAR.sub(lambda m: str(int(m.group(1)) + k), text)


@dataclass
class Masker:
    words: list[str]
    symbols: set[str]
    defined: set[str] = field(default_factory=set)

    def _name_rx(self) -> re.Pattern:
        alts = [re.escape(v) for w in self.words for v in (w, w.upper())]
        return re.compile(r"\b(?:" + "|".join(alts) + r")\b")

    def learn_defined_terms(self, text: str) -> None:
        """Quoted abbreviations defined within 150 characters after a masked name, that are
        2 to 6 capitals starting with the initial of a name word (a subsidiary such as
        ``... Holdings, LLC ("XYZ")``); other defined terms ("Amendment", a counterparty) stay."""
        rx = re.compile(r"\(\s*(?:the\s+)?[\"“]([A-Z]{2,6})[\"”]\s*\)")
        initials = {w[0].upper() for w in self.words}
        for m in self._name_rx().finditer(text):
            for d in rx.findall(text[m.end() : m.end() + 150]):
                if d[0] in initials and d not in _NOT_TICKER:
                    self.defined.add(d)

    def __call__(self, text: str) -> str:
        text = self._name_rx().sub(PLACEHOLDER, text)
        if self.defined:
            alts = "|".join(re.escape(d) for d in sorted(self.defined, key=len, reverse=True))
            text = re.sub(rf"\b(?:{alts})\b", PLACEHOLDER, text)
        if self.symbols:
            alts = "|".join(re.escape(s) for s in sorted(self.symbols, key=len, reverse=True))
            text = re.sub(rf"\b(?:{alts})\b", TICKER_PLACEHOLDER, text)
        return shift_years(text)

    def residual(self, text: str) -> int:
        """Name words, defined terms or tickers still in a masked text (should be 0)."""
        n = len(self._name_rx().findall(text))
        for d in self.defined | self.symbols:
            n += len(re.findall(rf"\b{re.escape(d)}\b", text))
        return n


def build(names: list[str], texts: list[str]) -> Masker:
    m = Masker(name_words(names), tickers(texts))
    for t in texts:
        m.learn_defined_terms(t)
    return m


def _back(x, k: int):
    if x in (None, "") or (isinstance(x, float) and pd.isna(x)):
        return x
    try:
        return str((pd.Timestamp(x) - pd.DateOffset(years=k)).date())
    except ValueError:
        return None


def unshift_item(it: dict, k: int = YEAR_SHIFT) -> dict:
    """Extracted dates and maturity years back to the real calendar."""
    it = dict(it)
    for key in ("period_end", "deadline", "date"):
        if key in it:
            it[key] = _back(it[key], k)
    if it.get("maturity_year") is not None:
        it["maturity_year"] = int(it["maturity_year"]) - k
    return it
