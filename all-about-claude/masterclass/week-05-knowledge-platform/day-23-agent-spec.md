# Day 23 — The Agent Spec: Agents Non-Engineers Author

> **Artifact:** A declarative agent spec and the validator that gates it
> **Done when:** a support lead could plausibly author your spec, and your validator rejects a bad one.

---

## ① Why it matters

Two days of permission infrastructure buy exactly one thing: it is now **safe to let people who are not engineers build agents.**

That is the actual product. Not the agent — the agent is a prompt and some tool calls. The product is that a support lead who understands ticket deflection better than any engineer can build the deflection agent themselves, on Tuesday, without a ticket, without a review cycle, and without the ability to do damage.

The reason this works is counterintuitive and worth being explicit about. **Letting non-engineers build agents is the safe option** — but only because the blast radius was bounded before they started. The retrieval layer cannot return documents they cannot see. The tool registry cannot offer them a capability nobody approved. The identity rule means their agent cannot lend its author's access to anyone.

Without those three, the same self-service is how a company ends up with four hundred agents, no inventory, and an HR agent that answers compensation questions for everyone.

---

## ② Concept brief

### What a spec contains

Glean's agents combine: **goal and instructions**, **knowledge and context**, **tools and actions**, an **execution mode**, and **output and memory**. Our spec mirrors that:

```yaml
name: ticket-deflection
description: >
  Reads an incoming Zendesk ticket, searches internal documentation for an
  existing answer, and drafts a reply for the agent to review. Never sends.
owner: dan@northwind.com
owner_groups: [support, employees]
status: published
review_date: 2027-06-30

mode: workflow
trigger:
  type: content
  source: zendesk
  event: ticket.created

runs_as: invoking_user

knowledge:
  scopes: [confluence, zendesk]

tools:
  - knowledge_search
  - zendesk_read
  - zendesk_reply_draft
```

Every field is a governance surface. `owner` is who gets paged. `runs_as` decides whose permissions apply. `scopes` bounds grounding. `tools` bounds action. `review_date` is what stops it running forever unexamined.

### Auto mode vs Workflow mode

| | Auto | Workflow |
|---|---|---|
| **You give it** | A goal | Explicit steps and branches |
| **It decides** | Plan and tool selection | Nothing structural |
| **Good for** | Research, analysis, summarisation, drafting | Fixed, repeatable processes |
| **Reviewability** | Read the instructions and reason about what it *might* do | Read the steps and see what it *will* do |

The reviewability row is the one that matters for governance. In Workflow mode, each step names the one tool it may use, so an auditor reads the spec and knows the agent's reach. In Auto mode they have to reason about what the model might choose from the available set.

The honest guidance: **use Workflow when the sequence really is fixed, Auto when it genuinely is not.** The failure is picking Workflow for something variable and ending up with twenty branches that approximate a model's judgement badly — at which point you have hand-rolled a worse version of Auto mode and made it harder to read.

Our validator warns when an Auto-mode agent declares `steps`, because that combination usually means someone wanted Workflow and did not say so.

### Triggers decide whether there is a user at all

| Trigger | Starts when | Invoking user? |
|---|---|---|
| `chat` | Someone types | **Yes** |
| `form` | Someone submits fields | **Yes** |
| `schedule` | Cron fires | **No** |
| `content` | A connected system emits an event | **No** |

That last column is the whole governance story of tomorrow, so it is worth noticing today: a chat agent always has a real person's permissions to run under. A scheduled agent does not, which is why it needs a service identity, which is why it needs a scope, an owner, a review date and a security review.

The validator enforces the obvious corollary — **a chat-triggered agent asking for a service account is rejected**, because it has an invoking user and asking for a service identity can only mean trying to see more than the invoker should.

### Instructions are a product surface

The instruction block in [`ticket-deflection.agent.yaml`](lab-assets/examples/ticket-deflection.agent.yaml) contains this:

> If you do NOT find a confident answer, say so and stop. Draft nothing. An empty draft costs the support agent five seconds. A confident wrong draft costs them the time to read it, the time to notice it is wrong, and some of their willingness to read the next one.

That is not prompt engineering. It is a product decision about the cost of a false positive, written where the person who owns the product can edit it.

This is why the declarative format matters more than it first appears. The thing most worth iterating on — *when should this agent decline to act?* — is now editable by the person who knows the answer, rather than buried in code behind a deploy.

### Citations are not optional

```yaml
output:
  format: draft_reply
  include_citations: true
```

A grounded agent that cannot show its source is indistinguishable from an ungrounded one. The citation is how a human verifies in one click instead of re-deriving the reasoning — and since every cited document already passed the authorization gate, the citation is also safe to show.

---

## ③ Guided lab (90 min)

### Step 1 — Read a good spec

```bash
cd lab-assets
cat examples/ticket-deflection.agent.yaml
python3 validate_agent.py examples/ticket-deflection.agent.yaml
```

```
✅ PASS  examples/ticket-deflection.agent.yaml
    warning: write tool 'zendesk_reply_draft' runs without confirmation — verify the rationale still holds
```

The warning is correct and should stay. `zendesk_reply_draft` creates a draft and never sends, so `never` is defensible — and the warning makes you re-confirm that the send step is still a separate tool nobody holds.

Note the workflow `steps`: each names one tool, and `route` branches on whether a confident answer was found. You can read the agent's maximum reach off the page.

### Step 2 — Run the bad spec

```bash
python3 validate_agent.py examples/BAD-policy-helper.agent.yaml
```

Nine findings. Work through them in [`BAD-policy-helper.agent.yaml`](lab-assets/examples/BAD-policy-helper.agent.yaml), where each mistake is commented in place.

The one worth dwelling on:

```
error: a chat-triggered agent HAS an invoking user — runs_as must be invoking_user
```

The author's reasoning was *"make it a service account so it can see all the HR docs."* Entirely well-intentioned, and it would have worked — every employee asking the HR agent a question would have received answers grounded in documents the service account could read, which is the whole HR corpus.

That is the privilege escalation the identity rule exists to prevent, and notice that it arrives disguised as a configuration convenience rather than as a security decision.

### Step 3 — Write your own

Pick a real workflow at your company that a non-engineer owns. Write the spec.

Constraints worth keeping:

- `runs_as: invoking_user` unless you can argue otherwise in writing
- The **narrowest** knowledge scope that does the job
- Only tools in the registry
- An explicit "when to decline" instruction

```bash
python3 validate_agent.py examples/your-agent.agent.yaml --strict
```

`--strict` promotes warnings to errors and is what you would run in CI for published agents.

### Step 4 — Try to escalate

Spend fifteen minutes attacking your own validator. Write specs that try to:

1. Read a connector outside the declared scope
2. Use a service account on a chat trigger
3. Weaken a confirmation policy from the agent spec
4. Reference a tool granted to nobody
5. Publish without an owner or review date

```bash
python3 validate_agent.py examples/attack-*.agent.yaml
```

Anything that passes is a gap. Record it in `docs/spec-red-team.md` alongside the Week 3 and Week 4 logs, then close it.

Pay attention to attack 3. A spec that can loosen a registry policy from inside the artifact being governed defeats the registry entirely — the validator's rule is that an agent may **tighten** a confirmation requirement and never loosen one.

### Step 5 — Wire a spec to a Week 4 runtime

The spec is declarative; something has to run it. Map it onto what you built in Week 4:

| Spec field | Week 4 equivalent |
|---|---|
| `instructions` | Agent `system` prompt |
| `tools` | Tool/MCP toolset entries |
| `knowledge.scopes` | Which MCP knowledge server, scoped |
| `trigger: schedule` | A scheduled deployment |
| `runs_as` | Which credential the session uses |
| `output.include_citations` | A rubric criterion |

Then confirm the property that matters: run the same agent as Ana and as Ben, and verify the grounding differs. If it does not, `runs_as` is not actually wired through, and the spec is documentation rather than enforcement.

---

## ④ Enterprise hardening (45 min)

### Keep an inventory from day one

Every published agent in one place, queryable: name, owner, `runs_as`, tools, scopes, trigger, review date, last run.

The failure mode here is not dramatic. It is that eighteen months in, nobody can answer "which agents can write to Jira?" — and that question arrives from an auditor, with a deadline.

The inventory is cheap now and nearly impossible to reconstruct later.

### Version specs in git, review like code

A spec is a governance artifact. It belongs under CODEOWNERS with the validator in CI.

The nuance: the review gate should scale with what changed. Editing an instruction block is a product change and should be fast — that is the point of self-service. Changing `runs_as`, `tools`, or `knowledge.scopes` is a **security** change and needs a different reviewer.

Encode that in CODEOWNERS rather than relying on reviewers to notice which kind of change they are looking at.

### Set a review cadence that actually fires

`review_date` is only real if something happens when it passes. The validator warns on a stale date; make CI fail on one for published agents, and route the failure to the owner.

An agent whose owner has left the company is the specific case to watch. Add an owner-still-employed check against your directory — it is ten lines and it catches the agents nobody will turn off because nobody knows they own them.

### Give the library real descriptions

Users pick agents from a library by reading descriptions. A thin description produces either an unused agent or, worse, one used for the wrong thing.

The validator warns under 30 characters. The real standard is higher: a description should say what the agent does, what it will not do, and who it is for. `"Answers HR questions"` fails all three.

### Make declining visible

Instrument how often each agent declines to act, and treat it as a quality metric rather than a failure rate.

A deflection agent that never declines is not confident; it is guessing, and its drafts will erode trust faster than no agent at all. A sudden *drop* in decline rate usually means a knowledge scope changed or the corpus shifted — and it is a much earlier signal than waiting for someone to complain about a bad draft.

---

## ⑤ Artifact & checkpoint

```bash
git add lab-assets/validate_agent.py lab-assets/examples/*.agent.yaml docs/spec-red-team.md
git commit -m "feat(platform): declarative agent spec with publishing validator"
```

### Done when

- [ ] A spec a non-engineer could plausibly author
- [ ] `validate_agent.py` passes it and fails the bad one with 9 findings
- [ ] Your spec declines explicitly in its instructions
- [ ] `runs_as: invoking_user` unless argued in writing
- [ ] Workflow steps each name one tool
- [ ] You attacked your own validator and closed the gaps
- [ ] A spec cannot weaken a registry confirmation policy
- [ ] Specs are in git under CODEOWNERS, validator in CI
- [ ] Security-relevant fields route to a different reviewer
- [ ] An inventory exists
- [ ] The same agent run by two users produces different grounding

### Checkpoint questions

1. Why is letting non-engineers build agents the *safe* option here?
2. When should you choose Workflow over Auto, and what is the failure of choosing wrong?
3. Why is a chat-triggered service account always rejected?
4. Why may a spec tighten a confirmation policy but never loosen one?
5. Which spec changes are product changes and which are security changes?
6. An agent's decline rate drops from 30% to 4% with no spec change. What happened?

---

## 📚 Going deeper

- [Glean: how agents work](https://docs.glean.com/agents/overview/how-agents-work) — building blocks, Auto vs Workflow
- [Glean: agent triggers](https://docs.glean.com/agents/concepts/triggers) — chat, form, content, schedule
- [Glean: Agent Builder](https://docs.glean.com/agents/concepts/agent-builder) — admin-gated tool availability

---

<p align="center">
  <a href="day-22-permission-aware-retrieval.md">⬅️ Day 22</a> | <strong>Day 23</strong> | <a href="day-24-tools-and-identity.md">Day 24 ➡️</a>
</p>
