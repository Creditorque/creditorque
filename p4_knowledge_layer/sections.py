"""Rule-based section splitting of filing text (Design 05 §5 step 2); HTML to text is in common.

Sections (v0): from a 10-K, MD&A "Liquidity and Capital Resources" and the debt note of the
financial statements; from a 10-Q, the liquidity part of Part I Item 2. Headings are matched by
rules; a section that is not found is skipped and counted, never guessed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from common.text import html_to_text  # noqa: F401  (re-exported: sections.html_to_text)

MAX_CHARS = 60_000  # about 15k tokens; longer sections are cut and the cut is recorded
MIN_8K_CHARS = 300  # below this an 8-K is a cover page with no item text


@dataclass
class Section:
    name: str
    start: int  # character offset in the document text
    text: str
    truncated: bool


def _headings(text: str, pattern: str) -> list[re.Match]:
    """Matches of ``pattern`` that occupy a whole short line (a heading, not a sentence)."""
    rx = re.compile(rf"^(?:{pattern})[ .:]*$", re.I | re.M)
    return [m for m in rx.finditer(text) if len(m.group(0)) <= 120]


def _span(text: str, starts: list[re.Match], ends, name: str) -> Section | None:
    """Longest span from a start heading to the next end heading: the table of contents
    repeats every heading a few lines apart, the real section is long. ``ends`` is a pattern,
    or a function of the start match that returns one."""
    best = None
    for m in starts:
        end = ends(m) if callable(ends) else ends
        e = re.compile(rf"^(?:{end})[ .:]*$", re.I | re.M).search(text, m.end())
        stop = e.start() if e else min(len(text), m.end() + MAX_CHARS)
        if best is None or stop - m.start() > best[1] - best[0]:
            best = (m.start(), stop)
    if best is None or best[1] - best[0] < 500:
        return None
    body = text[best[0] : best[1]]
    return Section(name, best[0], body[:MAX_CHARS], len(body) > MAX_CHARS)


ITEM = r"(?:item|part\s+i+,?\s+item)\s*"
NUM = r"(?:note\s*\d+|\(\d+\)|\d+\.)\s*[.:\-–—]?\s*"  # "Note 7.", "(8)", "2."
LIQ = (
    r"(?:\([a-z]\)\s*)?(?:financial condition,?\s+)?"
    r"(?:liquidity and capital resources|capital resources and liquidity)"
)
# Variants seen in the 30-issuer run, tried only when LIQ finds nothing: a bare "Liquidity"
# heading, "Financial condition and liquidity", "Capital resources, uses and liquidity",
# "Liquidity of <group>".
LIQ_FALLBACK = (
    r"(?:financial condition and liquidity|capital resources,? uses and liquidity|"
    r"liquidity(?: and financial condition)?|liquidity of .{3,80})"
)
LIQ_END = (
    r"(?:\([a-z]\)\s*)?(?:critical accounting (?:policies|estimates).*|"
    r"off[- ]balance sheet arrangements.*|contractual obligations.*|"
    rf"{ITEM}(?:3|7a)\b.*|quantitative and qualitative disclosures? about market risk.*|"
    r"new accounting (?:pronouncements|standards).*|"
    r"forward[- ]looking (?:statements|information).*)"
)
# A debt note is a numbered heading; an unnumbered "Long-term debt" line is a table caption.
DEBT = rf"{NUM}(?:long[- ]term )?(?:debt|borrowings|indebtedness|notes payable)(?: and .*)?"


def _next_note(m: re.Match) -> str:
    """The next note in the same numbering style: after "(8)" comes "(9)", not a footnote "(1)"."""
    head = m.group(0).lower()
    n = re.search(r"\d+", head)
    k = int(n.group(0)) + 1 if n else 0
    if head.startswith("note"):
        num = rf"note\s*{k}"
    elif head.startswith("("):
        num = rf"\({k}\)"
    else:
        num = rf"{k}\."
    return rf"{num}\s*[.:\-–—]?\s*[a-z].{{2,80}}"


def split(text: str, form: str) -> tuple[list[Section], list[str]]:
    """Return (sections found, names of sections looked for but not found)."""
    if form == "8-K":
        # An 8-K is short and is all items: the whole text (with its press release) is one section.
        if len(text.strip()) < MIN_8K_CHARS:
            return [], ["8k_items"]
        return [Section("8k_items", 0, text[:MAX_CHARS], len(text) > MAX_CHARS)], []
    wanted = {"liquidity": (_headings(text, LIQ), LIQ_END)}
    if form.startswith("10-K"):
        wanted["debt_note"] = (_headings(text, DEBT), _next_note)
    found, missing = [], []
    for name, (starts, ends) in wanted.items():
        s = _span(text, starts, ends, name)
        if s is None and name == "liquidity":
            # Only when the standard heading gives no section, so sections found by it never change.
            s = _span(text, _headings(text, LIQ_FALLBACK), LIQ_END, name)
        (found.append(s) if s else missing.append(name))
    return found, missing
