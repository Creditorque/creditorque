"""Render the link-preview image (Open Graph card) for the site.

Writes web/public/og.png, 1200x630, the size chat apps and social sites show for a shared link:
the brand, the tagline, what the site holds, and the Context Engine graph from the slides
(web/public/deck/context-graph.webp, captured by `make deck-shots`). The image is committed;
rerun after the brand, the tagline or that graph changes.

    make share-card          # or: uv run --no-project --with playwright \
                             #       python scripts/share_card.py

Chrome: set CHROME to its executable (default: the macOS Google Chrome app).
"""

import base64
import os
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
WEB = ROOT / "web"
OUT = WEB / "public" / "og.png"
GRAPH = WEB / "public" / "deck" / "context-graph.webp"
CHROME = os.environ.get("CHROME", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")


def brand() -> tuple[str, str]:
    """Name and tagline from web/lib/brand.ts, so the card never drifts from the site."""
    src = (WEB / "lib" / "brand.ts").read_text()
    name = re.search(r'name:\s*"([^"]+)"', src)
    tagline = re.search(r'tagline:\s*"([^"]+)"', src)
    if not (name and tagline):
        sys.exit("brand name or tagline not found in web/lib/brand.ts")
    return name.group(1), tagline.group(1)


def html(name: str, tagline: str) -> str:
    icon = (WEB / "app" / "icon.svg").read_text()
    graph = base64.b64encode(GRAPH.read_bytes()).decode()
    return f"""<!doctype html><meta charset="utf-8"><style>
  * {{ box-sizing: border-box; margin: 0; }}
  body {{ width: 1200px; height: 630px; background: #f5f4ef; color: #15191e;
         font-family: -apple-system, "Segoe UI", Roboto, sans-serif; display: grid;
         grid-template-columns: 1fr 520px; overflow: hidden; }}
  .l {{ padding: 64px 0 56px 72px; display: flex; flex-direction: column; gap: 28px; }}
  .b {{ display: flex; align-items: center; gap: 18px; font-size: 46px; font-weight: 700;
        letter-spacing: -0.01em; }}
  .b svg {{ width: 64px; height: 64px; }}
  h1 {{ font-size: 40px; line-height: 1.18; font-weight: 650; max-width: 600px; }}
  ul {{ list-style: none; padding: 0; display: grid; gap: 10px; font-size: 24px; color: #4c535b; }}
  li::before {{ content: ""; display: inline-block; width: 10px; height: 10px; border-radius: 2px;
               background: #1f5fa8; margin-right: 14px; vertical-align: 3px; }}
  li.k::before {{ background: #0d8a72; }}
  .u {{ margin-top: auto; font: 22px ui-monospace, Menlo, monospace; color: #1f5fa8; }}
  .r {{ background: #f5f4ed; border-left: 1px solid #dddbd2; display: grid; place-items: center; }}
  .r img {{ width: 500px; height: 590px; object-fit: contain; }}
</style>
<div class="l">
  <div class="b">{icon}<span>{name}</span></div>
  <h1>{tagline}</h1>
  <ul>
    <li>A systematic credit research prototype</li>
    <li class="k">A live Context Engine: news as a dated graph</li>
    <li>Slides, results and the full build record</li>
  </ul>
  <div class="u">creditorque.com</div>
</div>
<div class="r"><img src="data:image/webp;base64,{graph}" alt=""></div>"""


if __name__ == "__main__":
    if not Path(CHROME).exists():
        sys.exit(f"Chrome not found at {CHROME} (set CHROME=...)")
    if not GRAPH.exists():
        sys.exit(f"{GRAPH} missing: run `make deck-shots` first")
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME)
        page = browser.new_page(viewport={"width": 1200, "height": 630})
        page.set_content(html(*brand()), wait_until="load")
        page.screenshot(path=str(OUT))
        browser.close()
    print(f"{OUT}: {OUT.stat().st_size} bytes")
