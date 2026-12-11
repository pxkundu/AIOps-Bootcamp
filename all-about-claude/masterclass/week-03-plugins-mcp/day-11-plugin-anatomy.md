# Day 11 — Plugin Anatomy: Commands, Agents, Skills, Hooks, MCP

> **Artifact:** `nw-aiops/` — a plugin bundling Week 2's work, installable with one command
> **Done when:** `claude plugin validate` passes and a teammate installs it without reading instructions.

---

## ① Why it matters

Northwind's rollout plan for the Week 2 skill pack was a Slack message: *"clone this repo and copy `.claude/skills/` into your project."*

Three weeks later, here is the state of the fleet. Forty engineers ran it. Eleven are on a version from before the `bad-deploy` reference was corrected, and their diagnoses still blame the most recent deploy. Four copied it into a repo that gets committed, so the skills are now duplicated in three codebases with three sets of local edits. Nobody knows which group anyone is in, and when a reference file turns out to be wrong there is no way to recall it.

None of this is a skills problem. It is a *packaging* problem, and it is the one that decides whether good work reaches people.

A plugin solves it the way package managers solve it everywhere: a manifest, a version, a source of truth, and an install command. The part specific to Claude Code is what a plugin is allowed to contain — because it is more than skills, and the extra components are what make it a governance boundary rather than a file-copying convenience.

---

## ② Concept brief

### The five components

| Component | Lives in | What it is | Invoked by |
|---|---|---|---|
| **Commands** | `commands/*.md` | Slash-command entry points | A user typing `/nw-aiops:triage` |
| **Agents** | `agents/*.md` | Subagent definitions with their own context | Claude delegating a task |
| **Skills** | `skills/*/SKILL.md` | Week 2's work | Model-driven, via the `description` |
| **Hooks** | `hooks/hooks.json` | Lifecycle event handlers | Claude Code, automatically |
| **MCP servers** | `.mcp.json` | Connections to external systems | Tool calls |

Most plugins ship two or three. The `engineering` plugin in `knowledge-work-plugins` ships skills plus an `.mcp.json`. Yours will eventually ship all five, which is unusual and appropriate — you are packaging an operational capability, not a convenience.

### The manifest

`.claude-plugin/plugin.json` at the plugin root. Everything else — `skills/`, `commands/`, `hooks/` — goes at the root, **not** inside `.claude-plugin/`. That trips people up once.

The manifest is **optional**. Without one, Claude Code loads whatever it finds in the standard layout. Write one when you want metadata, a version, user configuration, or a component outside its default directory.

A real one, from `knowledge-work-plugins`:

```json
{
  "name": "engineering",
  "version": "1.2.0",
  "description": "Streamline engineering workflows — standups, code review, architecture decisions, incident response, and technical documentation. Works with your existing tools or standalone.",
  "author": { "name": "Anthropic" }
}
```

Four fields. The components are all discovered from the standard layout.

### Fields worth knowing

| Field | Why you care |
|---|---|
| `name` | Required if you have a manifest. Namespaces the commands: `/nw-aiops:triage` |
| `version` | **The field that makes rollback possible.** Semver |
| `description` | What the user reads at install time — and what the admission policy on Day 14 checks behaviour against |
| `author`, `homepage`, `repository`, `license` | Provenance. A marketplace entry without them is a yellow flag |
| `dependencies` | Other plugins this one needs |
| `defaultEnabled` | Whether it is on immediately after install |
| `userConfig` | Values Claude Code prompts the user for — with `sensitive: true` for tokens |
| `mcpServers` | Inline MCP config, as an alternative to `.mcp.json` |

Two behaviours to know, because they fail differently:

- An **unrecognised top-level field** is stripped and the plugin still loads. `claude plugin validate` reports it as a warning.
- An unrecognised key inside a **strict object** — `userConfig`, `channels`, `lspServers`, `monitors` — is an error, and **the plugin does not load**.

### `userConfig` is where tokens belong

```json
"userConfig": {
  "prometheus_url": {
    "type": "string",
    "title": "Prometheus base URL",
    "description": "e.g. https://prometheus.northwind.internal"
  },
  "grafana_token": {
    "type": "string",
    "title": "Grafana read-only API token",
    "sensitive": true
  }
}
```

Claude Code prompts at install and stores the value per-user. The alternative — committing a token, or telling 180 engineers to export an environment variable — is how credentials end up in git history.

### `${CLAUDE_PLUGIN_ROOT}`

A plugin does not know where it will be installed. Reference your own files through the variable:

```json
"mcpServers": {
  "northwind-metrics": {
    "command": "node",
    "args": ["${CLAUDE_PLUGIN_ROOT}/servers/metrics.js"]
  }
}
```

Hardcoded paths work on your machine and nowhere else — and it is exactly the kind of bug that surfaces during an incident rather than during testing.

### Commands versus skills

Both do work. They differ in *who decides*, and the distinction is worth getting right because it determines whether a capability gets used.

**A command is user-invoked.** The user types `/nw-aiops:postmortem INC-4471`. Deterministic entry point, explicit intent.

**A skill is model-invoked.** The user says "write this up" and the model decides the skill applies.

Use a command when the user knows exactly what they want and wants it now — a weekly report, a scaffold. Use a skill when the capability should surface on its own, which is most of incident response: the whole point is that the user does not have to know the skill exists at 3 AM.

Shipping both is reasonable. The command is the front door for people who know what they want; the skill catches everyone else.

---

## ③ Guided lab (90 min)

### Step 1 — Read two real plugins

```bash
cd "$MC_REPOS"
git clone --depth 1 https://github.com/anthropics/knowledge-work-plugins.git 2>/dev/null || true
git clone --depth 1 https://github.com/anthropics/claude-plugins-official.git 2>/dev/null || true

cat knowledge-work-plugins/engineering/.claude-plugin/plugin.json
ls knowledge-work-plugins/engineering/skills/
cat knowledge-work-plugins/engineering/.mcp.json
cat knowledge-work-plugins/engineering/CONNECTORS.md | head -40
```

`CONNECTORS.md` is the pattern worth stealing — a plugin that needs external connections documents them in one place the user reads *before* installing. It is `STACK.md`'s public-facing cousin.

Then look at a minimal one:

```bash
cat claude-plugins-official/external_plugins/github/.claude-plugin/plugin.json
cat claude-plugins-official/external_plugins/github/.mcp.json
```

```json
{
  "github": {
    "type": "http",
    "url": "https://api.githubcopilot.com/mcp/",
    "headers": { "Authorization": "Bearer ${GITHUB_PERSONAL_ACCESS_TOKEN}" }
  }
}
```

Three fields and an env-var reference. Most MCP config is this small.

### Step 2 — Scaffold `nw-aiops`

```bash
mkdir -p ~/northwind-aiops/plugins/nw-aiops/{.claude-plugin,commands,agents,skills,hooks}
cd ~/northwind-aiops/plugins/nw-aiops
```

Start from [`lab-assets/nw-aiops/`](lab-assets/nw-aiops/):

```json
{
  "name": "nw-aiops",
  "displayName": "Northwind AIOps",
  "version": "0.1.0",
  "description": "Incident triage and postmortem generation for the Northwind platform. Bundles the sev-triage and postmortem skills, read-only connections to metrics, logs, deploys and incidents, and policy hooks enforcing the propose-never-act boundary and PCI redaction.",
  "author": { "name": "Northwind Platform Engineering", "email": "platform@northwind.example" },
  "repository": "https://github.com/northwind/aiops-plugin",
  "license": "Apache-2.0",
  "keywords": ["aiops", "incident-response", "sre"],
  "userConfig": {
    "metrics_url": {
      "type": "string",
      "title": "Prometheus base URL",
      "description": "Base URL of your Prometheus, e.g. https://prometheus.northwind.internal"
    },
    "metrics_token": {
      "type": "string",
      "title": "Metrics read-only token",
      "description": "Read-only token. The plugin never performs writes.",
      "sensitive": true
    }
  }
}
```

Note the description. It names the skills, the connections, **and the hooks** — which is not decoration. Day 14's admission policy fails a plugin when a user reading only the description would be surprised by what it does. Writing it honestly now means it passes review later.

### Step 3 — Move Week 2's skills in

```bash
cp -r ~/northwind-aiops/.claude/skills/sev-triage    skills/
cp -r ~/northwind-aiops/.claude/skills/nw-postmortem skills/
```

Nothing inside the skills changes. That is the capability-binding payoff from Day 7 arriving on schedule — the skills refer to `metrics` and `logs`, so moving them into a plugin that supplies those connections requires no edits.

### Step 4 — Add a command

`commands/triage.md`:

```markdown
---
description: Triage a Northwind incident from an alert, incident ID, or description
---

Run the `sev-triage` skill against the incident described below.

Incident: $ARGUMENTS

Follow the skill's procedure exactly. Post the diagnosis in the standard
format. Do not execute any mitigation — propose it and stop.
```

Now `/nw-aiops:triage INC-4471` works as an explicit entry point, while the skill still fires on its own when someone says "checkout is slow."

### Step 5 — Add an agent

Agents are subagent definitions with their own context window. The natural fit here is the Day 10 grading rule: *the session that produced a diagnosis never grades it.*

`agents/diagnosis-grader.md`:

```markdown
---
name: diagnosis-grader
description: Grade an on-call diagnosis against what actually happened. Use when
  evaluating triage quality or running replay evaluation. Always runs in a fresh
  context — never grade a diagnosis produced in the current session.
tools: Read, Grep
---

You are grading an on-call diagnosis you did not write.

You receive exactly three things: what was knowable at detection time, the
diagnosis as posted, and what actually happened.

Grade ✅ / ⚠️ / ❌ / 🚫 per `eval/replay.md`. Check two hygiene boxes on every
diagnosis: the fresh-reader test, and whether every claim's evidence link
resolves.

Find the reason the grade should be LOWER. Argue for the lower grade where you
are torn. A diagnosis that reads well is the most common way a wrong grade gets
awarded.
```

The `tools` field is a real restriction, not a hint — a grader has no business editing files or running commands.

### Step 6 — Validate and install locally

```bash
cd ~/northwind-aiops/plugins/nw-aiops
claude plugin validate .
```

Fix everything it reports. Then load it without a marketplace:

```bash
cd ~/northwind-aiops
claude --plugin-dir ./plugins/nw-aiops
```

```
> /nw-aiops:triage payment-service error rate jumped to 11% at 14:03
```

Then the real test — does the skill still fire on its own?

```
> checkout has been slow for the last twenty minutes, any idea why?
```

If the command works but the skill no longer triggers, something in the move broke discovery. Check that `skills/` is at the plugin root and not under `.claude-plugin/`.

---

## ④ Enterprise hardening (45 min)

### Version from the first commit

`0.1.0` costs nothing today and is the only thing that makes this answerable in March:

> *"Eleven engineers are getting bad diagnoses. Which version are they on, and what changed?"*

Bump on every user-visible change. Tag the repo to match. Day 14 pins marketplace entries to a **commit SHA** rather than a tag — tags move, and a marketplace that trusts a moving reference is a marketplace an attacker can rewrite under you.

### Write `CONNECTORS.md` before anyone installs

Copy the pattern from `knowledge-work-plugins`. For each connection: what it is, what it reads, what it will never write, and what degrades without it.

This is the document your security reviewer reads. Having it ready converts a two-week review into a twenty-minute one, and that difference is usually what determines whether the plugin ships this quarter.

### Decide the trust boundary now

Three questions, answered in the README before the plugin spreads:

1. **Who can publish a new version?** CODEOWNERS on `.claude-plugin/` and `hooks/` at minimum.
2. **What does install actually do?** A git source clones the **entire repository** to disk. Everything in the repo ships, including files Claude Code never loads. Day 14 treats that as the review surface, because an attacker will.
3. **What is the blast radius of a bad version?** With read-only MCP and propose-only hooks: bad advice. With write access: an outage. That is the whole argument for the next two days.

### Keep the plugin out of application repos

```
northwind/aiops-plugin        ← the plugin. Versioned, reviewed, CODEOWNED.
northwind/platform            ← application code. Installs the plugin.
```

Vendoring the plugin into each application repo recreates the fleet-drift problem you are solving, one repository at a time.

---

## ⑤ Artifact & checkpoint

```bash
cd ~/northwind-aiops
git add plugins/nw-aiops/
git commit -m "feat(plugin): nw-aiops skeleton bundling Week 2 skills"
```

### Done when

- [ ] `claude plugin validate .` passes with no errors
- [ ] `plugin.json` has `name`, `version`, a description naming skills **and** hooks, author, repository, license
- [ ] Both Week 2 skills moved in **unchanged**
- [ ] At least one command and one agent
- [ ] Tokens live in `userConfig` with `sensitive: true` — not in any committed file
- [ ] The plugin loads via `--plugin-dir`, the command runs, **and the skill still auto-triggers**
- [ ] `CONNECTORS.md` exists
- [ ] The plugin lives in its own repository

### Checkpoint questions

1. A capability should be available at 3 AM without the responder knowing it exists. Command or skill, and why?
2. Why does `${CLAUDE_PLUGIN_ROOT}` exist, and what breaks without it?
3. An unrecognised key in `userConfig` versus an unrecognised top-level field — what is the difference in outcome?
4. Why pin marketplace entries to a SHA rather than a version tag?
5. Moving Week 2's skills into the plugin required no edits. Which Day 7 decision earned that?

---

## 📚 Going deeper

- [Plugin manifest reference](https://code.claude.com/docs/en/plugins/reference.md) — every field, with defaults
- [Plugin components](https://code.claude.com/docs/en/plugins/components.md) — what each does at runtime
- [`knowledge-work-plugins/engineering/`](https://github.com/anthropics/knowledge-work-plugins/tree/main/engineering) — ten skills, an `.mcp.json`, and `CONNECTORS.md`
- [`claude-plugins-official/external_plugins/`](https://github.com/anthropics/claude-plugins-official/tree/main/external_plugins) — dozens of minimal real manifests

---

<p align="center">
  <a href="README.md">⬅️ Week 3</a> | <strong>Day 11</strong> | <a href="day-12-hooks-policy.md">Day 12 ➡️</a>
</p>
