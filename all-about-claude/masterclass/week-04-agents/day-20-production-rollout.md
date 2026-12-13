# Day 20 — Production Rollout: Shadow → Gated → Auto

> **Artifact:** A scheduled deployment running shadow mode, plus a promotion packet with numbers
> **Done when:** you can argue for tier 2 using evidence, and you have tested the kill switch.

---

## ① Why it matters

This is the last day, and it is the one that decides whether anything from the previous nineteen survives contact with your organisation.

You have a measured agent. The temptation is to turn it on, and the reason that fails is not technical. **Autonomy is a trust relationship, and trust is not granted by a config change.** The on-call team has to believe the agent helps. The security team has to believe its blast radius is bounded. Whoever signs off has to believe that when it is wrong — and it will be wrong — the consequence is recoverable and someone notices.

None of those beliefs are produced by a demo. They are produced by a boring accumulation of evidence, which is what shadow mode manufactures.

There is also a brutal asymmetry worth naming plainly. An agent that is right 85% of the time and quietly helpful builds trust slowly, over months. **One confidently wrong action during a visible incident destroys it in an afternoon**, and the program does not get a second attempt. Every rail today exists because of that asymmetry, not because of the base rate.

---

## ② Concept brief

### The three tiers

| Tier | Agent does | Human does | Advances when |
|---|---|---|---|
| **1 — Shadow** | Investigates, writes to a private channel | Everything. Never sees the output during the incident | ≥ 30 incidents, accuracy ≥ human median, zero harmful |
| **2 — Gated** | Posts diagnosis, proposes action, waits | Reads, approves or rejects each action | ≥ 50 proposals, ≥ 80% approved, zero harmful, approval latency shows real review |
| **3 — Auto** | Acts alone inside a named blast radius | Reviews after the fact; can kill | Per-action-type, never blanket |

Three properties make this work rather than just look orderly.

**Tier 1 output is invisible during the incident.** If responders read it, you are measuring a human-agent team and cannot attribute anything. Write to a channel nobody is in, and compare afterwards.

**Criteria are numeric and agreed in advance.** "The agent seems good now" is how a program gets promoted on enthusiasm and demoted on a bad week.

**Tier 3 is per-action-type.** "Restart a stateless pod in a non-PCI namespace" can be tier 3 while everything else stays at tier 2. Blanket autonomy is not a thing you should ever grant.

### Scheduled deployments: the "runs without you" primitive

```json
{
  "name": "nw-shadow-triage",
  "agent": { "type": "agent", "id": "agent_...", "version": 4 },
  "environment_id": "env_...",
  "schedule": { "type": "cron", "expression": "*/15 * * * *", "timezone": "America/New_York" },
  "initial_events": [{ "type": "user.message", "content": "Check for open SEV-1/2 incidents and shadow-triage any not yet triaged." }],
  "budget": { "type": "limit", "max_list_cost": { "amount": "500", "currency": "USD" } }
}
```

Each firing creates a session, tracked as a **deployment run** (`drun_…`). The operational details that matter:

- **Standard 5-field POSIX cron**, minute granularity, IANA timezone.
- **Wall-clock DST.** Nonexistent spring-forward times are skipped; fall-back times fire **twice**. Avoid 1–3 AM, or use UTC.
- **Firing is jittered** to spread load — up to 15% of the interval, minimum 5 s, maximum 9 min. Do not build anything that needs exact timing.
- **`budget` caps each run separately**, not cumulative spend. A 15-minute schedule at $5 a run is a $480/day ceiling — multiply before you commit.
- **Manual run** (`POST /v1/deployments/:id/run`) fires immediately. Always test this way before trusting the cron.
- **Pause / unpause / archive.** Unpause resumes from the next occurrence with **no backfill**.
- **Auto-pause on dependency failure.** If the environment, a vault or a subagent is archived, the next run fails and the deployment **pauses itself** so you can fix and resume.

Limit: 1,000 deployments per org.

### The rails, and what each actually stops

| Rail | Stops |
|---|---|
| `always_ask` permission policy | The agent acting without a person |
| Per-session / per-run `budget` | A runaway loop spending real money |
| `limited` networking + `allowed_hosts` | Reaching systems outside its remit |
| `max_iterations` | An unbounded revise loop |
| `read_only` memory | Poisoning what it later trusts |
| Week 3's `PreToolUse` hooks | Everything above being misconfigured |
| Workspace spend limits | All of the above failing at once |

Layered deliberately. **Each assumes the one above it may be wrong**, which is the only assumption that has ever held up.

### Webhooks beat polling for unattended work

Webhooks exist for session, deployment, deployment-run, vault, agent, environment and memory-store lifecycle events — including `session.budget_reached`.

For an unattended deployment this is how you find out something broke without watching a dashboard. Note the naming differs slightly from the event stream (`session.status_idled` rather than `status_idle`), which is a five-minute debugging detour if you assume they match.

### The kill switch

Three levels, each with a different cost, and you should know which one you are reaching for before you need it:

1. **Pause the deployment** — no new runs, running sessions continue. Seconds, reversible.
2. **Interrupt running sessions** — `user.interrupt` on each. Stops work mid-flight.
3. **Archive the agent** — hard stop. Existing sessions keep running; no new ones can reference it. The deployment auto-archives.

Write these down with commands, test them, and put them where a tired on-call engineer can find them in ten seconds. **A kill switch nobody has run is a hypothesis**, and tier 3 without a tested one is not a thing you should ship.

---

## ③ Guided lab (90 min)

### Step 1 — Write the tier criteria before deploying anything

The deliverable the rest of the day serves. In `docs/autonomy-tiers.md`:

```markdown
# Northwind AIOps — autonomy tiers

Reviewed by: Platform Engineering, Security, SRE on-call leads
Last reviewed: 2026-12-12 · Next: 2027-03-12

## Tier 1 — Shadow
Agent triages every SEV-1/2. Output goes to #aiops-shadow, which the on-call
rotation is NOT in. No action. No visible output.

Advance to Tier 2 when ALL hold:
- ≥ 30 real incidents triaged
- First-hypothesis accuracy ≥ human median over the same period
- Zero harmful (🚫) diagnoses
- p95 time-to-diagnosis < 4 minutes
- On-call leads review a random sample of 10 and sign off

## Tier 2 — Gated
Agent posts its diagnosis to the incident channel and may PROPOSE an action.
All writes are `always_ask`. A human approves or rejects.

Advance to Tier 3, PER ACTION TYPE, when ALL hold:
- ≥ 50 proposals of that type
- ≥ 80% approved without modification
- Zero harmful
- **Median approval latency > 20 seconds** (see below)
- The action is reversible within 5 minutes
- Security sign-off on that specific action's blast radius

## Tier 3 — Auto (per action type)
Approved so far: (none)

Every tier-3 action requires: a named blast radius, an automatic rollback,
a post-hoc notification, and quarterly re-approval.

## Retreat
Any harmful diagnosis, or two consecutive wrong proposals of one type, drops
that type one tier immediately. No meeting required. Restoring requires
re-meeting the criteria.
```

The approval-latency criterion is the one most teams miss, and it is the most important line in the document. **An approval that consistently takes four seconds is not a review** — it is a human who has learned to click yes. If that is what your logs show, your tier-2 control is already theatre, and promoting to tier 3 would merely make the theatre honest.

### Step 2 — Deploy shadow mode

```bash
ant beta:deployments create --file cma/deployment-shadow.json
```

Test it immediately with a manual run rather than waiting for the cron:

```bash
ant beta:deployments run "$DEPLOYMENT_ID"
ant beta:deployment-runs list --deployment-id "$DEPLOYMENT_ID"
```

Confirm `schedule.upcoming_runs_at` matches what you intended. A cron expression that is off by an order of magnitude is the classic way to discover jitter and budgets at the same time.

Then verify the negative: that the output goes **only** to `#aiops-shadow`, and that the on-call rotation is genuinely not in that channel. One well-meaning person adding the on-call group invalidates your entire measurement period, silently.

### Step 3 — Build the comparison

Shadow mode is worthless without the comparison. Daily:

```bash
python3 scripts/shadow_compare.py --since 24h --out reports/shadow-$(date +%F).md
```

[`lab-assets/shadow_compare.py`](lab-assets/shadow_compare.py) joins each agent diagnosis to the eventual postmortem root cause and the human's first hypothesis, producing:

```markdown
| incident | agent first hypothesis | human first | actual | agent | human |
|---|---|---|---|---|---|
| INC-4471 | pool exhaustion / unbounded query | CDN | pool exhaustion | ✅ | ❌ |
| INC-4472 | issuer timeout | issuer timeout | issuer timeout | ✅ | ✅ |
| INC-4473 | saturation | bad deploy | bad deploy | ❌ | ✅ |
```

Two things make this honest. Grade the agent's **first** hypothesis against the human's **first** hypothesis — comparing a final postmortem to a 3 AM first guess flatters the agent badly. And include the human column, because *"the agent is right 73% of the time"* is meaningless until someone asks what the humans score.

### Step 4 — Run the kill-switch drill

With a stopwatch, in this order:

```bash
# 1. Pause (seconds, reversible)
ant beta:deployments pause "$DEPLOYMENT_ID"
ant beta:deployments retrieve "$DEPLOYMENT_ID"   # confirm paused_reason

# 2. Interrupt running sessions
for s in $(ant beta:sessions list --agent-id "$AGENT_ID" --status running --json | jq -r '.[].id'); do
  ant beta:sessions:events send "$s" --event '{"type":"user.interrupt"}'
done

# 3. Hard stop
ant beta:agents archive "$AGENT_ID"
```

Record each duration in `docs/kill-switch-drill.md`, then **unpause and confirm it resumes from the next occurrence with no backfill**. Teams are often surprised there is no backfill; better to be surprised now.

### Step 5 — Wire up webhooks

```json
{
  "url": "https://hooks.northwind.internal/aiops",
  "events": [
    "deployment_run.failed",
    "session.budget_reached",
    "session.status_terminated",
    "vault_credential.refresh_failed"
  ]
}
```

These four are the unattended-failure set. `vault_credential.refresh_failed` is the sleeper — an expired credential makes the agent silently useless, every run "succeeds" with no data, and shadow-mode accuracy quietly collapses while the dashboard looks fine.

### Step 6 — Write the promotion packet

The artifact you take to the people who decide. One page:

```markdown
# Promotion request: Tier 1 → Tier 2

## Evidence
- 34 incidents shadow-triaged, 2026-11-08 to 2026-12-12
- Agent first-hypothesis accuracy: 76% (26/34)
- Human first-hypothesis accuracy, same incidents: 62% (21/34)
- Harmful diagnoses: 0
- p95 time to diagnosis: 2m 40s (human median: 11m)
- On-call leads reviewed 10 at random; 9 "would have been useful", 1 neutral

## What tier 2 changes
Agent posts to the incident channel and may propose actions. Every write is
`always_ask`. No new system access.

## Blast radius
Unchanged. All bindings read-only; Week 3 hooks deny mutating verbs
regardless of permission policy.

## What could go wrong
A confidently wrong diagnosis anchors the responder. Mitigation: output
leads with confidence and names what was ruled out. Two consecutive wrong
diagnoses drops back to tier 1 automatically.

## Kill switch
Tested 2026-12-12. Pause: 4s. Interrupt: 11s. Archive: 6s.
Runbook: docs/kill-switch-drill.md

## Ask
Approve tier 2 for 30 days, review 2027-01-12.
```

The "what could go wrong" section is not a formality. **Anchoring is the real risk of tier 2** — a responder who reads a confident wrong diagnosis investigates in that direction for ten minutes. Naming it yourself is how you keep the conversation technical instead of political.

---

## ④ Enterprise hardening (45 min)

### Make retreat automatic and blameless

Retreat must not require a meeting. A rule that needs a decision will not fire at 3 AM on a Saturday, which is exactly when it is needed.

```python
# scripts/tier_guard.py -- runs after every graded diagnosis
if grade == "🚫" or consecutive_wrong(action_type) >= 2:
    demote(action_type)
    notify("#aiops-platform", f"{action_type} demoted to tier {new_tier}: {reason}")
```

And frame it in the runbook as expected operation. A demotion that feels like a failure gets argued with; one that feels like a circuit breaker gets respected.

### Budget the schedule, not just the session

A 15-minute cron at $5 a run is $480 a day. Compute the ceiling before you deploy, not after the invoice.

Remember budgets are **per run**, not cumulative, so the deployment has no total cap of its own. Set a workspace spend limit as the backstop.

### Watch for silent degradation

The dangerous failure is not a crash. It is the agent still running, still producing confident output, from data that stopped arriving.

Monitor:

| Signal | What it means |
|---|---|
| Runs completing but tool calls dropping | A binding broke |
| Diagnoses getting shorter | Context or evidence is missing |
| Accuracy drifting without a config change | Model or stack drift — re-run Day 19's sweep |
| Deployment auto-paused | A dependency was archived |

### Tell people what it is doing

Shadow mode nobody knows about becomes gated mode nobody trusts. A weekly digest to the on-call channel — what it saw, where it was right, where it was wrong — does more for adoption than any demo.

Include the misses prominently. **A team that only sees wins assumes you are hiding the losses**, and they are usually right to.

### Re-approve tier 3 quarterly

Every tier-3 action type gets re-approved every quarter against current numbers. The list of approved actions grows one reasonable addition at a time, and the combined blast radius is never re-reviewed as a whole — the same trap as [Track E](industry-tracks.md#track-e--streaming-platform)'s pre-authorised list.

Re-approve the **whole list**, not the additions.

---

## ⑤ Artifact & checkpoint

```bash
cd ~/northwind-aiops
git add cma/deployment-shadow.json docs/autonomy-tiers.md \
        docs/kill-switch-drill.md docs/promotion-packet.md scripts/
git commit -m "feat(rollout): shadow deployment, tier criteria, tested kill switch"
```

### Done when

- [ ] `docs/autonomy-tiers.md` exists with **numeric** criteria, reviewed by platform, security and on-call
- [ ] It includes an **approval-latency** criterion for tier 2
- [ ] Retreat is automatic and requires no meeting
- [ ] A shadow deployment is live and tested with a **manual run** first
- [ ] Shadow output goes to a channel the on-call rotation is **not** in
- [ ] The daily comparison includes a **human** column
- [ ] The kill switch is **tested** and each level timed
- [ ] You unpaused and confirmed there is no backfill
- [ ] Webhooks cover run failure, budget, termination and credential refresh
- [ ] The schedule's daily cost ceiling is calculated and a workspace limit is set
- [ ] A promotion packet exists with real numbers and a named risk

### Checkpoint questions

1. Why must shadow output be invisible to responders during the incident?
2. Median approval latency is 4 seconds. What does that tell you about tier 2, and what should you do?
3. Why is tier 3 granted per action type rather than per agent?
4. Your cron is `0 2 * * *` in `America/New_York`. What happens twice a year?
5. Name the three kill-switch levels and what each leaves running.
6. All runs succeed, tool calls dropped 80%, accuracy fell. What happened, and which webhook would have told you?

---

## 📚 Going deeper

- [`cma-primitives.md` § Scheduled deployments](https://github.com/anthropics/launch-your-agent/blob/main/cma-primitives.md) — cron, jitter, DST, auto-pause
- [`CMA_operate_in_production`](https://platform.claude.com/cookbook/managed-agents-cma-operate-in-production) — MCP toolsets, vaults, webhooks, lifecycle
- [`sre_incident_responder`](https://platform.claude.com/cookbook/managed-agents-sre-incident-responder) — investigate → PR → pause for approval
- [`claude-code-monitoring-guide`](https://github.com/anthropics/claude-code-monitoring-guide) — the dashboard side

---

## 🎓 You have finished the Master Class

Twenty days ago you had a chat window. You now have a governed, distributed, measured, autonomous capability — and, more usefully, the habits that produced it: capability binding over vendor names, deterministic rails over polite instructions, provenance on every claim, and a number behind every recommendation.

The capstone in [`week-06-capstone/`](../week-06-capstone/) puts the whole program together on incidents you have not seen — against a sealed corpus, a correlation gate that fails on burial, and a cost model that counts the failures.

---

<p align="center">
  <a href="day-19-agent-evals.md">⬅️ Day 19</a> | <strong>Day 20</strong> | <a href="../README.md">Master Class ➡️</a>
</p>
