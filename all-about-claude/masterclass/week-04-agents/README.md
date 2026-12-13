# Week 4 — Autonomous Agents in Production

> **Theme:** Everything so far runs when a human types. This week it runs when an alert fires — and you build the evidence that it should be allowed to.

> **Interactive week page:** **[Open Week 4 in your browser →](https://pxkundu.github.io/AIOps-Bootcamp/all-about-claude/masterclass/week-04-agents/)** — day-by-day index, lab-asset tour and a progress tracker.
> No server needed offline either: open [`index.html`](index.html) from this folder.

---

## Why this week exists

Three weeks in, Northwind has a governed, distributed, evaluated capability. An engineer opens Claude Code at 02:14, types "checkout is slow," and gets a diagnosis grounded in real telemetry with a measured accuracy score.

The engineer is still the bottleneck. They have to wake up, read the page, open a laptop, and type. The diagnosis that takes Claude ninety seconds waits eleven minutes for a human to request it.

Closing that gap is the obvious next move and the most dangerous one in the program. An agent that acts on its own is not "the same thing, faster." It is a different risk category, because every assumption that held while a human sat in the loop — someone read the output, someone noticed the weird tool call, someone would have stopped it — stops holding.

So this week is not really about making the agent autonomous. The technical part of that is a day's work. **It is about building the evidence that autonomy is warranted, the rails that bound it when it is wrong, and the rollout that earns trust one tier at a time.** Teams that skip to the end ship an agent nobody trusts, and it gets switched off after its first bad week.

---

## 🎯 Learning objectives

By Friday you will be able to:

1. **Run an agent loop** two ways — self-hosted with the Agent SDK, or hosted on Claude Managed Agents — and say which fits a given job
2. **Define done with a rubric** so the agent grades itself in a separate context before claiming success
3. **Coordinate specialists** across context-isolated threads without them polluting each other
4. **Give an agent memory** that compounds across incidents, without letting an attacker write to it
5. **Gate autonomy with native rails**: permission policies, budgets, networking allowlists, iteration caps
6. **Roll out through shadow → gated → auto**, with the evidence required to advance a tier and a kill switch to retreat
7. **Adapt all of it across industries** where the binding constraint is regulatory, physical, or clinical rather than technical

---

## 📅 The week

| Day | Topic | Core question | Artifact |
|---|---|---|---|
| 16 | [The agent loop & the four primitives](day-16-agent-loop.md) | What actually runs when nobody is typing? | A graded autonomous triage session |
| 17 | [Multi-agent incident command](day-17-multi-agent.md) | When is a second agent worth it? | Coordinator + three specialists |
| 18 | [Memory: agents that learn](day-18-memory.md) | How does run #50 beat run #1? | A memory store with a poisoning defence |
| 19 | [Eval-driven agent development](day-19-agent-evals.md) | How do you know a change made it better? | Variant sweep + version rollback |
| 20 | [Production rollout: shadow → gated → auto](day-20-production-rollout.md) | What earns the right to act alone? | Scheduled deployment + tier criteria |

Plus [**Industry tracks**](industry-tracks.md) — the same capability rebuilt for financial services, healthcare, industrial operations, logistics and media, where the hard constraint is rarely the technology.

---

## 🧭 Anchor repositories

| Repo | What you use it for |
|---|---|
| [`claude-agent-sdk-python`](https://github.com/anthropics/claude-agent-sdk-python) | The self-hosted loop: `query()`, `ClaudeSDKClient`, in-process tools, hooks as Python functions |
| [`launch-your-agent`](https://github.com/anthropics/launch-your-agent) | `cma-primitives.md` — the best single inventory of Managed Agents, plus an examples bank spanning industries |
| [`claude-quickstarts`](https://github.com/anthropics/claude-quickstarts) | `agents/` and `autonomous-coding/` — a hand-rolled loop with `security.py`, worth reading for what the managed harness replaces |
| [`oncall-kit`](https://github.com/anthropics/oncall-kit) | The replay harness and blinded fixtures you have been scoring against since Week 2 |
| [Managed Agents cookbooks](https://platform.claude.com/cookbook/managed-agents-sre-incident-responder) | `sre_incident_responder` is this exact use case, built by Anthropic |

---

## 🔑 The six ideas this week turns on

### 1. Two harnesses, one decision

**Agent SDK** — you own the loop, it runs on your infrastructure, your network, your secrets. Maximum control, and you build retries, checkpointing, scheduling and sandboxing yourself.

**Claude Managed Agents (CMA)** — Anthropic runs the loop, tool execution, and a sandboxed Linux container. You define agent, environment, session, and events. Long-running, asynchronous and stateful work is the target.

The honest decision rule is not about features. **It is about where your data is allowed to be.** CMA is stateful by design, which means it is **not eligible for Zero Data Retention or a HIPAA BAA** — a fact that decides the question outright in several of this week's industry tracks, regardless of how good the ergonomics are.

### 2. An outcome is a stop condition, not a prompt

`user.define_outcome` takes a `description` and a **required `rubric`**, and spins up a grader **in a separate context window** that the agent's own reasoning cannot reach. The grader returns `satisfied`, `needs_revision`, `max_iterations_reached`, or `failed`.

This is Day 10's fresh-grader discipline promoted to a platform primitive. The agent no longer decides when it is done — a rubric does, and the grader has not seen the agent talk itself into anything.

### 3. `auto` is not a human checkpoint

The most important sentence in the permission docs, and the one that will bite a team that skims:

> **`auto` is not a human checkpoint**: a call the server judges safe runs before anyone sees it.

Three policies: `always_allow`, `always_ask`, `auto`. Only `always_ask` pauses for a person. If a human must review a tool call, `auto` is the wrong policy no matter how smart the evaluation is.

Worth knowing the defaults: the agent toolset is `always_allow`, **MCP toolsets are `always_ask`** — so a newly added MCP tool cannot run unapproved.

### 4. Memory is the payoff and the attack surface

A memory store is what makes run #50 smarter than run #1 — the `lessons.md` loop from Week 2, now surviving across sessions.

It is also writable state an agent fills from tool output, and tool output includes things strangers typed. The docs are blunt: `read_write` plus untrusted input means prompt injection can **poison memory for future sessions**. Day 13's injection stopped at one session. This one persists.

The structural defence is boring and effective: `read_only` for reference material, `read_write` only for narrow stores the agent writes in a controlled shape.

### 5. Autonomy is a tier you earn, not a switch you flip

```
Shadow  → runs on every incident, posts nowhere. You compare to the human.
Gated   → posts a diagnosis, proposes an action, waits for always_ask.
Auto    → acts alone, inside a named blast radius, with a kill switch.
```

Each tier has **numeric entry criteria** and a documented retreat. The thing that gets an agent switched off permanently is being promoted on vibes and then being wrong in front of an executive.

### 6. The binding constraint is usually not technical

At Northwind the limit is diagnosis accuracy. In the industry tracks it is a regulator's separation-of-duties rule, a BAA, a safety-instrumented system that must never see a network packet from a language model, or a change-freeze window that is contractual rather than technical.

An engineer who can only optimise accuracy will build the wrong thing in four of the five tracks.

---

## ✅ Week 4 deliverable

An **autonomous triage agent in shadow mode**, with the evidence to argue for promotion:

- [ ] A working agent loop — SDK or CMA, with the choice justified in writing
- [ ] An outcome rubric that fails a diagnosis missing evidence links
- [ ] A coordinator plus at least two specialists, with measured benefit over a single agent
- [ ] A memory store that compounds, with `read_only` where input is untrusted
- [ ] A variant sweep over at least three configurations, scored on the Week 2 holdouts
- [ ] A scheduled deployment running shadow mode on real incidents
- [ ] **A promotion packet**: tier criteria, current numbers, blast radius, kill switch, and the rollback you have actually tested
- [ ] One industry track adapted from [`industry-tracks.md`](industry-tracks.md) with its binding constraint named

Graded against the Week 4 rubric in [`ASSESSMENT.md`](../ASSESSMENT.md#week-4--autonomy).

---

## ⚠️ The failure mode to avoid this week

Demoing autonomy before measuring it.

An agent that correctly diagnoses three incidents in a row is an agent that has correctly diagnosed three incidents. It is not evidence of anything, and presenting it as such is how a program loses its credibility in a single meeting.

Shadow mode exists to generate the boring number that survives scrutiny: *over 40 real incidents, the agent's first hypothesis matched the postmortem root cause 73% of the time, against 61% for the median responder.* That sentence is worth more than any demo, and Day 20 is built around earning it.

---

<p align="center">
  <a href="../week-03-plugins-mcp/day-15-cicd-gates.md">⬅️ Week 3 Day 15</a> | <strong>Week 4</strong> | <a href="day-16-agent-loop.md">Day 16 ➡️</a>
</p>
