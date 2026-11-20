#!/bin/sh
# PostToolUse (Write|Edit): format and lint-fix the Python file Claude just wrote.
f=$(jq -r '.tool_response.filePath // .tool_input.file_path // empty')
case "$f" in
  *.py) uv run --quiet ruff format "$f" && uv run --quiet ruff check --fix --quiet "$f" ;;
esac
exit 0
