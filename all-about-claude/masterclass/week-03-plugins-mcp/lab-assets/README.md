# Week 3 Lab Assets

Working reference implementations for the Week 3 labs. The hooks and CI scripts
are **tested** — `ci/test_hooks.sh` runs 24 assertions against them and passes.

As with Week 2, these are starting points to adapt. The policy documents in
particular encode Northwind's constraints; yours will differ, and the *reasons*
matter more than the rules.

---

## Contents

| File | Day | What it is |
|---|---|---|
| [`nw-aiops/.claude-plugin/plugin.json`](nw-aiops/.claude-plugin/plugin.json) | 11 | Plugin manifest with `userConfig` for sensitive tokens |
| [`nw-aiops/hooks/hooks.json`](nw-aiops/hooks/hooks.json) | 12 | Hook registration — every matcher narrow, every load-bearing hook `onFailure: block` |
| [`nw-aiops/hooks/guard-kubectl.sh`](nw-aiops/hooks/guard-kubectl.sh) | 12 | Denies mutating verbs and shell-escape paths; gated on `STACK.md` |
| [`nw-aiops/hooks/guard-flags.sh`](nw-aiops/hooks/guard-flags.sh) | 12 | Denies writes through read-only MCP bindings |
| [`nw-aiops/hooks/redact-pci.py`](nw-aiops/hooks/redact-pci.py) | 12 | PCI redaction via `updatedToolOutput`, Luhn-gated, fails closed |
| [`nw-aiops/hooks/preflight.sh`](nw-aiops/hooks/preflight.sh) | 12 | Reports binding state and known gaps at session start |
| [`mcp.json`](mcp.json) | 13 | Capability bindings over MCP — no literal credentials |
| [`settings-permissions.json`](settings-permissions.json) | 13 | Tool-level allowlist, with the four-layer model documented |
| [`marketplace/marketplace.json`](marketplace/marketplace.json) | 14 | SHA-pinned catalog |
| [`marketplace/policy/prompt.md`](marketplace/policy/prompt.md) | 14 | The admission policy |
| [`marketplace/policy/schema.json`](marketplace/policy/schema.json) | 14 | Structured verdict schema |
| [`ci/validate_skills.py`](ci/validate_skills.py) | 15 | Structural gate — frontmatter, sizes, and reference/table drift |
| [`ci/test_hooks.sh`](ci/test_hooks.sh) | 15 | 24 hook assertions, both directions |
| [`ci/security-filtering.txt`](ci/security-filtering.txt) | 15 | HARD EXCLUSIONS / SIGNAL QUALITY / PRECEDENTS |

---

## Install

```bash
cd ~/northwind-aiops
MC="$MC_REPOS/../AIOps-Bootcamp/all-about-claude/masterclass/week-03-plugins-mcp/lab-assets"

mkdir -p plugins .github/scripts
cp -r "$MC/nw-aiops" plugins/
chmod +x plugins/nw-aiops/hooks/*

# Week 2's skills move in unchanged
cp -r .claude/skills/sev-triage .claude/skills/nw-postmortem plugins/nw-aiops/skills/

cp "$MC/mcp.json" .mcp.json
cp "$MC/ci/validate_skills.py" "$MC/ci/test_hooks.sh" .github/scripts/
cp "$MC/ci/security-filtering.txt" .github/
chmod +x .github/scripts/*
```

Verify before relying on any of it:

```bash
bash .github/scripts/test_hooks.sh plugins/nw-aiops   # expect: 24 assertions passed
python3 .github/scripts/validate_skills.py plugins/nw-aiops/skills
claude plugin validate plugins/nw-aiops
```

---

## The two things most worth copying verbatim

**The project-relevance gate.** Every hook opens with:

```bash
[[ -f "${CLAUDE_PROJECT_DIR:-.}/STACK.md" ]] || exit 0
```

Without it the hook observes tool calls and prompts in every unrelated project
the engineer opens all day. That is a broad-scope hook, it fails the Day 14
admission policy, and it is a genuine privacy problem rather than a box-ticking
one.

**`updatedToolOutput`, not `additionalContext`.** A `PostToolUse` hook that
returns `additionalContext` only *appends a note* — Claude still sees the
original output, PAN included. The transcript reads like the redaction worked.
`ci/test_hooks.sh` asserts on the replaced output specifically, because that is
the only way to catch it.

---

## Checks these assets should pass

```bash
# Hooks enforce in both directions, fail closed, and stay gated
bash ci/test_hooks.sh ../path/to/plugin

# Skills are structurally valid and no reference file is orphaned
python3 ci/validate_skills.py ../path/to/plugin/skills

# No vendor names leaked into skills (Week 2's capability binding still holds)
grep -rniE 'prometheus|loki|argocd|pagerduty|launchdarkly|grafana' \
  ../path/to/plugin/skills/ && echo "✗ leak" || echo "✓ clean"

# No literal credentials anywhere
grep -rnE '(ghp_|sk-ant-|AKIA|xox[baprs]-)[A-Za-z0-9_-]{16,}' . \
  && echo "✗ credential" || echo "✓ clean"

# All JSON parses
for f in $(find . -name '*.json'); do python3 -m json.tool "$f" >/dev/null || echo "✗ $f"; done
```

---

## What to replace, in priority order

1. **Every placeholder SHA** in `marketplace.json`. `git rev-parse HEAD`.
2. **Hostnames and URLs** in `mcp.json` — and confirm each credential is
   read-only *at the source*, not just unused.
3. **The Northwind-specific section** of `marketplace/policy/prompt.md`. Your
   constraints, with your reasons written down.
4. **The PRECEDENTS section** of `ci/security-filtering.txt`. This is the
   highest-value file to customise and the one that compounds — every
   architectural fact you record is a false positive you never see again.
5. **The guard verb lists** if your platform is not Kubernetes.

Worth keeping as-is: the four-layer model in `settings-permissions.json`, the
hook gating pattern, the verdict schema's requirement that `violations` cite a
file, and the structure of the filtering file.

---

## Provenance

These assets adapt patterns from:

- [`anthropics/claude-plugins-official`](https://github.com/anthropics/claude-plugins-official)
  — the marketplace manifest with `ref`+`sha` pinning, the admission policy
  (`.github/policy/`), and the scan workflow's caching and concurrency design
- [`anthropics/knowledge-work-plugins`](https://github.com/anthropics/knowledge-work-plugins)
  — plugin layout and the `CONNECTORS.md` convention
- [`anthropics/claude-code-security-review`](https://github.com/anthropics/claude-code-security-review)
  — the three-section filtering file and precision-over-recall tuning
- [Claude Code docs](https://code.claude.com/docs/en/hooks.md) — hook events,
  exit-code semantics, and the `updatedToolOutput` field

All Anthropic repositories referenced are Apache-2.0. Read the originals.

---

<p align="center">
  <a href="../README.md">⬅️ Week 3</a> | <strong>Lab Assets</strong> | <a href="../day-11-plugin-anatomy.md">Day 11 ➡️</a>
</p>
