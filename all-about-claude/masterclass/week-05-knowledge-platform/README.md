# Week 5 — Build a Glean-Style Agent Platform

> **Project:** *Northwind Knowledge Agents* — an internal platform where people who are not engineers compose agents from company knowledge, governed tools, and triggers.
>
> **Theme:** Weeks 1–4 made *you* good at building agents. This week makes your **company** good at it — and the thing standing in the way is not the agent.

> **Interactive week page:** **[Open Week 5 in your browser →](https://pxkundu.github.io/AIOps-Bootcamp/all-about-claude/masterclass/week-05-knowledge-platform/)** — day-by-day index, lab-asset tour and a progress tracker.
> No server needed offline either: open [`index.html`](index.html) from this folder.

---

## What Glean actually is

[Glean](https://www.glean.com/) is an enterprise "Work AI" platform. The parts that matter for us:

1. **Connectors** sync content from ~100 SaaS systems — Slack, Drive, Confluence, Jira, GitHub, Salesforce, Zendesk, SharePoint — into a tenant index.
2. **Permission mirroring**: connectors ingest not just content but the **access model** — ACLs, group memberships, role assignments. At query time Glean evaluates the signed-in user against those mirrored permissions before returning anything.
3. **The Enterprise Graph** layers relationships and org context on top of the index: who works on what, which documents are authoritative, what is recent.
4. **Agent Builder** — a visual workshop where someone composes an agent from a goal, knowledge scopes, tools, and a trigger. Two modes: **Auto** (the agent plans and picks tools from a goal) and **Workflow** (explicit steps, branches, sub-agents).
5. **Governance**: admins control which tools exist and who may use them; agents are published to a library.

Most people look at that list and see item 4 as the product. **It is item 2 that is hard**, and this week is built around that claim.

---

## The one idea this week turns on

Here is the sentence from Glean's own security documentation that should shape your architecture:

> Agents execute with the identity and permissions of the **signed-in user who triggered the run**, regardless of who created or published the agent.

And from their indexing SDK, the rule that decides whether your platform is safe or a breach:

> Counting indexed documents proves nothing about permissions. **Test the negative case**: a user who should not see a document must not see it.

Put those together and the shape of the week falls out.

An agent builder is a weekend. A retrieval layer that returns the right documents is a sprint. **A retrieval layer that provably never returns the wrong document to the wrong person is the actual product**, and it is where these projects fail — not loudly, but silently, because the failure mode looks like success. Every positive test passes. The demo is great. Nobody finds out until an employee asks the HR agent a question and gets back a colleague's compensation band.

So we build it in that order: permissions first, agents last.

---

## 🎯 What you will build

```
                   ┌─────────────────────────────────┐
  Day 25           │  Governance: registry, publish,  │
                   │  leak gate in CI                 │
                   └───────────────┬─────────────────┘
                   ┌───────────────┴─────────────────┐
  Day 23–24        │  Agent layer: declarative specs, │
                   │  tools, triggers, invoking-user  │
                   └───────────────┬─────────────────┘
                   ┌───────────────┴─────────────────┐
  Day 22           │  Permission-aware retrieval      │
                   │  AUTHORIZE → rank → cite         │
                   └───────────────┬─────────────────┘
                   ┌───────────────┴─────────────────┐
  Day 21           │  Identity graph + ACL mirroring  │  ← the hard part
                   └─────────────────────────────────┘
```

| Day | Topic | Artifact |
|---|---|---|
| 21 | [Identity, ACL mirroring & the permission model](day-21-identity-and-acls.md) | A working ACL evaluator with 18 passing cases |
| 22 | [Permission-aware retrieval](day-22-permission-aware-retrieval.md) | Search that authorizes before it ranks |
| 23 | [The agent spec — agents non-engineers author](day-23-agent-spec.md) | A declarative spec + validator |
| 24 | [Tools, triggers & whose identity runs](day-24-tools-and-identity.md) | A governed tool registry |
| 25 | [Governance, publishing & the leak gate](day-25-governance-and-leak-gate.md) | A CI gate that blocks a real regression |

> 📐 **[Solution Architecture](ARCHITECTURE.md)** — the full design reference with diagrams: system context, the index-time/query-time split, the permission decision tree, the identity graph, request and agent lifecycles, trust boundaries, failure modes and scaling notes. Read it before Day 21 for the map, or after Day 25 to see how the pieces fit.

---

## 🔑 Six things that decide whether this works

### 1. Mirror the ACL; never flatten it

The model, which you implement on Day 21:

| Clause | Semantics |
|---|---|
| `allowed_users` | Any listed user |
| `allowed_groups` | Any member of any listed group |
| `allowed_group_intersections` | Member of **every** group in one entry; multiple entries are alternatives |

That last one is an OR of ANDs, and it is the clause most likely to be implemented wrong.

The rule that matters more than the shape: **do not flatten groups into user lists at index time.** Group membership changes constantly, and a flattened ACL is stale the moment someone joins a team. Store the group reference; resolve it at query time.

### 2. Fail closed

An ACL naming a group your identity graph has never heard of matches **nobody**. Not everybody.

This is safe, and it is also the most common cause of a bug report that reads "the agent doesn't know about X" and gets debugged for days at the retrieval layer. Day 25's gate reports dangling references for exactly that reason.

### 3. Authorize, then rank — never rank, then filter

Post-filtering a ranked top-k is the single most common way these systems leak, and while you are writing it, it does not look like a security bug. It looks like a relevance bug: the user gets 3 results instead of 10, someone "fixes" it by fetching top-200 and filtering down, and now **fetch width is a security parameter nobody is tracking**. Then it gets tuned for latency.

### 4. The agent runs as the user who invoked it

Not as its author. Without this, publishing an agent becomes a privilege-escalation primitive: build an agent that reads HR documents, share it with the company, and every user inherits your access.

This single rule is why Day 23's validator rejects a chat-triggered agent that asks for a service account.

### 5. Builders compose from a reviewed catalogue

A business user picking `hris_update` from a dropdown is not a governance model. The **tool registry** is: an admin decides which tools exist, who may use them, and whether each write needs confirmation. The builder composes within that.

Note what this makes possible — letting a support lead build their own agent *is the safe option*, because the blast radius was bounded by someone else before they started.

### 6. Prove the negative, against declared policy

The leak gate has two layers, and the second one exists because of a trap this project walked into during development:

- **Layer 1** — human-declared `(user, document, allow|deny)` pairs written from the access *policy*.
- **Layer 2** — for every pair the code denies, assert absence from results, titles **and snippets**.

Layer 2 alone is not enough. A gate that computes "what should be denied" by calling the same authorization function it is testing proves only that the code agrees with itself — change an intersection from AND to OR and it stays green, because its expectations moved with the bug. Day 25 has you inject exactly that regression and watch both outcomes.

---

## 🧰 What you already have

This is not a greenfield week. Four weeks of the Master Class map directly onto Glean's architecture:

| Glean concept | What you built |
|---|---|
| Skills | [Week 2](../week-02-skills/) — progressive disclosure, `SKILL.md` |
| Tool governance, marketplace, admin scopes | [Week 3](../week-03-plugins-mcp/) — plugins, hooks, `.mcp.json`, admission policy |
| The agent runtime, memory, evals, rollout | [Week 4](../week-04-agents/) — Agent SDK and Managed Agents |
| **Permission-aware knowledge** | **Nothing yet. That is this week.** |

The delivery vehicle is an **MCP server** exposing permission-aware search, consumed by the agents you built in Week 4. That is precisely how Glean ships it — their MCP results respect the authenticated user's permissions too.

---

## ✅ Week 5 deliverable

- [ ] An identity graph with transitive group resolution and cycle safety
- [ ] An ACL evaluator passing all three clause types, including a real AND
- [ ] A corpus with **at least one principal in exactly one side** of an intersection
- [ ] Search that authorizes before ranking, with per-user scoped statistics
- [ ] A declarative agent spec a non-engineer could plausibly author
- [ ] A tool registry with read/write split and confirmation policy
- [ ] A validator that rejects the service-account escalation
- [ ] **A two-layer leak gate wired into CI**
- [ ] Evidence it catches an injected AND→OR regression
- [ ] A written scope memo: what you built, what you deliberately did not, and why buying may be correct

---

## ⚠️ The honest scope note

You are not rebuilding Glean this week. They have ~100 maintained connectors, years of ranking work, identity resolution across systems that disagree about who people are, and an Enterprise Graph.

You are building **the architectural core that makes Glean-style agents possible**, on a corpus you control — and more importantly, you are learning which part is load-bearing. The deliverable includes a scope memo because for many organisations the correct answer after this week is *"buy it, and now we know what to ask the vendor."*

The questions you will be able to ask are specific: *how do you handle nested groups, what is your permission-change lag, what happens to an ACL referencing a group you have not synced, and can you show me your negative-test coverage?* Those are much better questions than anything on a standard RFP, and you only get them by building it once.

---

<p align="center">
  <a href="../week-04-agents/day-20-production-rollout.md">⬅️ Week 4</a> | <strong>Week 5</strong> | <a href="ARCHITECTURE.md">📐 Architecture</a> | <a href="day-21-identity-and-acls.md">Day 21 ➡️</a>
</p>
