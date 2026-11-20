"""Filing HTML to plain text, and rule-based section splitting (Design 05 §5 step 2).

Sections (v0): from a 10-K, MD&A "Liquidity and Capital Resources" and the debt note of the
financial statements; from a 10-Q, the liquidity part of Part I Item 2. Headings are matched by
rules; a section that is not found is skipped and counted, never guessed.
"""

from __future__ import annotations

import html
import re
from dataclasses import dataclass
from html.parser import HTMLParser

BLOCK = {"p", "div", "br", "tr", "li", "h1", "h2", "h3", "h4", "h5", "h6", "table", "title"}
HIDDEN = {"script", "style", "ix:header", "head"}
MAX_CHARS = 60_000  # about 15k tokens; longer sections are cut and the cut is recorded
MIN_8K_CHARS = 300  # below this an 8-K is a cover page with no item text


VOID = {"br", "img", "hr", "meta", "link", "input", "col", "wbr", "area", "base"}


class _Text(HTMLParser):
    """Stack-based: an element hidden by tag or ``display:none`` hides everything inside it.
    Inside a table cell, block tags become spaces, so one table row is one line."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.stack: list[tuple[str, bool]] = []  # (tag, hidden)
        self.cells = 0

    def _hidden(self) -> bool:
        return bool(self.stack) and self.stack[-1][1]

    def handle_starttag(self, tag, attrs):
        style = (dict(attrs).get("style") or "").replace(" ", "").lower()
        hidden = self._hidden() or tag in HIDDEN or "display:none" in style
        if tag not in VOID:
            self.stack.append((tag, hidden))
        if hidden:
            return
        if tag in ("td", "th"):
            self.cells += 1
            self.out.append(" | ")
        elif tag in BLOCK:
            self.out.append(" " if self.cells and tag != "tr" else "\n")

    def handle_endtag(self, tag):
        if tag in VOID or not any(t == tag for t, _ in self.stack):
            return
        while self.stack:
            t, hidden = self.stack.pop()
            if t in ("td", "th") and not hidden:
                self.cells = max(0, self.cells - 1)
            if t == tag:
                break
        if not self._hidden() and tag in BLOCK and not (self.cells and tag != "tr"):
            self.out.append("\n")

    def handle_data(self, data):
        if not self._hidden():
            self.out.append(data)


def html_to_text(raw: str) -> str:
    """Visible text with one line per block element; table cells joined by ' | '."""
    p = _Text()
    p.feed(raw)
    text = html.unescape("".join(p.out)).replace("\xa0", " ")
    text = text.replace("\ufeff", "").replace("\u200b", "")
    lines = (re.sub(r"[ \t]+", " ", ln).strip(" |") for ln in text.splitlines())
    return "\n".join(ln.strip() for ln in lines if ln.strip())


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
