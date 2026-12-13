# Week 1 — Foundations & the Agentic Operating Model

> **Theme:** You cannot govern what you do not understand. This week builds both the mental model and the control plane.

> **Interactive week page:** **[Open Week 1 in your browser →](https://pxkundu.github.io/AIOps-Bootcamp/all-about-claude/masterclass/week-01-foundations/)** — day-by-day index, lab-asset tour and a progress tracker.
> No server needed offline either: open [`index.html`](index.html) from this folder.

---

## Why this week exists

The temptation in week one is to jump straight to building something impressive. Resist it. Northwind's CISO has already rejected one AI rollout, and the thing that gets your second attempt approved is not a better demo — it is being able to answer *what is it allowed to touch*, *what does it cost*, and *how would we know if it went wrong*.

So this week you build the boring half first: routing policy, repository context, permission model, telemetry. By Friday you will have a Claude Code setup that a platform team could actually hand to 180 engineers, and a dashboard that tells you what they are spending.

The capability comes in Week 2. It lands on something solid.

---

## 🎯 Learning objectives

By Friday you will be able to:

1. **Route workloads to models by economics, not habit** — and show the cost and latency numbers behind each choice
2. **Write a `CLAUDE.md` that changes agent behaviour** — build commands, architectural constraints, authorised deployment pathways
3. **Budget a 1M-token context deliberately** — using prompt caching, context editing and progressive disclosure rather than hoping it fits
4. **Define a least-privilege permission model** — allowlists, deny rules, sandboxing, and a PCI redaction boundary
5. **Instrument Claude Code with OpenTelemetry** — cost per model, per user, per team, with an ROI formula attached

---

## 📅 The week

| Day | Topic | Core question | Artifact |
|---|---|---|---|
| 1 | [The model landscape & routing economics](day-01-model-landscape.md) | Which model, for which job, at what cost? | `docs/policy/model-routing-policy.md` |
| 2 | [Claude Code as a platform surface](day-02-claude-code-setup.md) | How does the agent learn how *we* build? | `CLAUDE.md` + `.claude/settings.json` |
| 3 | [Context engineering at 1M tokens](day-03-context-engineering.md) | What goes in the window, and what does it cost? | `docs/policy/context-budget.md` |
| 4 | [Security, sandboxing & permissions](day-04-security-sandboxing.md) | What is it allowed to touch? | `.claude/settings.json` deny rules + redaction |
| 5 | [Telemetry, cost attribution & ROI](day-05-telemetry-roi.md) | What does it cost and what does it save? | OTel collector + Grafana dashboard |

---

## 🧭 Anchor repositories

Clone these if you have not (see [`SETUP.md`](../SETUP.md)). This week reads them directly.

| Repo | What you use it for |
|---|---|
| [`claude-code-playground`](https://github.com/anthropics/claude-code-playground) | Real `CLAUDE.md` files, `settings.json` examples, hooks and mods from Anthropic's DevRel team |
| [`claude-code-monitoring-guide`](https://github.com/anthropics/claude-code-monitoring-guide) | OTel collector config, Prometheus scrape config, Grafana dashboard JSON, ROI methodology |
| [`sandbox-runtime`](https://github.com/anthropics/sandbox-runtime) | Filesystem and network restriction enforcement |
| [`cwc-workshops`](https://github.com/anthropics/cwc-workshops) | The `rightmodel/` workshop — auditing an eval suite across models and effort levels |

> **On the playground repo:** its README is explicit that it is *"not best-practice canon — treat it as 'here is what we did', not 'here is what you should do'."* That framing is exactly why it is valuable. You are reading how a team that uses this tool daily actually configures it, not an idealised reference.

---

## 🔑 The four ideas this week turns on

### 1. Model choice is a routing decision, not a preference

Five models are in the current lineup, spanning an 80× price range on input tokens. Treating that as "use the best one" is how a $4,000 budget becomes $40,000. Day 1 builds the routing table.

### 2. `CLAUDE.md` is organisational memory, not documentation

A README tells a human what the project is. A `CLAUDE.md` tells an agent what it is *allowed to do* and in what order. The difference shows up the first time an agent runs `npm install` in a `pnpm` repo.

### 3. Context is a budget with a cache

A 1M-token window does not mean you should fill it. Stable prefixes — skill bodies, reference files, system instructions — are cacheable. Volatile content is not. Structuring for that distinction is most of what context engineering means in practice.

### 4. Permissions are a product decision

Every allowlist entry is a trade between capability and blast radius. Day 4 makes those trades explicit and writes them down, because "we were careful" is not an answer in a security review.

---

## ✅ Week 1 deliverable

A **governed Claude Code setup** in `~/northwind-aiops`, containing:

- [ ] `docs/policy/model-routing-policy.md` — workload → model, with cost and latency rationale
- [ ] `CLAUDE.md` — build commands, constraints, authorised deployment pathway
- [ ] `.claude/settings.json` — permission allowlist and deny rules
- [ ] `docs/policy/context-budget.md` — what goes in the window and what gets cached
- [ ] `observability/` — OTel collector config, Prometheus scrape job, Grafana dashboard
- [ ] A Grafana panel showing **cost by model** and **cost by user**

Graded against the Week 1 rubric in [`ASSESSMENT.md`](../ASSESSMENT.md#week-1--the-control-plane).

---

## ⚠️ The failure mode to avoid this week

Treating configuration as paperwork and rushing to Week 2.

The single most common way these rollouts die is that someone builds an impressive triage agent in week two, cannot answer a permissions question in week six, and the whole thing gets shelved. The `CLAUDE.md` you write on Day 2 is the file you will edit most often for the rest of the program — it is the control surface, not the cover sheet.

---

<p align="center">
  <a href="../SCENARIO.md">⬅️ Scenario</a> | <strong>Week 1</strong> | <a href="day-01-model-landscape.md">Day 1 ➡️</a>
</p>
