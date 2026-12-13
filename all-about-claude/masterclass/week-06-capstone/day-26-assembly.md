# Day 26 — Assembly & the Integration Seam

> **Artifact:** One running system, plus an integration inventory that names what got lost on the way
> **Done when:** an alert payload goes in and a cited diagnosis comes out, and you can list the guarantees that did *not* survive assembly.

---

## ① Why it matters

You have five weeks of artifacts that each worked when you built them. Today you wire them together, and some of them will stop working in ways nothing reports.

This is not a pessimistic framing, it is an observation about where guarantees live. A hook that fails closed is a guarantee about *the path that invokes the hook*. A permission model is a guarantee about *the retrieval call that consults it*. When you assemble components, you create new paths — and a guarantee that was total in Week 3 becomes partial in Week 6 without anything changing in the Week 3 code.

The characteristic capstone failure is not that the system does not work. It is that it works, impressively, and the governance story you rehearsed is describing a component rather than the system. Someone on the board asks *"does that apply when the scheduled trigger fires too?"* and the honest answer turns out to be no.

So today's deliverable is two things: a system that runs, and **a written inventory of what assembly cost you**.

---

## ② Concept brief

### The five seams

Assembly creates exactly five places where a guarantee can leak. Walk them deliberately rather than discovering them in the room.

```mermaid
flowchart TB
    ALERT["Alert payload"] --> S1

    subgraph S1["Seam 1 · Trigger"]
        T["Who is the agent<br/>when nobody typed?"]
    end
    subgraph S2["Seam 2 · Context"]
        C["What enters the window,<br/>and is it redacted?"]
    end
    subgraph S3["Seam 3 · Tools"]
        TO["Does the hook fire on<br/>every path, or just the<br/>interactive one?"]
    end
    subgraph S4["Seam 4 · Action"]
        A["Where exactly does<br/>propose stop and<br/>act begin?"]
    end
    subgraph S5["Seam 5 · Record"]
        R["Is the trail complete<br/>enough to audit?"]
    end

    S1 --> S2 --> S3 --> S4 --> S5 --> OUT["Cited diagnosis<br/>+ ledger entries"]

    style S1 fill:#fff4e5,stroke:#d9822b
    style S2 fill:#fde8e8,stroke:#c23030,stroke-width:2px
    style S3 fill:#fde8e8,stroke:#c23030,stroke-width:2px
    style S4 fill:#fff4e5,stroke:#d9822b
    style S5 fill:#fff4e5,stroke:#d9822b
```

Seams 2 and 3 are drawn in red because they are the two that commonly fail **silently and in the permissive direction**. The others announce themselves.

### Seam 1 — identity when nobody typed

In Weeks 1-4 you ran the agent. The capstone runs it from an alert, at 02:00, with nobody present.

The Week 5 rule — `runs_as: invoking_user` — has no invoking user here. Whatever identity you pick becomes the agent's permanent reach, and it will be the first thing the CISO asks about, because this is precisely the shape of the wildcard IAM role that got the previous team's assistant blocked ([`SCENARIO.md`](../SCENARIO.md), constraint 3).

The defensible answer is a named service account with an enumerated read scope, an owner, and a review date. The indefensible one is "it uses the platform credentials."

### Seam 2 — what actually enters the context

Your PCI redaction (Day 4) sits at a boundary. Assembly adds new ways for data to arrive: the alert payload itself, the ticket body, a Slack thread pulled for context, a log line quoted inside a trace attribute.

Redaction that covers the log-fetch path and not the alert-payload path is not redaction, and it will test clean against every fixture you wrote in Week 1 — because those fixtures exercised the path you were thinking about when you wrote them.

### Seam 3 — the path that skips the hook

Hooks fire on tool invocations that route through the hook host. An agent that calls a Python function directly, or an MCP server that the orchestrator invokes out-of-band, is a path your Week 3 policy does not cover.

> Enumerate every way a tool can be reached in the assembled system. For each, name the control that applies. Any row where the control column is empty is a finding, not a note.

### Seam 4 — where propose stops

*Propose, don't act* is clear until a component makes it ambiguous. Is writing a Jira comment an action? Is posting to `#northwind-alerts`? Is opening a PR that reverts a deploy?

There is no universal answer, which is exactly why it must be written down before the board asks. The useful test is not "is this risky?" but **"is this reversible, and who would notice if it were wrong?"**

### Seam 5 — a trail you can actually audit

Day 29 grades this, but it is built today. Every proposal, every decision, every execution, and critically **every denial** goes to the ledger. A trail that records only what happened cannot distinguish a safe system from an unlogged one.

---

## ③ Guided lab (90 min)

### Step 1 — Draw the assembled system

Before writing any wiring code, draw what you have. Not an idealised architecture — the actual one, including the parts you know are weak.

```bash
cd lab-assets
cat corpus/incidents.json | python3 -c "
import json,sys,collections
d=json.load(sys.stdin)
c=collections.Counter((i['split'],i['root_cause_class']) for i in d['incidents'])
for (s,k),n in sorted(c.items()): print(f'{s:<9} {k:<26} {n}')
"
```

```
dev       bad-deploy                 2
dev       capacity-infra             2
dev       dependency-degradation     2
dev       saturation                 1
held-out  bad-deploy                 1
held-out  capacity-infra             1
held-out  dependency-degradation     1
held-out  saturation                 2
```

Four classes, both splits, no class missing from either. A held-out set that omits a class cannot tell you whether you handle it — and you will not notice, because the score will look fine.

### Step 2 — Wire the entry point

The assembled system needs one entry: alert payload in, diagnosis out. Keep it thin. Everything interesting already exists in your Week 2-4 artifacts; this is plumbing, and plumbing that tries to be clever is where seams open.

```python
def handle_alert(payload: dict) -> Diagnosis:
    principal = resolve_service_identity()        # seam 1
    context   = redact(gather_context(payload))   # seam 2
    result    = coordinator.investigate(context)  # seams 3 and 4
    ledger.record(result.proposals)               # seam 5
    return result.diagnosis
```

If your real version is much longer than this, the extra length is probably logic that belongs inside the coordinator.

### Step 3 — Walk the seams with a table

This is the deliverable, and it is worth more than the wiring. In `docs/integration-inventory.md`:

```markdown
| Seam | Control in the component | Control in the assembled system | Gap |
|---|---|---|---|
| Trigger identity | runs_as: invoking_user (W5 D24) | svc-incident-commander, read-only, 6 sources | Review date not set |
| Context redaction | redact() on log fetch (W1 D4) | Same, plus alert payload | Trace attributes NOT redacted |
| Tool policy | hooks.json fails closed (W3 D12) | Same for MCP tools | Direct python tool calls bypass |
| Action boundary | propose only (W4 D16) | Same | Jira comments auto-post — decided: acceptable, logged |
| Audit trail | — | ledger.jsonl, all 4 states | Complete |
```

Fill the **Gap** column honestly. Three real gaps you have named beats zero gaps you have asserted, and the board can tell the difference immediately.

### Step 4 — Run one incident end to end

Take INC-4471 from the dev set. Not a held-out one — you will be iterating, and anything you iterate against is no longer held out.

```bash
python3 score.py --seal     # if you have not already
```

```
Sealed 5 held-out incidents -> splits.json
Commit this file. If it ever stops matching, the split was edited.
```

Do this **now**, before you tune anything. The seal is only meaningful if it predates the work.

### Step 5 — Prove a seam is real

Pick the seam you are least sure about and attack it. For most people that is seam 2.

Put a fake card number in the alert payload body — not in a log line, in the payload itself — and run the incident. Then grep the full context that reached the model.

If it is there, you have found a genuine finding on day one of the capstone, which is a considerably better outcome than finding it in the room. Fix it, then write the test that would have caught it.

---

## ④ Enterprise hardening (45 min)

### Make the inventory a living document

An integration inventory written once is an artifact. One that is regenerated when components change is a control. At minimum, make the tool-reachability row mechanical: enumerate tool entry points at startup and fail if any lacks a registered policy.

### Version the whole assembly, not the parts

The board will ask "what exactly did you test?" A pinned manifest — plugin SHA, skill versions, model IDs, corpus digest — turns that into a one-line answer. Without it you are claiming a score for a configuration you can no longer reconstruct.

### Decide the degraded-mode behaviour

Tempo returned 503 during INC-4533 in the reference ledger — the observability stack was itself affected by the incident. That is not an edge case; it is the normal condition during a SEV-1.

Decide now what the agent does when a capability source is unavailable: proceed with a stated gap, or refuse. Both are defensible. Proceeding *silently* is not, because a diagnosis built on four of six sources that does not say so is a confident wrong answer waiting to happen.

### Give it a kill switch that does not require a deploy

A flag, checked at the top of `handle_alert`, that turns the system off. The board will ask what happens when it misbehaves at 03:00, and "we revert and redeploy" is a fifteen-minute answer to a thirty-second question.

---

## ⑤ Artifact & checkpoint

```bash
git add docs/integration-inventory.md lab-assets/corpus/splits.json
git commit -m "feat(capstone): assembled system, sealed held-out split, integration inventory"
git tag capstone-assembly
```

### Done when

- [ ] An alert payload produces a cited diagnosis end to end
- [ ] The held-out split is **sealed and committed** before any tuning
- [ ] All five seams have a row in the inventory
- [ ] The Gap column contains at least one honest finding
- [ ] The trigger identity is a named account with an enumerated scope
- [ ] You attacked one seam and recorded the result
- [ ] Degraded-mode behaviour is decided and written down
- [ ] A kill switch exists that does not require a deploy

### Checkpoint questions

1. Your Week 3 hook fails closed. Name a path in the assembled system where it does not fire.
2. Who is the agent at 02:00, and what is the complete list of what that identity can read?
3. Which of the five seams fails silently, and why do those two and not the others?
4. What does the system do when Tempo is down during the incident it is diagnosing?
5. Why does the seal have to be created today rather than on Day 29?

---

## 📚 Going deeper

- [Week 4 Day 17](../week-04-agents/day-17-multi-agent.md) — the coordinator pattern you are assembling
- [Week 3 Day 12](../week-03-plugins-mcp/day-12-hooks-policy.md) — the hook whose coverage you are now auditing
- [Week 5 Day 24](../week-05-knowledge-platform/day-24-tools-and-identity.md) — service identity under governance
- [`SCENARIO.md`](../SCENARIO.md) — the constraints the board will hold you to

---

<p align="center">
  <a href="README.md">⬅️ Week 6</a> | <strong>Day 26</strong> | <a href="day-27-scoring-harness.md">Day 27 ➡️</a>
</p>
