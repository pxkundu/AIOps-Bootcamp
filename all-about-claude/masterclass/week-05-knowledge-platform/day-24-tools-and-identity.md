# Day 24 — Tools, Triggers & Whose Identity Runs

> **Artifact:** A governed tool registry with a read/write split and a defended service-account exception
> **Done when:** you can name every agent that can write to a system of record, and why each is allowed to.

---

## ① Why it matters

Retrieval is bounded by permissions. **Actions are not.**

A user who can read a Jira issue can usually comment on it, transition it, and reassign it. Mirroring read permissions gets you nothing here, because the user genuinely has write access — the question is whether an *agent* should exercise it on their behalf, how many times, and whether anyone looks first.

This is where the platform stops being a search problem. A wrong retrieval shows someone a document. A wrong action changes a system of record, and some of those changes are not reversible.

Two mechanisms carry the weight, and today is about getting both right:

1. **The tool registry** — what exists, who may use it, what needs confirmation
2. **The identity rule** — whose permissions apply when an agent acts

The second is the one that quietly decides whether your platform is safe, because getting it wrong turns "publish an agent" into a privilege-escalation primitive.

---

## ② Concept brief

### The identity rule

> Agents execute with the identity and permissions of the **signed-in user who triggered the run**, regardless of who created or published the agent.

Sit with the failure case. Cara in HR builds an agent that answers policy questions, grounded in HR documents she can read. She publishes it to the library. If that agent ran as *Cara*, every employee who opened it would receive answers grounded in the full HR corpus — compensation bands, performance notes, the lot.

Nobody attacked anything. Cara was being helpful. The platform handed out her access because the default was wrong.

Running as the invoking user makes the agent a **lens, not a key**. It can only ever show you what you could already find yourself — faster and better organised, which was the whole value proposition.

### When there is no invoking user

Scheduled and content-triggered agents have no signed-in user. Something must own the run, and that is a **service identity**.

This is a genuine requirement, not a loophole, and it is also where most platforms get quietly compromised — because a service account is the path of least resistance for anyone who wants an agent to see more.

The discipline is to make it an exception with a cost:

```yaml
service_account_requires:
  - named_owner              # a person, not a team alias
  - security_review          # on the specific scope
  - explicit_knowledge_scope # never all-connectors
  - review_date
```

**`explicit_knowledge_scope` is the load-bearing one.** A user-identity agent can safely use a broad scope because the ACL layer bounds it to what the invoking user can already open. A service identity has no such bound — the scope *is* the limit. `all-connectors` on a service account means "everything," and the validator refuses it outright.

Glean's equivalent is an *Independent Agent*: an agent-owned profile with admin-managed credentials, for workflows that must run without an active user session. Same concept, same reason it is gated.

### Read and write are different kinds of thing

| | Read | Write |
|---|---|---|
| Bounded by | Mirrored ACLs | Nothing automatic |
| Wrong result | Shows something | **Changes something** |
| Reversible | N/A | Sometimes |
| Needs confirmation | No | Usually |

Your registry carries, per tool: `access`, `scope`, `available_to`, `confirmation`, `reversible`, and `rationale`.

`reversible` is the field that does the most work in review. An irreversible write — sending a customer email, modifying an employment record, issuing a refund — can **never** run without confirmation, and the validator enforces that mechanically rather than trusting a reviewer to notice.

### Listed and ungranted beats absent

Two entries in the registry are granted to nobody:

```yaml
- name: zendesk_send_reply
  available_to: []
  rationale: >
    IRREVERSIBLE and customer-facing. No agent holds this tool. Granting it
    is a decision for support leadership, not an agent builder.
```

Keeping a declined capability visible is deliberate. A tool deleted from the registry gets re-proposed every quarter by someone who does not know it was already considered. A tool listed with an empty `available_to` and a written rationale answers the question before it is asked, and makes the decision reviewable rather than folkloric.

### Draft and send are separate tools

```yaml
- name: zendesk_reply_draft     # confirmation: never
- name: zendesk_send_reply      # available_to: []
```

This split is what makes `confirmation: never` defensible on the draft tool. Drafting is not acting. A draft sits in a queue until a human sends it, so the agent running unattended costs nothing worse than a draft someone ignores.

Collapse them into one `zendesk_reply` tool and you lose the ability to say that — now every confirmation decision is about a customer-visible irreversible action.

**The general principle: split tools at the point where the risk changes.** It gives governance somewhere to attach.

### Confirmation fatigue is a real failure

Confirming everything trains people to click approve without reading, which is Week 4's approval-latency lesson arriving in a new context.

The useful guidance:

| Confirm | Do not confirm |
|---|---|
| Irreversible | Trivially reversible |
| Customer-visible | Internal and private |
| Writes to a system of record | Drafts and proposals |
| High volume × low value — **batch it** | |

Measure approval latency per tool. **A median under five seconds means the control is theatre**, and the honest response is either to remove the confirmation and accept the risk explicitly, or to reduce volume so each prompt gets read.

---

## ③ Guided lab (90 min)

### Step 1 — Read the registry

```bash
cd lab-assets
cat tool-registry.yaml
```

For each entry ask: who may use it, what happens if it fires wrongly, and can that be undone? Then check whether `confirmation` and `reversible` agree with your answer.

### Step 2 — Watch the escalation get rejected

```bash
python3 validate_agent.py examples/BAD-policy-helper.agent.yaml
```

Three findings come from the identity rule:

```
error: a chat-triggered agent HAS an invoking user — runs_as must be invoking_user
error: service_account may NOT use the `all-connectors` scope...
error: service_account requires `security_review` (reviewer and date)
```

And one from the registry:

```
error: tool 'hris_update' is listed in the registry but granted to nobody
```

That last one is the registry working exactly as designed. `hris_update` appeared in a picker, looked useful, and the rationale on the entry explains why it is not available.

### Step 3 — Write a *defensible* service-account agent

Not every service account is wrong. Write one that passes:

```yaml
name: nightly-stale-doc-sweep
description: >
  Finds documentation not updated in 12 months in the engineering wiki and
  files a Jira ticket to the owning team for review.
owner: dan@northwind.com
owner_groups: [support, employees]
status: published
review_date: 2027-03-31

mode: workflow
trigger:
  type: schedule
  cron: "0 6 * * 1"
  timezone: America/New_York

runs_as: service_account
security_review:
  reviewer: security@northwind.com
  date: 2026-12-12
  scope_note: >
    Reads the engineering Confluence space only. No HR, finance or customer
    data in scope. Writes Jira tickets, which are reversible and attributed
    to the sweep account.

knowledge:
  scopes: [confluence]      # explicit, narrow -- never all-connectors

tools:
  - knowledge_search
  - jira_read
```

```bash
python3 validate_agent.py examples/nightly-stale-doc-sweep.agent.yaml
```

What makes this defensible: no invoking user exists so a service identity is genuinely required; the scope is one connector; a named human owns it; the write it would make is reversible and attributed.

Now try to break it — widen `scopes` to `all-connectors` and re-run. Rejected, because nothing else bounds it.

### Step 4 — Attempt the loosening attack

Add this to the sweep agent:

```yaml
tools:
  - jira_comment
confirmations:
  jira_comment: never
```

```
error: agent weakens confirmation for 'jira_comment': registry says 'always',
       agent says 'never'. Agents may tighten a policy, never loosen it.
```

This is the attack that matters most, because it is the one that arrives as a reasonable request. *"The sweep files fifty tickets a week and confirming each is absurd."* That is true — and the fix is to change the **registry** entry, with review, not to override it from inside the artifact being governed.

### Step 5 — Build the approval-latency check

Confirmation is only a control if people read what they approve.

```python
# scripts/approval_health.py
def report(events):
    by_tool = group_by(events, "tool")
    for tool, approvals in by_tool.items():
        median = statistics.median(a.latency_s for a in approvals)
        rate = sum(a.approved for a in approvals) / len(approvals)
        verdict = ("THEATRE — not a review" if median < 5
                   else "fatigue risk" if rate > 0.98 and len(approvals) > 50
                   else "healthy")
        print(f"{tool:<24} n={len(approvals):>4}  median={median:>5.1f}s  "
              f"approved={rate:.0%}  {verdict}")
```

A tool with a 3-second median and a 99% approval rate is not being reviewed. Either remove the confirmation and accept the risk in writing, or cut the volume so the prompts get read.

### Step 6 — Inventory the write surface

```bash
python3 - <<'PY'
import pathlib, yaml
reg = yaml.safe_load(open("tool-registry.yaml"))
writes = {t["name"] for t in reg["tools"] if t["access"] == "write"}
for spec in pathlib.Path("examples").glob("*.agent.yaml"):
    s = yaml.safe_load(spec.read_text())
    used = sorted(set(s.get("tools", [])) & writes)
    if used:
        print(f"{s['name']:<28} runs_as={s['runs_as']:<16} {used}")
PY
```

This is the answer to *"which agents can change something, and whose authority do they use?"* Generate it in CI and publish it. Someone will ask, and the version you can produce in ten seconds is worth considerably more than the one you reconstruct over two days.

---

## ④ Enterprise hardening (45 min)

### Attribute every action

An agent-made change must be traceable to the human who triggered it, the agent that made it, and the spec version in force.

```
Comment by dan@northwind.com
  via ticket-deflection v4 (run 8821)
```

Not `automation-bot`. When someone asks why a ticket was transitioned at 2 AM, "an agent did it" is the start of an investigation; the line above ends it.

### Rate-limit per agent, per user, per tool

An agent in a loop making a thousand Jira comments is not a security failure. It is an availability and trust failure, and it is indistinguishable from an attack while it is happening.

Caps at all three levels, with a circuit breaker that pauses the agent rather than dropping the calls silently — a silent drop produces an agent that believes it acted and reports success.

### Give write tools a kill switch

Per-tool disable, effective immediately across every agent holding it. Test it, the way Week 4 had you test the deployment kill switch.

The scenario to design for: a tool is misbehaving across several agents and you need it off now, without auditing which specs reference it. If your only lever is editing specs one at a time, you do not have a kill switch.

### Re-approve the granted set quarterly

`available_to` lists only grow. Each addition is individually reasonable, nobody re-reviews the whole, and the combined surface drifts well past what anyone approved.

Re-approve the **entire registry**, not the diff — the same discipline as Week 4's pre-authorised action list, for the same reason.

### Watch for scope creep in knowledge

Service-account scopes creep the same way. An agent scoped to `confluence` gets `gdrive` added because one document moved, and the security review that justified the original scope is now describing something that no longer exists.

Any change to a service-account `knowledge.scopes` should re-trigger security review. Enforce it by diffing the field in CI rather than trusting the reviewer to remember why it mattered.

---

## ⑤ Artifact & checkpoint

```bash
git add lab-assets/tool-registry.yaml scripts/approval_health.py docs/write-surface.md
git commit -m "feat(platform): governed tool registry with identity rules and write inventory"
```

### Done when

- [ ] Every tool declares access, scope, `available_to`, confirmation, reversible, rationale
- [ ] Irreversible writes cannot use `confirmation: never`
- [ ] Declined tools are **listed and ungranted**, with a rationale
- [ ] Draft and send are separate tools
- [ ] `runs_as: invoking_user` is the default
- [ ] Service accounts require owner, scope, review date, security review
- [ ] A service account cannot use `all-connectors`
- [ ] A spec cannot weaken a registry confirmation
- [ ] You wrote a service-account agent that is genuinely defensible
- [ ] Approval latency is measured per tool
- [ ] The write-surface inventory is generated in CI
- [ ] Every write tool has a tested kill switch

### Checkpoint questions

1. Cara publishes an HR agent that runs as its author. What exactly goes wrong?
2. Why may a user-identity agent use a broad knowledge scope when a service account may not?
3. Why keep a declined tool listed instead of deleting it?
4. Why split draft and send into two tools?
5. Approval latency on one tool is 3 seconds with 99% approval. What are your two honest options?
6. A service-account agent's scope gains a connector. What must happen?

---

## 📚 Going deeper

- [Glean: core security principles](https://docs.glean.com/security/security-principles) — the identity rule and no privilege escalation
- [Glean: choose how to build](https://docs.glean.com/agents/overview/choose-how-to-build) — Independent Agents and admin-managed credentials
- [Week 4 Day 20](../week-04-agents/day-20-production-rollout.md) — approval latency and kill switches

---

<p align="center">
  <a href="day-23-agent-spec.md">⬅️ Day 23</a> | <strong>Day 24</strong> | <a href="day-25-governance-and-leak-gate.md">Day 25 ➡️</a>
</p>
