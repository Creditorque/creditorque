"""Filing HTML to plain text, shared by every module that reads filings."""

from __future__ import annotations

import html
import re
from html.parser import HTMLParser

BLOCK = {"p", "div", "br", "tr", "li", "h1", "h2", "h3", "h4", "h5", "h6", "table", "title"}
HIDDEN = {"script", "style", "ix:header", "head"}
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
