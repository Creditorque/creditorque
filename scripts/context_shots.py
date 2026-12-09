"""Capture two views of the live Context Engine for the slides (ADR-0053).

Writes web/public/deck/context-graph.webp (the whole graph, latest) and
web/public/deck/context-issuer.webp (one issuer's profile and timeline, its facts lit on the
graph). The images are committed: the slides and their PDF are static, so rerun this when the
live graph changes. The page is read only; nothing is added to it.

    make deck-shots          # or: uv run --no-project --with playwright --with pillow \
                             #       python scripts/context_shots.py

Chrome: set CHROME to its executable (default: the macOS Google Chrome app).
"""

import os
import sys
import tempfile
import time
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

URL = os.environ.get("CONTEXT_URL", "https://www.creditorque.com/context/")
ISSUER = os.environ.get("CONTEXT_ISSUER", "C67")  # rated by two agencies, with ended facts
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
OUT = Path(__file__).resolve().parent.parent / "web" / "public" / "deck"
SETTLE_S = 10  # the force layout keeps moving for a few seconds after the data arrive


def clip(page, sel):
    b = page.locator(sel).first.bounding_box()
    if b is None:
        sys.exit(f"{sel} not found on {URL}")
    return {k: b[k] for k in ("x", "y", "width", "height")}


def capture(tmp: Path):
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME)
        page = browser.new_page(viewport={"width": 1500, "height": 1700}, device_scale_factor=2)
        page.goto(URL, wait_until="networkidle")
        page.wait_for_selector(".cx-canvas")
        page.add_style_tag(content=".cx-tools{display:none!important}")  # no zoom buttons
        time.sleep(SETTLE_S)
        page.screenshot(path=str(tmp / "graph.png"), clip=clip(page, ".cx-stage"))
        page.fill(".cx-find input", ISSUER)
        page.press(".cx-find input", "Enter")
        time.sleep(6)
        page.get_by_role("tab", name="Timeline").first.click()
        time.sleep(2)
        page.screenshot(path=str(tmp / "issuer.png"), clip=clip(page, ".cx-work"))
        browser.close()


def save(tmp: Path):
    OUT.mkdir(parents=True, exist_ok=True)
    # The graph sits in the middle of its canvas: keep the drawn part.
    g = Image.open(tmp / "graph.png").convert("RGB")
    w, h = g.size
    g = g.crop((int(w * 0.135), int(h * 0.03), int(w * 0.915), int(h * 0.97)))
    g.thumbnail((1170, 1170), Image.LANCZOS)
    g.save(OUT / "context-graph.webp", quality=82)
    # The issuer view: graph and profile, without the timeline strip at the bottom.
    i = Image.open(tmp / "issuer.png").convert("RGB")
    w, h = i.size
    i = i.crop((0, 0, w, int(h * 0.80)))
    i.thumbnail((1600, 1600), Image.LANCZOS)
    i.save(OUT / "context-issuer.webp", quality=82)
    for f in ("context-graph.webp", "context-issuer.webp"):
        im = Image.open(OUT / f)
        print(f"{OUT / f}: {im.size[0]}x{im.size[1]}, {(OUT / f).stat().st_size} bytes")


if __name__ == "__main__":
    if not Path(CHROME).exists():
        sys.exit(f"Chrome not found at {CHROME} (set CHROME=...)")
    with tempfile.TemporaryDirectory() as d:
        capture(Path(d))
        save(Path(d))
