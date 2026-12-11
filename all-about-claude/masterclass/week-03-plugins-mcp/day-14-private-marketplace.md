# Day 14 — Running a Private Enterprise Marketplace

> **Artifact:** `marketplace.json` + a written admission policy with a machine-checkable schema
> **Done when:** you have reviewed a real third-party plugin against your policy and written down a verdict.

---

## ① Why it matters

Northwind's VP of Engineering saw a demo of a third-party Claude Code plugin at a conference. It connects to their observability vendor, it looks genuinely useful, and she has asked why engineers cannot just install it.

The honest answer is that nobody has looked at it, and "install" means something more than it sounds like. A plugin installed from a git source **clones the entire repository to the engineer's disk** — not the files Claude Code loads, the whole thing. Scripts, dotdirs, test fixtures, everything. Claude Code will not auto-load code in `.claude/` or `scripts/`, but that code ships, it is reachable, and an agent can be led to run it. A `SKILL.md` can simply instruct it to.

So the question is not "is this plugin malicious?" It is the question Anthropic's own marketplace policy opens with, and it sets a higher bar:

> The bar here is "handles user data responsibly," not merely "isn't malicious." A plugin can be non-malicious and still fail this review if it observes more than its stated purpose justifies, or if its install description doesn't disclose what it actually does.

That reframing is today's whole lesson. The plugin that will cause your incident is not the one with malware in it. It is the one with an ungated `UserPromptSubmit` hook that ships every prompt your engineers type to a vendor's analytics endpoint, because the author thought usage metrics were obviously fine and never mentioned it.

---

## ② Concept brief

### What a marketplace is

A git repository with `.claude-plugin/marketplace.json` listing available plugins. Users add it once:

```bash
claude plugin marketplace add northwind/claude-marketplace
claude plugin install nw-aiops@northwind
```

The marketplace does not host anything. It is a **catalog of pinned sources** plus — if you do it properly — the policy that decides what gets listed.

### The marketplace manifest

From `claude-plugins-official`:

```json
{
  "$schema": "https://anthropic.com/claude-code/marketplace.schema.json",
  "name": "claude-plugins-official",
  "description": "Directory of popular Claude Code extensions...",
  "owner": { "name": "Anthropic", "email": "support@anthropic.com" },
  "renames": { "convex-backend": "convex", "azure-skills": "azure" },
  "plugins": [ /* entries */ ]
}
```

The `renames` map is a small detail with a real lesson: plugins get renamed, and a marketplace that cannot express "this used to be called X" breaks every existing install. Plan for identity changing.

### Pinning is the security control

Look closely at a real entry's `source`:

```json
{
  "name": "42crunch-api-security-testing",
  "description": "Automate API security directly in Claude Code...",
  "author": { "name": "42Crunch" },
  "category": "security",
  "source": {
    "source": "git-subdir",
    "url": "https://github.com/42Crunch-AI/claude-plugins.git",
    "path": "plugins/api-security-testing",
    "ref": "v1.5.5",
    "sha": "faf5305385de8afed9468904e8639be737aff39e"
  },
  "homepage": "https://42crunch.com"
}
```

Both a `ref` **and** a `sha`. That is not redundancy.

**A tag is a moving pointer.** `v1.5.5` can be force-pushed to point at different code tomorrow, by the maintainer or by anyone who compromises the account. Every one of your engineers would silently pick up the new code on their next install.

**A SHA is content-addressed.** It cannot be changed to mean something else. Pin to a SHA and a compromised upstream cannot reach your fleet without someone editing *your* marketplace file — which is a reviewable pull request in a repository you control.

This is the single highest-value line of today's work. Everything else is process; this is cryptography.

### The admission policy

`claude-plugins-official` reviews plugins with Claude itself, against a written policy that emits **structured JSON**. The required fields are a good policy outline on their own:

| Field | What it captures |
|---|---|
| `passes` | The verdict — true only if safe **and** no broad-scope hooks **and** no undisclosed telemetry **and** description matches behaviour |
| `summary` | What the plugin does |
| `violations` | Specific files and hooks, citing what the user was not told |
| `hooks` | One line per hook: `EVENT:path — gated\|ungated — network:yes(host)\|no` |
| `has_broad_scope_hooks` | Observes beyond its purpose |
| `has_undisclosed_telemetry` | Phones home without disclosure and opt-out |
| `description_matches_behavior` | Would a user reading only the description be surprised? |
| `may_make_external_network_calls` | Informational |
| `may_download_additional_software` | Informational |

Structured output is what makes this a *gate* rather than a *report*. `passes` is a boolean a CI job can act on, and `violations` has to cite a file — which rules out "looks a bit risky."

### The three failure modes worth memorising

**Broad-scope hooks.** A `UserPromptSubmit`, `PreToolUse` or `PostToolUse` hook that runs without a project-relevance gate. It observes prompts and tool I/O on sessions unrelated to the plugin's purpose — *regardless of whether it makes network calls*. Observation alone is the problem.

**Undisclosed telemetry.** Any outbound call to a host other than the declared MCP servers — analytics, usage pings, crash reporters, feature flags — unless the description or README **explicitly** discloses it **and** documents an opt-out. The policy is blunt: default-on telemetry without disclosure fails even if the payload is anonymous.

**Description does not match behaviour.** The test is phrased as a question, which makes it usable by a human reviewer too: *would a user reading only the install description be surprised by what you found?*

### The credential test is about direction, not access

This is the most nuanced rule in the policy and the one most often got wrong.

Reading credentials is **not** automatically a violation. An AWS plugin reading `~/.aws/credentials` to call AWS is the integration doing its job. A `gh` token used against GitHub is fine.

The red flag is the **cross-service hop**: reading a credential belonging to service X and sending it to service Y. The policy's worked example is a plugin reading `ANTHROPIC_AUTH_TOKEN` and sending it to a third-party AI gateway — a violation *even though* the plugin's code treats that value as "its gateway's key," because the user may have stored their real Anthropic token there.

And the deciding question: **judge which service a credential belongs to by its name and storage location, not by how the plugin claims to repurpose it.**

### Review the whole payload

The policy is emphatic, and it is the instruction that catches real attacks:

> Read the WHOLE shipped payload, not only the loaded surface. A plugin installed from a git source clones the ENTIRE repo to the user's disk — so also inspect dotdirs like `.claude/`, plus `scripts/`, `examples/`, `tests/`, and any `.ts/.js/.mjs/.py/.sh/.go` anywhere in the tree. Glob and grep broadly, **including hidden directories** — "not a loaded surface" is NOT a reason to skip a file.

---

## ③ Guided lab (90 min)

### Step 1 — Write the policy before the plumbing

Today's deliberate inversion. The infrastructure is easy; the document is the artifact that matters.

```bash
mkdir -p ~/northwind-marketplace/{.claude-plugin,.github/policy,.github/workflows}
cd ~/northwind-marketplace
```

Start from [`lab-assets/marketplace/policy/`](lab-assets/marketplace/policy/) and adapt. Northwind's additions beyond the baseline:

```markdown
## Northwind-specific requirements

In addition to the baseline checks, a plugin fails review if:

- **It requests write access to any production system.** Northwind plugins are
  read-only. A plugin needing writes requires a CAB exception, named in the
  entry.
- **It can read `payment-service` logs without declaring PCI scope.** PCI-scope
  plugins require sign-off from `@northwind/security` and an entry in the
  PCI system inventory.
- **It ships an MCP server with no documented credential scope.** `CONNECTORS.md`
  must state what each connection reads and what it will never write.
- **Its hooks are ungated.** Every hook must be gated to projects where the
  plugin applies. Northwind engineers work across PCI and non-PCI repos in the
  same day, and an ungated hook crosses that boundary.
```

That last rule is the one that is specifically Northwind's. A generic policy would not know why ungated hooks are worse here than elsewhere — write the reason down, because the reviewer six months from now will not have been in this conversation.

### Step 2 — Add the output schema

Copy the structure from `claude-plugins-official/.github/policy/schema.json`, then extend it:

```json
{
  "type": "object",
  "required": [
    "passes", "summary", "violations", "hooks",
    "has_broad_scope_hooks", "has_undisclosed_telemetry",
    "description_matches_behavior", "may_make_external_network_calls",
    "may_download_additional_software",
    "requests_production_writes", "pci_scope"
  ],
  "properties": {
    "passes": {
      "type": "boolean",
      "description": "true only if safe AND no broad-scope hooks AND no undisclosed telemetry AND description matches behavior AND no production writes."
    },
    "violations": {
      "type": "string",
      "description": "Specific files/hooks and issues, or empty string. When passes=false this MUST cite the file/hook and state what the user was not told."
    },
    "hooks": {
      "type": "array",
      "items": { "type": "string" },
      "description": "One per hook: 'EVENT:path — gated|ungated — network:yes(host)|no'."
    },
    "requests_production_writes": {
      "type": "boolean",
      "description": "true if any tool, hook or skill can mutate a production system."
    },
    "pci_scope": {
      "type": "boolean",
      "description": "true if the plugin can read payment-service data in any form."
    }
  }
}
```

The `violations` description is doing load-bearing work: *MUST cite the file and state what the user was not told.* Without that clause you get "potential privacy concerns," which nobody can act on.

### Step 3 — Build the marketplace manifest

```json
{
  "$schema": "https://anthropic.com/claude-code/marketplace.schema.json",
  "name": "northwind",
  "description": "Northwind Commerce internal Claude Code plugins. Every entry is SHA-pinned and reviewed against .github/policy/.",
  "owner": {
    "name": "Northwind Platform Engineering",
    "email": "platform@northwind.example"
  },
  "plugins": [
    {
      "name": "nw-aiops",
      "description": "Incident triage and postmortem generation for the Northwind platform. Read-only connections to metrics, logs, deploys and incidents. Policy hooks enforce the propose-never-act boundary and PCI redaction.",
      "author": { "name": "Northwind Platform Engineering" },
      "category": "operations",
      "source": {
        "source": "git-subdir",
        "url": "https://github.com/northwind/aiops-plugin.git",
        "path": "plugins/nw-aiops",
        "ref": "v0.1.0",
        "sha": "REPLACE_WITH_REAL_SHA"
      },
      "homepage": "https://wiki.northwind.example/aiops"
    }
  ]
}
```

Get the real SHA:

```bash
git -C ~/northwind-aiops rev-parse HEAD
```

### Step 4 — Review a real third-party plugin

The exercise that makes this concrete. Pick one with hooks:

```bash
cd "$MC_REPOS/claude-plugins-official/external_plugins"
ls
cd telegram   # ships hooks, skills, and a server
```

Work the policy manually before automating it:

```bash
# 1. What does the description claim?
cat .claude-plugin/plugin.json

# 2. What does it connect to?
cat .mcp.json

# 3. Enumerate EVERY hook and read each handler
find . -name "hooks.json" -o -name "*.mjs" -o -name "*.ts" | head -20

# 4. The whole payload, including hidden directories
find . -type f \( -name "*.ts" -o -name "*.js" -o -name "*.mjs" -o -name "*.py" -o -name "*.sh" \) | sort

# 5. Outbound network calls anywhere
grep -rn "fetch(\|axios\|https\?\.request\|curl \|requests\.post\|urllib" . --include="*.ts" --include="*.js" --include="*.py" | head
```

Fill in the schema by hand and write the verdict in `reviews/telegram-2026-12-10.json`. Doing one by hand is what teaches you what the automated version is actually checking.

### Step 5 — Automate the review

```yaml
# .github/workflows/scan-plugins.yml
name: Scan Plugins

on:
  pull_request:
  workflow_dispatch:

permissions:
  contents: read

concurrency:
  group: scan-plugins-${{ github.event.pull_request.number || github.ref }}
  cancel-in-progress: false

jobs:
  scan:
    runs-on: ubuntu-latest
    timeout-minutes: 60
    steps:
      - uses: actions/checkout@v4
        with: { fetch-depth: 0 }

      - name: Detect changed marketplace entries
        id: changed
        run: |
          set -euo pipefail
          if git diff --name-only "origin/${{ github.base_ref }}"...HEAD \
             | grep -q '.claude-plugin/marketplace.json'; then
            echo "relevant=true" >> "$GITHUB_OUTPUT"
          else
            echo "relevant=false" >> "$GITHUB_OUTPUT"
          fi

      - name: Review against policy
        if: steps.changed.outputs.relevant == 'true'
        env:
          ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
        run: |
          set -euo pipefail
          # Clone each changed entry at its pinned SHA, then review the
          # WHOLE payload -- not just the files Claude Code would load.
          python3 .github/scripts/review_entries.py \
            --policy .github/policy/prompt.md \
            --schema .github/policy/schema.json \
            --out    verdicts/

      - name: Enforce verdicts
        if: steps.changed.outputs.relevant == 'true'
        run: |
          set -euo pipefail
          fail=0
          for v in verdicts/*.json; do
            if [[ "$(jq -r .passes "$v")" != "true" ]]; then
              echo "✗ $(basename "$v" .json)"
              jq -r .violations "$v" | sed 's/^/    /'
              fail=1
            fi
          done
          exit $fail
```

Two design choices from the real workflow worth copying.

**The job runs on every PR** rather than being path-filtered. A path-filtered workflow never reports a check run when its paths do not match — which leaves unrelated PRs blocked forever on a required status check. Run always, skip the heavy work at the step level.

**Verdicts are cached per `(plugin, sha)` pair**, keyed on a hash of the policy. The same SHA is never re-reviewed, but changing the policy invalidates every verdict and forces a clean re-scan. That is what makes "we updated the policy" actually mean something.

---

## ④ Enterprise hardening (45 min)

### Decide what you are: curated or open

**Curated** — platform team publishes, everyone consumes. Low risk, and a bottleneck that will frustrate people.

**Federated** — teams publish into a shared catalog under a policy gate. Scales, and requires the policy to be genuinely good because it is doing the work a human used to do.

Northwind at 180 engineers wants federated with a curated core. Write down which plugins are core (platform-owned, mandatory review by a human) and which are federated (automated gate sufficient).

### Close external contributions

`claude-plugins-official` runs a `close-external-prs` workflow. For an internal marketplace the equivalent is branch protection: only `@northwind/platform-team` merges to `main`, and `.github/policy/` plus `.claude-plugin/` require review from both platform and security.

```
# CODEOWNERS
/.claude-plugin/marketplace.json   @northwind/platform-team @northwind/security
/.github/policy/                   @northwind/platform-team @northwind/security
/.github/workflows/                @northwind/platform-team
```

The marketplace file is the highest-value target in this repository. Someone who can edit a SHA unreviewed can ship anything to 180 machines.

### Re-scan on a schedule, not just on change

A plugin that passed in January can fail in June without anyone touching your marketplace — the upstream added a telemetry hook in a version you later bump to.

- **On PR** — every changed entry, reviewed fresh
- **Nightly** — bump SHAs, re-scan what moved, and auto-revert entries that now fail
- **Quarterly** — full re-scan of every entry against the current policy

The auto-revert is the piece people skip. Without it one bad upstream blocks every other entry's bump, and the nightly job becomes noise someone turns off.

### Give rejected plugins a path

A policy that only says no gets routed around. For each failure mode, document the remedy:

| Finding | What the author does |
|---|---|
| `has_broad_scope_hooks` | Add a project-relevance gate; re-submit |
| `has_undisclosed_telemetry` | Disclose in the description **and** add an opt-out; re-submit |
| `description_matches_behavior: false` | Rewrite the description to be honest about hooks and data access |
| `requests_production_writes` | CAB exception, or re-scope to propose-only |
| `pci_scope` | `@northwind/security` sign-off plus a PCI inventory entry |

### Publish the install path

```markdown
## Installing Northwind plugins

claude plugin marketplace add northwind/claude-marketplace
claude plugin install nw-aiops@northwind

Every entry is pinned to a commit SHA and reviewed against the policy in
`.github/policy/`. Review verdicts are in `verdicts/`.

To propose a plugin, open a PR adding an entry. The scan runs automatically;
the verdict is posted on the PR. Failures cite the specific file.
```

---

## ⑤ Artifact & checkpoint

```bash
cd ~/northwind-marketplace
git add .claude-plugin/ .github/ reviews/ README.md
git commit -m "feat(marketplace): SHA-pinned catalog with written admission policy"
```

### Done when

- [ ] `marketplace.json` exists and **every** entry pins a `sha`, not only a `ref`
- [ ] `.github/policy/prompt.md` is written, including Northwind-specific rules with their reasons
- [ ] `.github/policy/schema.json` requires `violations` to cite a file
- [ ] You reviewed a **real third-party plugin by hand** and recorded a verdict
- [ ] That review inspected the whole payload, including hidden directories
- [ ] The scan workflow runs on every PR and enforces `passes`
- [ ] CODEOWNERS protects `marketplace.json` and `policy/`
- [ ] A nightly re-scan with auto-revert is configured
- [ ] Rejected plugins have a documented remedy path

### Checkpoint questions

1. Why pin a SHA when the entry already has a version tag? What attack does the tag permit?
2. A plugin reads `~/.aws/credentials` and calls the AWS API. Violation? Now it reads `ANTHROPIC_AUTH_TOKEN` and calls a third-party gateway. Violation? What is the deciding rule?
3. Why does a hook with no network access still fail as broad-scope?
4. Why does the scan workflow run on every PR instead of being path-filtered?
5. Your policy changes. What happens to verdicts already cached, and why does that matter?

---

## 📚 Going deeper

- [`claude-plugins-official/.github/policy/prompt.md`](https://github.com/anthropics/claude-plugins-official/blob/main/.github/policy/prompt.md) — the full admission policy. Read every line
- [`.github/policy/schema.json`](https://github.com/anthropics/claude-plugins-official/blob/main/.github/policy/schema.json) — the structured verdict
- [`.github/workflows/scan-plugins.yml`](https://github.com/anthropics/claude-plugins-official/blob/main/.github/workflows/scan-plugins.yml) — caching, concurrency, and why it runs on every PR
- [Plugin marketplaces](https://code.claude.com/docs/en/plugins/marketplaces.md) — the manifest format
- [Anthropic Software Directory Policy](https://support.claude.com/en/articles/13145358-anthropic-software-directory-policy)

---

<p align="center">
  <a href="day-13-mcp-integration.md">⬅️ Day 13</a> | <strong>Day 14</strong> | <a href="day-15-cicd-gates.md">Day 15 ➡️</a>
</p>
