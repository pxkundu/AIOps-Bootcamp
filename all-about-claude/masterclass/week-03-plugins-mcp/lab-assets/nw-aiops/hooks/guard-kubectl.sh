#!/usr/bin/env bash
# guard-kubectl.sh -- deny mutating kubectl verbs and shell-escape paths.
#
# PreToolUse hook. Reads the hook JSON payload on stdin.
# Exit 2 = blocking error (the tool call is denied); stderr carries the reason.
# Exit 0 = allow.
#
# Gated: only acts in Northwind platform projects (STACK.md present).
# Network: none.
set -uo pipefail

# --- project-relevance gate ------------------------------------------------
# An ungated hook observes tool calls in every unrelated project. See the
# marketplace admission policy: that is a broad-scope hook and fails review.
[[ -f "${CLAUDE_PROJECT_DIR:-.}/STACK.md" ]] || exit 0

INPUT=$(cat)
CMD=$(printf '%s' "$INPUT" | python3 -c '
import json, sys
try:
    print(json.load(sys.stdin).get("tool_input", {}).get("command", ""))
except Exception:
    print("")
' 2>/dev/null) || CMD=""

[[ -n "$CMD" ]] || exit 0

LOG="${CLAUDE_PROJECT_DIR:-.}/.claude/logs/hook-denials.jsonl"
mkdir -p "$(dirname "$LOG")" 2>/dev/null || true

json_str() { python3 -c 'import json,sys; print(json.dumps(sys.stdin.read()))'; }

deny() {
  printf '{"ts":"%s","hook":"guard-kubectl","command":%s,"reason":%s}\n' \
    "$(date -u +%FT%TZ)" \
    "$(printf '%s' "$CMD" | json_str)" \
    "$(printf '%s' "$1" | json_str)" \
    >> "$LOG" 2>/dev/null || true
  echo "$1" >&2
  exit 2
}

# --- mutating verbs --------------------------------------------------------
# Not anchored to the start of the line: catches `sudo kubectl apply` and
# `cd /tmp && kubectl delete ...` as well as the bare form.
if printf '%s' "$CMD" | grep -Eq '\bkubectl\b.*\b(apply|delete|scale|rollout|patch|edit|replace|create|cordon|drain|taint|annotate|label|set)\b'; then
  deny "Mutating kubectl verbs are not permitted (CLAUDE.md rule 1: propose, don't act). Propose the exact command plus its rollback, and let a human run it."
fi

# --- shell-escape paths ----------------------------------------------------
# exec/attach give a shell inside the pod; port-forward and cp move data
# across the boundary. All bypass the read-only posture in STACK.md.
if printf '%s' "$CMD" | grep -Eq '\bkubectl\b.*\b(exec|attach|port-forward|cp|proxy|debug)\b'; then
  deny "kubectl exec/attach/port-forward/cp/proxy/debug are not permitted -- they bypass the read-only boundary recorded in STACK.md."
fi

exit 0
