#!/bin/sh
# Table test for .claude/hooks/guard_bash.sh. Run: sh tests/hooks/test_guard_bash.sh
guard="$(dirname "$0")/../../.claude/hooks/guard_bash.sh"
fail=0
check() { # expected command
  got=$(jq -n --arg c "$2" '{tool_input:{command:$c}}' | "$guard" \
    | jq -r '.hookSpecificOutput.permissionDecision // empty')
  [ -z "$got" ] && got=allow
  if [ "$got" = "$1" ]; then echo "ok    $1  $2"; else echo "FAIL  want $1 got $got  $2"; fail=1; fi
}
check deny  "git push --force origin main"
check deny  "git push -f origin main"
check deny  "git push origin +main"
check deny  "git push --delete origin main"
check deny  "git rebase -i HEAD~3"
check deny  "git filter-branch --msg-filter cat -- main"
check deny  "git commit --no-verify -m x"
check deny  "git add private.docs/plan.md"
check deny  "git add -f data/raw.csv"
check allow "git push origin main"
check allow "git push -u origin feature_x"
check allow "git add -A"
check allow "git commit -m 'Add ledger'"
check allow "uv run pytest -q"
exit $fail
