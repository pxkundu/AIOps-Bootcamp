#!/usr/bin/env bash
# preflight.sh -- report binding state at session start.
#
# SessionStart hook. Plain-text stdout on this event is added to Claude's
# context, so this is how a responder (and the model) learns which capabilities
# are actually available before an investigation starts.
#
# Deliberately NOT onFailure:block -- a preflight that cannot run should not
# stop the session, it should say so.
#
# Gated: only acts in Northwind platform projects (STACK.md present).
# Network: none (local file checks only).
set -uo pipefail

PROJ="${CLAUDE_PROJECT_DIR:-.}"
[[ -f "$PROJ/STACK.md" ]] || exit 0

echo "Northwind AIOps preflight:"

for f in STACK.md ONCALL.md lessons.md CLAUDE.md; do
  if [[ -f "$PROJ/$f" ]]; then
    echo "  ✓ $f"
  else
    echo "  ✗ $f MISSING — triage will degrade. sev-triage reads this at step 1."
  fi
done

# Surface documented gaps up front. A responder who learns mid-incident that
# the deploys binding is down has already built a timeline on bad data.
if [[ -f "$PROJ/STACK.md" ]] && grep -q '^## Gaps' "$PROJ/STACK.md"; then
  gaps=$(awk '/^## Gaps/{f=1;next} /^## /{f=0} f && /^- /' "$PROJ/STACK.md" | head -5)
  if [[ -n "$gaps" ]]; then
    echo "  Known capability gaps (from STACK.md):"
    printf '%s\n' "$gaps" | sed 's/^/    /'
  fi
fi

echo "  Posture: all bindings read-only. Propose, don't act (CLAUDE.md rule 1)."
exit 0
