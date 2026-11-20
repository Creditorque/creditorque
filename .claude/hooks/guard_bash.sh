#!/bin/sh
# PreToolUse (Bash): block git commands that rewrite shared history, bypass checks,
# or stage private material.
cmd=$(jq -r '.tool_input.command // empty')
deny() {
  jq -n --arg r "$1" '{hookSpecificOutput:{hookEventName:"PreToolUse",permissionDecision:"deny",permissionDecisionReason:$r}}'
  exit 0
}
echo "$cmd" | grep -qE 'git[^|;&]*push[^|;&]*(--force|-f( |$)| \+[^ ]|--mirror|--delete|filter-branch)' \
  && deny "History-rewriting push is blocked in this repo: pushed history must not be rewritten."
echo "$cmd" | grep -qE 'git[^|;&]*(filter-branch|filter-repo|rebase)' \
  && deny "History rewrites are blocked in this repo; ask the user first."
echo "$cmd" | grep -qE 'git[^|;&]*commit[^|;&]*(--no-verify|-n( |$))' \
  && deny "Skipping the pre-commit hook is blocked: it runs lint and the private-term scan."
echo "$cmd" | grep -qE 'git[^|;&]*add[^|;&]*(private\.docs|-f( |$)|--force)' \
  && deny "Staging private.docs or force-adding ignored files is blocked."
exit 0
