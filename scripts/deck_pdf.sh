#!/bin/sh
# Print the slides (/deck/, ADR-0053) to web/public/creditorque-deck.pdf with headless Chrome.
# Reads the static export in web/out, so run after `make site-build` (`make deck` does both).
# The PDF is committed: Vercel serves it as a static file, so rerun this when the data changes.
set -eu
CHROME=${CHROME:-"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"}
OUT=web/public/creditorque-deck.pdf
PORT=${PORT:-8799}
test -f web/out/deck/index.html || { echo "web/out/deck/index.html missing: run make site-build first" >&2; exit 2; }
test -x "$CHROME" || { echo "Chrome not found at $CHROME (set CHROME=...)" >&2; exit 2; }
python3 -m http.server "$PORT" -d web/out >/dev/null 2>&1 &
SERVER=$!
trap 'kill $SERVER 2>/dev/null || true' EXIT
sleep 1
# Chrome uses the page's @page size (1280 x 720 px, one slide per page) and no header or footer.
"$CHROME" --headless=new --disable-gpu --no-first-run --hide-scrollbars --no-pdf-header-footer \
  --virtual-time-budget=5000 --print-to-pdf="$OUT" "http://localhost:$PORT/deck/" >/dev/null 2>&1
echo "$OUT: $(wc -c < "$OUT" | tr -d ' ') bytes"
