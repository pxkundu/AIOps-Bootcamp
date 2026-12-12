# Day 17 — Multi-Agent Incident Command

> **Artifact:** A coordinator with three scoped specialists, and a measurement showing whether it beat one agent
> **Done when:** you can state the case for *and against* your own roster with numbers.

---

## ① Why it matters

Multi-agent architectures are the most over-adopted pattern in this entire program. They look like org charts, they demo beautifully, and a large fraction of them are slower, costlier and worse than the single agent they replaced.

So start from the skeptical position, because it is usually correct: **a second agent must earn its place.**

There are exactly three reasons it does.

**Parallelism.** Four independent investigations — metrics, logs, deploys, dependencies — take as long as the slowest rather than their sum. During an incident, wall-clock time is the only currency.

**Context isolation.** This is the one people underrate. A single agent investigating four hypotheses carries all four sets of evidence in one context window, and they interfere: logs that looked damning for the deploy hypothesis keep colouring the saturation analysis. Four threads each see only their own evidence, and the coordinator compares conclusions rather than a slurry.

**Scoped authority.** A specialist that can read deploy history and nothing else cannot do anything else. That is a security property, and in [Track A](industry-tracks.md#track-a--payments-platform) it maps directly onto a regulator's separation-of-duties requirement.

If your proposed roster does not deliver at least one of these, you have built an org chart out of API calls, and today's lab is designed to tell you that honestly.

---

## ② Concept brief

### How a CMA multi-agent session works

One **coordinator** delegates to a roster, each member running in its own **session thread** with an isolated context.

```json
"multiagent": {
  "type": "coordinator",
  "agents": [
    { "type": "agent", "id": "agent_metrics", "version": 3 },
    { "type": "agent", "id": "agent_logs" },
    { "type": "agent", "id": "agent_deploys" },
    { "type": "advisor", "model": "claude-opus-4-5" }
  ]
}
```

What is shared and what is not decides your whole design:

| Shared across threads | Isolated per thread |
|---|---|
| The sandbox filesystem | Context window |
| Vault credentials | Tools and MCP servers |
| The session budget | Conversation history |

**Context is isolated; the filesystem is not.** That combination is the useful one — specialists cannot pollute each other's reasoning, but they can leave findings in `/mnt/session/outputs/` for the coordinator to read. Design around it deliberately rather than discovering it.

### The limits, and what they imply

| Limit | Value |
|---|---|
| Depth | **1 only** — specialists cannot spawn specialists |
| Roster size | ≤ 20 unique agents |
| Concurrent threads | ≤ 25 |
| Advisors | ≤ 1 per agent |

Depth-1 is the constraint that shapes architecture most. There is no hierarchy of middle managers; one coordinator, one layer of workers. This is a feature — it bounds the failure modes you have to reason about, and multi-level agent hierarchies are where debuggability goes to die.

Roster entries are **snapshotted at coordinator create or update**. A specialist shipping version 4 does not reach the coordinator until you update it. Surprising once, then useful: your coordinator cannot silently change underneath you.

### Advisors are not roster members

```json
{ "type": "advisor", "model": "claude-opus-4-5" }
```

An advisor is a model the **primary thread** consults mid-turn for strategic guidance — plan, get unstuck, review before finishing. It must be **at least as capable** as the agent's own model, or the request is a 400.

The distinction that matters: the coordinator cannot *message* an advisor the way it messages a specialist, and roster agents cannot consult it at all. Each consultation is a short-lived thread billed at the advisor's rates, and a failed consultation never fails the turn.

The natural use here is escalation: a Sonnet coordinator handling routine triage, consulting an Opus advisor when the picture does not resolve.

### Three patterns

**Parallelisation** — same work, partitioned. Four specialists, one per failure class from Week 2, all investigating at once.

**Specialisation** — different work, different tools. A logs specialist with log access; a deploy specialist with ArgoCD and GitHub. Neither can reach the other's systems.

**Escalation** — cheap model first, expensive model when stuck. The advisor pattern, or a roster where the coordinator delegates to an Opus specialist only for unresolved cases.

### The cost arithmetic nobody does up front

Four specialists plus a coordinator is five context windows, each loading its own system prompt, skill metadata and tool definitions before any work happens.

Rough shape for a Northwind triage:

| Design | Model calls | Tokens | Wall clock |
|---|---|---|---|
| Single agent | ~12 | ~45k | ~90 s |
| Coordinator + 3 | ~28 | ~110k | ~40 s |

Roughly 2.4× the tokens for 2.2× the speed. **That is a good trade during an incident and a bad one for a nightly batch job**, and it is the same architecture in both cases. The design question is not "is multi-agent good?" but "what am I buying, and do I need it at this hour?"

### Where the Week 2 structure already fits

Your `sev-triage` references are already a partition by failure class: `bad-deploy`, `dependency-degradation`, `saturation`, `capacity-infra`. The classification table routes to one.

A multi-agent version investigates **all four in parallel** and lets the coordinator compare. That turns the single agent's weakest moment — picking the wrong branch at step one and investigating confidently in the wrong direction — into a race where the right branch wins on evidence.

That is the strongest argument for a roster in this program, and it is worth testing rather than assuming.

---

## ③ Guided lab (90 min)

### Step 1 — Write down the hypothesis first

In `docs/multi-agent-hypothesis.md`, before building:

```markdown
## Hypothesis
A coordinator with four failure-class specialists will beat a single agent on
incidents where the correct class is NOT the first one a single agent picks.

## Prediction
- Single-agent accuracy on misleading incidents: ~55%
- Multi-agent on the same set: ~75%
- Cost: 2-3x tokens
- Wall clock: faster, because the four run in parallel

## What would falsify this
Multi-agent within 5 points of single-agent accuracy. Then the roster is
buying only latency, and I should say so rather than claim an accuracy win.
```

Writing the falsification condition first is what stops you from rationalising whatever you get. It takes two minutes and it is the difference between an experiment and a demo.

### Step 2 — Build one specialist properly

[`lab-assets/cma/specialist-deploys.json`](lab-assets/cma/specialist-deploys.json):

```json
{
  "name": "nw-spec-deploys",
  "model": { "id": "claude-sonnet-4-5" },
  "system": "You investigate ONE hypothesis: that a recent deploy or config change caused this incident.\n\nYou have deploy history and code. You do NOT have metrics or logs — if you need them, say so rather than speculating.\n\nReturn:\n- VERDICT: supported | not-supported | insufficient-evidence\n- CONFIDENCE: high | medium | low\n- MECHANISM: if supported, the causal chain\n- EVIDENCE: links that resolve\n- RULED OUT: what you checked that did not fit\n\nArgue your hypothesis honestly. Do NOT argue for it. A clean not-supported is as valuable as a supported one and takes the coordinator just as far.",
  "tools": [
    {
      "type": "mcp_toolset",
      "mcp_server_name": "northwind-deploys",
      "default_config": { "permission_policy": { "type": "always_allow" } }
    }
  ],
  "mcp_servers": [
    { "type": "url", "name": "northwind-deploys", "url": "https://argocd.northwind.internal/api/mcp" }
  ]
}
```

Three deliberate choices.

**The specialist does not have metrics access.** Tempting to give everyone everything; wrong. The scoping is what makes the context isolation meaningful, and `insufficient-evidence` from a specialist is genuine information rather than a gap.

**The output is structured.** The coordinator compares four verdicts, not four essays.

**"Argue your hypothesis honestly. Do NOT argue for it."** Specialists assigned a hypothesis drift toward advocacy, and four advocates produce four confident contradictory answers the coordinator cannot adjudicate. This sentence is the counterweight, and it is worth testing that it holds.

Build the other three the same way, each scoped to its own evidence.

### Step 3 — The coordinator

```json
{
  "name": "nw-incident-commander",
  "model": { "id": "claude-opus-4-5", "effort": "high" },
  "system": "You are the Northwind incident commander.\n\nDispatch ALL FOUR specialists in parallel on every incident. Do not pre-judge which is likely — pre-judging is the failure mode this design exists to prevent.\n\nWhen verdicts return:\n1. If exactly one is `supported` with high confidence, that is your diagnosis.\n2. If several are supported, look for a causal chain between them (a deploy CAUSING saturation is one incident, not two).\n3. If none are supported, say so plainly and report what each ruled out. An honest 'we do not know, here is what it is not' beats a confident guess.\n4. If one reports insufficient-evidence because a capability was unavailable, that is a STACK.md gap — surface it.\n\nSHADOW MODE: diagnose and stop.",
  "multiagent": {
    "type": "coordinator",
    "agents": [
      { "type": "agent", "id": "AGENT_METRICS" },
      { "type": "agent", "id": "AGENT_LOGS" },
      { "type": "agent", "id": "AGENT_DEPLOYS" },
      { "type": "agent", "id": "AGENT_DEPS" }
    ]
  }
}
```

Rule 2 is the one that earns the coordinator its Opus model. Real incidents frequently light up two specialists because one cause produced another — a deploy introducing a slow query that exhausts the pool is *one* incident with two true verdicts. Reporting it as two findings is a subtly wrong answer that reads as thorough.

### Step 4 — Run it and watch the threads

```bash
ant beta:sessions create \
  --agent "$COMMANDER_ID" --environment "$ENV_ID" \
  --budget '{"type":"limit","max_list_cost":{"amount":"1500","currency":"USD"}}'
```

The session-level stream is the **condensed primary thread** — subagent start/end and blocking events. To watch one specialist reason:

```bash
ant beta:sessions:threads list "$SESSION_ID"
curl -N ".../v1/sessions/$SESSION_ID/threads/$THREAD_ID/stream?beta=true"
```

Drill into the specialist that got it *wrong*. That transcript is where you learn whether your scoping was right — usually it either lacked evidence it needed, or it argued for its hypothesis despite the instruction.

### Step 5 — Measure against the hypothesis

Run both designs over the Week 2 holdouts:

```bash
python3 evals/replay.py --design single       --holdouts 7 --out results/single
python3 evals/replay.py --design multi-agent  --holdouts 7 --out results/multi
python3 evals/compare.py results/single results/multi
```

Report the numbers that matter, split out:

| | Single | Coordinator + 4 |
|---|---|---|
| Pass rate, all incidents | | |
| **Pass rate, misleading-class incidents** | | |
| Harmful (🚫) | | |
| Tokens per incident | | |
| Wall clock per incident | | |
| Cost per incident | | |

The bolded row is the hypothesis. The aggregate row will understate the difference, because most incidents are not misleading and both designs get those right.

### Step 6 — Write the honest verdict

In `docs/multi-agent-hypothesis.md`, append what actually happened — including if it falsified your prediction.

A real possible outcome: *"Multi-agent improved misleading-class accuracy from 54% to 71% and cut wall clock 2.1×, at 2.6× cost. Worth it for SEV-1 and SEV-2. For SEV-3 we keep the single agent, because nobody is waiting and the cost difference is real."*

That is a better deliverable than "multi-agent is better," and it is the kind of statement that survives a budget review.

---

## ④ Enterprise hardening (45 min)

### Scope specialists like you scope humans

The deploy specialist does not get metrics access for the same reason your deploy engineer does not get the database root password. Least privilege is not just a security posture here — **it is what makes `insufficient-evidence` a real signal** instead of a specialist quietly guessing from adjacent data.

In [Track A](industry-tracks.md#track-a--payments-platform) this stops being a preference. Specialists map to control domains with different owning teams and different approvers, and an agent crossing those boundaries is a finding regardless of whether it was right.

### Budget for the whole session, not per thread

One budget is **shared by all threads**. Four specialists burn it in parallel, so a cap that was comfortable for a single agent is tight for a roster. Size it against measured multi-agent cost, not your single-agent intuition.

### Watch the 25-thread cap

The coordinator may call multiple copies of one agent, and threads persist until archived. A coordinator that fans out per-service across a large fleet hits 25 quickly.

Archive idle threads to free the cap, and if you are near it, the right move is usually partitioning the problem rather than raising concurrency.

### Version-pin specialists for reproducible evals

```json
{ "type": "agent", "id": "agent_logs", "version": 3 }
```

Unpinned entries snapshot the latest at coordinator-update time, which is fine for development and ruinous for comparisons. **Pin every specialist before an eval run** or your score reflects a roster you can no longer reconstruct.

### Give the coordinator a disagreement protocol

Two specialists returning `supported` with high confidence is not a bug; it is the normal case for cascading failures. Without an explicit protocol the coordinator will pick one arbitrarily and sound certain.

Make it explicit, as rule 2 does: look for the causal chain, report the chain, and name which link you are confident about. "Deploy X exhausted the pool, which caused the dependency timeouts" is one incident. Reporting two is wrong in a way that reads as thorough — the most expensive kind of wrong.

---

## ⑤ Artifact & checkpoint

```bash
cd ~/northwind-aiops
git add cma/ docs/multi-agent-hypothesis.md results/
git commit -m "feat(agent): incident commander with four scoped specialists"
```

### Done when

- [ ] Four specialists exist, each scoped to **only** its own evidence
- [ ] Every specialist is told to argue honestly, not to advocate
- [ ] Specialist output is structured, not prose
- [ ] The coordinator has an explicit protocol for multiple `supported` verdicts
- [ ] You wrote a hypothesis **with a falsification condition** before building
- [ ] You measured both designs on the same holdouts
- [ ] Results are split by misleading-class, not just aggregate
- [ ] Specialists are version-pinned for the eval run
- [ ] `docs/multi-agent-hypothesis.md` records the honest verdict, including if it falsified your prediction
- [ ] You read the transcript of a specialist that got it wrong

### Checkpoint questions

1. Name the three reasons a second agent earns its place. Which does your roster deliver?
2. Context is isolated but the filesystem is shared. How do you use that, and what does it risk?
3. Why pin specialist versions before an eval run?
4. An advisor and a roster specialist — what can the coordinator do with one that it cannot with the other?
5. Two specialists return `supported` with high confidence. What should the coordinator do, and what is the tempting wrong answer?
6. Your roster improves accuracy by 2 points at 2.6× cost. What do you recommend?

---

## 📚 Going deeper

- [`CMA_coordinate_specialist_team`](https://platform.claude.com/cookbook/managed-agents-cma-coordinate-specialist-team) — coordinator plus three specialists, from Anthropic
- [`cma-primitives.md` § Multi-agent sessions](https://github.com/anthropics/launch-your-agent/blob/main/cma-primitives.md) — threads, limits, advisors
- [Scaling Managed Agents: decoupling the brain from the hands](https://www.anthropic.com/engineering/managed-agents) — the architecture story

---

<p align="center">
  <a href="day-16-agent-loop.md">⬅️ Day 16</a> | <strong>Day 17</strong> | <a href="day-18-memory.md">Day 18 ➡️</a>
</p>
