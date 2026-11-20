#!/bin/sh
# Stop: if Python files changed in the working tree, run the fast test suite.
# On failure, block the stop once so Claude sees the failure and fixes it.
input=$(cat)
[ "$(echo "$input" | jq -r '.stop_hook_active // false')" = "true" ] && exit 0
cd "$CLAUDE_PROJECT_DIR" || exit 0
git status --porcelain | grep -qE '\.py$' || exit 0
out=$(uv run --quiet pytest -q -x 2>&1) && exit 0
jq -n --arg r "Tests are failing after this turn's changes:
$(echo "$out" | tail -25)" '{decision:"block", reason:$r}'
