# Week 3 — Plugins, MCP and the Governed Toolchain

> **Theme:** Skills teach Claude *what to do*. Plugins and MCP decide *what it is allowed to touch* — and distribute that decision to 180 engineers without asking each of them to get it right.

> **Interactive week page:** **[Open Week 3 in your browser →](https://pxkundu.github.io/AIOps-Bootcamp/all-about-claude/masterclass/week-03-plugins-mcp/)** — day-by-day index, lab-asset tour and a progress tracker.
> No server needed offline either: open [`index.html`](index.html) from this folder.

---

## Why this week exists

At the end of Week 2 you have a skill pack that diagnoses Northwind incidents better than a baseline, with a score to prove it. It lives in one directory on one laptop.

Two problems stand between that and production, and they are different problems.

**Distribution.** Getting the pack onto 180 machines is the easy half. Keeping them on the *same version*, rolling back a bad reference file, and knowing who is running what — that is the hard half, and copying directories does not solve it.

**Capability.** Your skills talk about `metrics` and `deploys` as capabilities. Something has to actually connect them to Prometheus and ArgoCD. The moment you do that, your agent stops being a text generator and starts being a thing with access to production systems. Everything about the risk calculation changes.

This week handles both, and it handles the second one first in your thinking. A plugin is a distribution mechanism. It is also, unavoidably, a supply-chain surface — a git source clones an entire repository onto an engineer's disk, and the dangerous code is rarely in the file you reviewed.

---

## 🎯 Learning objectives

By Friday you will be able to:

1. **Package** commands, agents, skills, hooks and MCP servers into one installable plugin
2. **Enforce policy deterministically** with hooks, instead of asking a model nicely in `CLAUDE.md`
3. **Bind `STACK.md` capabilities to real systems** over MCP, with read-only credentials and tool-level permissions
4. **Run a private marketplace** with SHA-pinned sources and a written admission policy
5. **Review plugins for what they actually do** — broad-scope hooks, undisclosed telemetry, and descriptions that do not match behaviour
6. **Gate merges with automated review** tuned so engineers do not learn to ignore it

---

## 📅 The week

| Day | Topic | Core question | Artifact |
|---|---|---|---|
| 11 | [Plugin anatomy](day-11-plugin-anatomy.md) | What are the five things a plugin can ship? | `nw-aiops` plugin skeleton |
| 12 | [Hooks as policy enforcement](day-12-hooks-policy.md) | How do you make a rule that cannot be argued with? | `hooks.json` + guard scripts |
| 13 | [MCP: connecting the real stack](day-13-mcp-integration.md) | How do capabilities become connections? | `.mcp.json` + bound `STACK.md` |
| 14 | [A private enterprise marketplace](day-14-private-marketplace.md) | How do 180 engineers install this safely? | `marketplace.json` + admission policy |
| 15 | [CI/CD gates](day-15-cicd-gates.md) | What blocks a bad change from merging? | Security + validation workflows |

---

## 🧭 Anchor repositories

| Repo | What you use it for |
|---|---|
| [`claude-plugins-official`](https://github.com/anthropics/claude-plugins-official) | A real marketplace: `marketplace.json` with SHA-pinned sources, an LLM admission policy with a JSON output schema, and seven CI workflows |
| [`knowledge-work-plugins`](https://github.com/anthropics/knowledge-work-plugins) | Domain plugins (`engineering`, `data`, `operations`) bundling skills with `.mcp.json` and `CONNECTORS.md` |
| [`claude-code-security-review`](https://github.com/anthropics/claude-code-security-review) | The security review GitHub Action, plus its false-positive filtering design |
| [Claude Code docs](https://code.claude.com/docs/en/plugins/components.md) | Plugin manifest reference, the hooks reference, and the MCP reference |

---

## 🔑 The five ideas this week turns on

### 1. A plugin is five things in a directory

Commands (`/slash` entry points), agents (subagent definitions), skills (Week 2's work), hooks (lifecycle handlers), and MCP servers (connections). One manifest, one install, one version number.

The reason this matters is the version number. "Everyone copy the skills folder" has no answer to *"which version broke it?"*

### 2. Hooks are enforcement; prompts are suggestions

`CLAUDE.md` rule 1 says propose, don't act. A sufficiently convinced model can talk itself past it — that is what instructions are.

A `PreToolUse` hook that exits 2 is not an instruction. It is a program that returns a blocking error, and no amount of reasoning gets around it. Everything you genuinely cannot allow belongs in a hook.

### 3. MCP turns capability names into real access

Week 2's `STACK.md` said `metrics` → Prometheus. Day 13 makes that a live connection, which means the read-only posture you *wrote down* becomes a credential you have to actually scope.

And it brings a new threat: tool output is now attacker-influenced input. A Slack message in an incident thread is data, never instruction — `CLAUDE.md` rule 7 stops being theoretical this week.

### 4. The review bar is "handles data responsibly," not "isn't malicious"

This is the sentence from Anthropic's own plugin admission policy worth tattooing somewhere. A plugin can be entirely non-malicious and still fail review because it observes more than its stated purpose justifies, or because its install description does not disclose what it actually does.

The three machine-checkable tests: **broad-scope hooks**, **undisclosed telemetry**, and **description matches behaviour**.

### 5. A noisy gate is a disabled gate

An automated reviewer that flags everything teaches engineers to click through it, and then it protects nothing. Anthropic's own security action instructs the model to report only findings it is **over 80% confident are exploitable**, with explicit hard exclusions.

Tuning for precision over recall is not laziness. It is the only way the gate survives contact with a team under deadline.

---

## ✅ Week 3 deliverable

A **published, installable plugin** with a governed path to production:

- [ ] `nw-aiops/` — commands, agents, Week 2's skills, hooks, MCP servers
- [ ] `hooks/hooks.json` — deterministic enforcement of the PCI and production boundaries
- [ ] `.mcp.json` — every `STACK.md` capability bound, read-only, with tool-level permissions
- [ ] `marketplace.json` — SHA-pinned, with a written admission policy and output schema
- [ ] `.github/workflows/` — validation, security review, and plugin scanning
- [ ] A **red-team log**: five attempts to get past your own hooks, and what happened

Graded against the Week 3 rubric in [`ASSESSMENT.md`](../ASSESSMENT.md#week-3--plugins-mcp--governance).

---

## ⚠️ The failure mode to avoid this week

Building the marketplace before building the policy.

The infrastructure is a weekend's work and feels like progress. The hard artifact is the document that answers *"on what grounds would we reject a plugin?"* — and a marketplace without one is just a faster way to distribute whatever someone wrote on Friday afternoon.

Day 14 writes the policy first and the plumbing second, deliberately.

---

<p align="center">
  <a href="../week-02-skills/day-10-skill-evals.md">⬅️ Week 2 Day 10</a> | <strong>Week 3</strong> | <a href="day-11-plugin-anatomy.md">Day 11 ➡️</a>
</p>
