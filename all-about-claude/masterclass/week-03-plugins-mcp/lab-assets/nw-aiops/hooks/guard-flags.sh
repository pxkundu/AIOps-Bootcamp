#!/usr/bin/env bash
# guard-flags.sh -- deny any write through a flags or deploys MCP server.
#
# PreToolUse hook. The permission allowlist should already prevent these calls;
# this is the second layer. Both exist because a server can add tools in a minor
# version, and a permission file can be edited by someone who does not know why
# the boundary is there.
#
# Gated: only acts in Northwind platform projects (STACK.md present).
# Network: none.
set -uo pipefail

[[ -f "${CLAUDE_PROJECT_DIR:-.}/STACK.md" ]] || exit 0

INPUT=$(cat)
TOOL=$(printf '%s' "$INPUT" | python3 -c '
import json, sys
try:
    print(json.load(sys.stdin).get("tool_name", ""))
except Exception:
    print("")
' 2>/dev/null) || TOOL=""

LOG="${CLAUDE_PROJECT_DIR:-.}/.claude/logs/hook-denials.jsonl"
mkdir -p "$(dirname "$LOG")" 2>/dev/null || true

REASON="STACK.md records all bindings as read-only. Flag ramps and ArgoCD syncs are proposed as plans and executed by a human -- there is no 'it's just a flag' exception. Propose the change, name the rollback, and stop."

printf '{"ts":"%s","hook":"guard-flags","tool":"%s","reason":"write to a read-only binding"}\n' \
  "$(date -u +%FT%TZ)" "$TOOL" >> "$LOG" 2>/dev/null || true

echo "$REASON" >&2
exit 2
