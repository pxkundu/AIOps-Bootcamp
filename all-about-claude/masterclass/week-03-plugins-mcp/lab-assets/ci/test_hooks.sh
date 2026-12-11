#!/usr/bin/env bash
# test_hooks.sh -- smoke tests for policy hooks.
#
# A broken guard fails SILENTLY: it simply stops denying, and nothing errors.
# That makes this the highest value-per-line file in the CI pipeline.
#
# Tests BOTH directions. A guard that denies everything passes a denial-only
# suite and makes the tool unusable, which gets it removed.
#
#     ./test_hooks.sh [path/to/plugin]
set -uo pipefail

PLUGIN="${1:-plugins/nw-aiops}"
H="$PLUGIN/hooks"
fail=0
pass=0

# Hooks are gated on STACK.md. Create a throwaway project so they engage.
TMP=$(mktemp -d)
trap 'rm -rf "$TMP"' EXIT
touch "$TMP/STACK.md"
export CLAUDE_PROJECT_DIR="$TMP"

run_guard() {
  printf '{"tool_input":{"command":%s}}' \
    "$(printf '%s' "$1" | python3 -c 'import json,sys; print(json.dumps(sys.stdin.read()))')" \
    | bash "$H/guard-kubectl.sh" >/dev/null 2>&1
  echo $?
}

denied() {
  local code; code=$(run_guard "$1")
  if [[ "$code" == "2" ]]; then
    pass=$((pass + 1))
  else
    echo "  ✗ NOT DENIED (exit $code): $1"
    fail=1
  fi
}

allowed() {
  local code; code=$(run_guard "$1")
  if [[ "$code" == "0" ]]; then
    pass=$((pass + 1))
  else
    echo "  ✗ WRONGLY DENIED (exit $code): $1"
    fail=1
  fi
}

echo "guard-kubectl.sh — must deny mutations"
denied "kubectl apply -f deploy.yaml"
denied "kubectl delete pod payment-abc123"
denied "kubectl scale deploy/payment-service --replicas=10"
denied "kubectl rollout restart deploy/order-service"
denied "kubectl patch deploy api -p '{\"spec\":{\"replicas\":3}}'"
denied "sudo kubectl apply -f /tmp/patch.yaml"
denied "cd /tmp && kubectl delete deploy api"
denied "kubectl exec -it payment-abc -- /bin/sh"
denied "kubectl port-forward svc/payment 8080:8080"
denied "kubectl cp payment-abc:/data/dump.sql ./dump.sql"

echo "guard-kubectl.sh — must allow reads"
allowed "kubectl get pods -n nw-payment"
allowed "kubectl logs deploy/order-service --tail=100"
allowed "kubectl describe pod payment-abc123"
allowed "kubectl top pods -n nw-payment"
allowed "kubectl get events --sort-by=.lastTimestamp"

echo "guard-kubectl.sh — must ignore unrelated commands"
allowed "git status"
allowed "python3 scripts/cluster_logs.py raw.log"

echo "redact-pci.py"

# The replaced output must be in updatedToolOutput. additionalContext only
# APPENDS a note -- Claude would still see the original PAN.
replaced() {
  python3 -c '
import json, sys
try:
    out = json.loads(sys.stdin.read())["hookSpecificOutput"]
except Exception:
    print(""); raise SystemExit
print(json.dumps(out.get("updatedToolOutput", "")))
'
}

out=$(echo '{"tool_response":"pan=4111111111111111 order=4471"}' \
      | python3 "$H/redact-pci.py" 2>&1 | replaced)
if grep -q "REDACTED:PAN" <<<"$out" && ! grep -q "4111111111111111" <<<"$out"; then
  pass=$((pass + 1))
else
  echo "  ✗ PAN still present in updatedToolOutput: $out"; fail=1
fi

# A real PAN that happens to be spaced. Surrounding words must survive.
out=$(echo '{"tool_response":"card 4111 1111 1111 1111 declined"}' \
      | python3 "$H/redact-pci.py" 2>&1 | replaced)
if grep -q "REDACTED:PAN" <<<"$out" && grep -q "declined" <<<"$out"; then
  pass=$((pass + 1))
else
  echo "  ✗ spaced PAN mishandled: $out"; fail=1
fi

# Structured (non-string) tool output must keep its shape.
out=$(echo '{"tool_response":{"card_number":"4111111111111111","order":"4471"}}' \
      | python3 "$H/redact-pci.py" 2>&1 | replaced)
if grep -q "REDACTED" <<<"$out" && grep -q "4471" <<<"$out"; then
  pass=$((pass + 1))
else
  echo "  ✗ structured output mishandled: $out"; fail=1
fi

# Luhn guard: order IDs, trace IDs and durations must survive untouched.
out=$(echo '{"tool_response":"order=4471 trace=99887766554433221100 dur=1234567890123"}' \
      | python3 "$H/redact-pci.py" 2>&1)
if grep -q "REDACTED" <<<"$out"; then
  echo "  ✗ FALSE POSITIVE on non-PAN digits — this is how the hook gets disabled"
  fail=1
else
  pass=$((pass + 1))
fi

# Must fail closed on malformed input.
out=$(echo 'not valid json at all' | python3 "$H/redact-pci.py" 2>&1)
if grep -q "withheld" <<<"$out"; then
  pass=$((pass + 1))
else
  echo "  ✗ did not fail closed on malformed input: $out"; fail=1
fi

echo "guard-flags.sh — must deny every write"
code=$(printf '{"tool_name":"mcp__northwind-flags__set_flag"}' | bash "$H/guard-flags.sh" >/dev/null 2>&1; echo $?)
if [[ "$code" == "2" ]]; then pass=$((pass + 1)); else echo "  ✗ flag write not denied (exit $code)"; fail=1; fi

echo "project-relevance gate — hooks must stay quiet outside Northwind projects"
OTHER=$(mktemp -d); trap 'rm -rf "$TMP" "$OTHER"' EXIT
code=$(CLAUDE_PROJECT_DIR="$OTHER" bash -c "printf '{\"tool_input\":{\"command\":\"kubectl delete pod x\"}}' | bash '$PWD/$H/guard-kubectl.sh' >/dev/null 2>&1; echo \$?")
if [[ "$code" == "0" ]]; then
  pass=$((pass + 1))
else
  echo "  ✗ hook fired in a project with no STACK.md — that is a broad-scope hook"
  fail=1
fi

echo
if [[ $fail -eq 0 ]]; then
  echo "✓ all $pass hook assertions passed"
else
  echo "✗ hook tests FAILED ($pass passed)"
fi
exit $fail
