# Claude Master Class for Enterprise AIOps

> **7 weeks · 35 lab days · 1 production-shaped capstone · 1 quarter of Day-2 operations**
> Built on Anthropic's official open-source repositories and the Claude developer platform.

> **Interactive course map:** **[Open it in your browser →](https://pxkundu.github.io/AIOps-Bootcamp/all-about-claude/masterclass/)** — seven week pages with a
> day-by-day index, lab-asset tour and a progress tracker that remembers where you got to.
> Offline, open [`index.html`](index.html) from this folder; it needs no server.

---

## 🎯 Who this is for

| Role | What you get out of it |
|---|---|
| **SRE / On-call engineer** | Encode your runbooks as skills; get a first-pass diagnosis waiting for you when the pager goes off |
| **Platform / DevEx engineer** | A governed Claude Code rollout: permissions, hooks, a private plugin marketplace, CI gates, cost telemetry |
| **AIOps / ML engineer** | Agent architectures, memory, eval harnesses, and the shadow-to-production rollout ladder |
| **Engineering leader / PM** | Cost attribution, ROI measurement, a defensible governance story, and a staged adoption plan |

**Entry bar:** command line, Git, Docker Compose, and Python *or* TypeScript. No prior Claude experience assumed.

---

## 📐 The learning pattern

Every one of the 35 days follows the same five-beat structure. The repetition is deliberate — once you internalise the rhythm you stop spending attention on *navigating* the material and spend it on the material itself.

```
┌──────────────────────────────────────────────────────────────────────┐
│  ① WHY IT MATTERS      ~10 min   The failure mode this day prevents  │
│  ② CONCEPT BRIEF       ~30 min   The mental model + how it really    │
│                                  works, with real repo references    │
│  ③ GUIDED LAB          ~90 min   Hands on keyboard, against the      │
│                                  Northwind stack                     │
│  ④ ENTERPRISE HARDENING ~45 min  What breaks at 500 engineers, and   │
│                                  the control that stops it           │
│  ⑤ ARTIFACT + CHECKPOINT ~15 min A file you commit + "done when"     │
└──────────────────────────────────────────────────────────────────────┘
                        ≈ 3 hours per day
```

Beats ① and ② are reading. Beats ③ and ④ are the work. Beat ⑤ is what makes the day reviewable by someone who was not in the room.

**Pacing options:**

| Cadence | Shape | Good for |
|---|---|---|
| **Intensive** | 5 days/week × 3 hrs | Dedicated enablement sprint |
| **Sustainable** | 3 days/week × 3 hrs (7 weeks) | Learning alongside on-call duties |
| **Team cohort** | 1 day/week, mob-programmed (20 weeks) | Rolling it out across a platform team |

---

## 🚦 Build status

The full program is complete and ready to run. Week 5 is an optional parallel build project, Week 6 is the capstone that assembles everything else, and Week 7 runs the result for a quarter.

| Week | Status |
|---|---|
| **Week 1 — Foundations** | ✅ **Available** — 5 days + 8 lab assets |
| **Week 2 — Agent Skills** | ✅ **Available** — 5 days + a working skill pack |
| **Week 3 — Plugins & MCP** | ✅ **Available** — 5 days + a tested plugin, hooks and CI gates |
| [Week 4 — Autonomous agents](week-04-agents/) | ✅ Complete |
| [Week 5 — Glean-style agent platform](week-05-knowledge-platform/) | ✅ Complete *(optional)* |
| [Week 6 — Capstone](week-06-capstone/) | ✅ Complete — 5 days + a 46-assertion grading harness |
| [Week 7 — Day-two operations](week-07-operations/) | ✅ Complete — 5 days + 92 assertions over a synthetic quarter |

---

## 🗓️ Curriculum map

### Week 1 — Foundations & the agentic operating model
> *You cannot govern what you do not understand. This week builds the mental model and the control plane.*

| Day | Topic | Artifact |
|---|---|---|
| 1 | [The model landscape & routing economics](week-01-foundations/day-01-model-landscape.md) | `model-routing-policy.md` |
| 2 | [Claude Code as a platform surface](week-01-foundations/day-02-claude-code-setup.md) | `CLAUDE.md` + `settings.json` |
| 3 | [Context engineering at 1M tokens](week-01-foundations/day-03-context-engineering.md) | `context-budget.md` |
| 4 | [Security, sandboxing & the permission model](week-01-foundations/day-04-security-sandboxing.md) | `permissions-policy.json` |
| 5 | [Telemetry, cost attribution & ROI](week-01-foundations/day-05-telemetry-roi.md) | OTel + Grafana dashboard |

**Anchor repos:** [`claude-code-playground`](https://github.com/anthropics/claude-code-playground), [`claude-code-monitoring-guide`](https://github.com/anthropics/claude-code-monitoring-guide), [`sandbox-runtime`](https://github.com/anthropics/sandbox-runtime)

---

### Week 2 — [Agent Skills: your runbooks become code](week-02-skills/README.md)
> *A skill is a markdown file that teaches Claude to do one job the way your team does it. This is the highest-leverage week in the program.*

| Day | Topic | Artifact |
|---|---|---|
| 6 | [Skill anatomy & the Agent Skills spec](week-02-skills/day-06-skill-anatomy.md) | First working `SKILL.md` + trigger evals |
| 7 | [Runbook → skill: the mining workflow](week-02-skills/day-07-runbook-to-skill.md) | `sev-triage` + `STACK.md` + `ONCALL.md` |
| 8 | [Progressive disclosure, references & scripts](week-02-skills/day-08-progressive-disclosure.md) | Refactored multi-file skill pack |
| 9 | [Document skills: postmortems & exec reporting](week-02-skills/day-09-document-skills.md) | Auto-generated postmortem + XLSX |
| 10 | [Evaluating skills against ground truth](week-02-skills/day-10-skill-evals.md) | Replay harness + scored baseline |

**Anchor repos:** [`skills`](https://github.com/anthropics/skills), [`oncall-kit`](https://github.com/anthropics/oncall-kit), [`knowledge-work-plugins`](https://github.com/anthropics/knowledge-work-plugins)

---

### [Week 3 — Plugins, MCP and the governed toolchain](week-03-plugins-mcp/) ✅
> *Skills teach Claude what to do. Plugins and MCP decide what it is allowed to touch, and distribute that decision to 180 engineers.*

| Day | Topic | Artifact |
|---|---|---|
| 11 | [Plugin anatomy: commands, agents, skills, hooks](week-03-plugins-mcp/day-11-plugin-anatomy.md) | `nw-aiops` plugin skeleton |
| 12 | [Hooks as policy enforcement](week-03-plugins-mcp/day-12-hooks-policy.md) | `hooks.json` + guard scripts + red-team log |
| 13 | [MCP: connecting Claude to your real stack](week-03-plugins-mcp/day-13-mcp-integration.md) | `.mcp.json` + bound capabilities |
| 14 | [Running a private enterprise marketplace](week-03-plugins-mcp/day-14-private-marketplace.md) | SHA-pinned `marketplace.json` + admission policy |
| 15 | [CI/CD gates: review, security, validation](week-03-plugins-mcp/day-15-cicd-gates.md) | Four GitHub Actions gates |

**Anchor repos:** [`claude-plugins-official`](https://github.com/anthropics/claude-plugins-official), [`claude-code-security-review`](https://github.com/anthropics/claude-code-security-review), [`knowledge-work-plugins`](https://github.com/anthropics/knowledge-work-plugins)

---

### [Week 4 — Autonomous agents in production](week-04-agents/) ✅
> *Everything so far runs when a human types. This week it runs when an alert fires — and you build the evidence that it should be allowed to.*

| Day | Topic | Artifact |
|---|---|---|
| 16 | [The agent loop & the four primitives](week-04-agents/day-16-agent-loop.md) | A graded autonomous triage session |
| 17 | [Multi-agent incident command](week-04-agents/day-17-multi-agent.md) | Coordinator + three scoped specialists |
| 18 | [Memory: agents that learn from incidents](week-04-agents/day-18-memory.md) | Memory store + poisoning defence |
| 19 | [Eval-driven agent development](week-04-agents/day-19-agent-evals.md) | Variant sweep + tested rollback |
| 20 | [Production rollout: shadow → gated → auto](week-04-agents/day-20-production-rollout.md) | Scheduled deployment + tier criteria |

Plus [**Industry tracks**](week-04-agents/industry-tracks.md) — the same capability rebuilt for payments, healthcare, grid operations, logistics and streaming, where the binding constraint is regulatory, physical or clinical rather than technical.

**Anchor repos:** [`claude-agent-sdk-python`](https://github.com/anthropics/claude-agent-sdk-python), [`launch-your-agent`](https://github.com/anthropics/launch-your-agent), [`claude-quickstarts`](https://github.com/anthropics/claude-quickstarts), [`oncall-kit`](https://github.com/anthropics/oncall-kit), [Managed Agents cookbooks](https://platform.claude.com/cookbook/managed-agents-sre-incident-responder)

---

### [Week 5 — Build a Glean-style agent platform](week-05-knowledge-platform/) ✅ *optional project*
> *Weeks 1-4 made YOU good at building agents. This week makes your COMPANY good at it — and the thing in the way is not the agent.*

A build project rather than a lab week: an internal platform where non-engineers compose agents from company knowledge, governed tools and triggers. The hard part is the permission-aware retrieval layer underneath, not the builder on top.

| Day | Topic | Artifact |
|---|---|---|
| 21 | [Identity, ACL mirroring & the permission model](week-05-knowledge-platform/day-21-identity-and-acls.md) | ACL evaluator, 18 passing cases |
| 22 | [Permission-aware retrieval](week-05-knowledge-platform/day-22-permission-aware-retrieval.md) | Authorize-before-rank search |
| 23 | [The agent spec](week-05-knowledge-platform/day-23-agent-spec.md) | Declarative spec + validator |
| 24 | [Tools, triggers & whose identity runs](week-05-knowledge-platform/day-24-tools-and-identity.md) | Governed tool registry |
| 25 | [Governance & the leak gate](week-05-knowledge-platform/day-25-governance-and-leak-gate.md) | Two-layer CI gate |

📐 **[Solution Architecture](week-05-knowledge-platform/ARCHITECTURE.md)** — diagrammed design reference for the whole platform.

**Anchor references:** [Glean security principles](https://docs.glean.com/security/security-principles), [Glean indexing permissions](https://developers.glean.com/libraries/indexing-sdk/permissions), [Glean agents](https://docs.glean.com/agents/overview/how-agents-work)

---

### [Week 6 — The Capstone: Northwind Incident Commander](week-06-capstone/) ✅
> *Twenty-five days built the system. This week decides whether anyone is allowed to turn it on.*

Assemble the program into one system, prove it against a **sealed** held-out corpus, and defend the rollout case to a change advisory board that has been burned once before.

| Day | Topic | Artifact |
|---|---|---|
| 26 | [Assembly & the integration seam](week-06-capstone/day-26-assembly.md) | Running system + honest integration inventory |
| 27 | [The sealed corpus & scoring harness](week-06-capstone/day-27-scoring-harness.md) | A score you cannot award yourself |
| 28 | [Correlation without burial](week-06-capstone/day-28-correlation.md) | Under 4:1 with zero buried incidents |
| 29 | [Economics & the safety ledger](week-06-capstone/day-29-economics-and-safety.md) | Cost that survives an auditor |
| 30 | [The change advisory board](week-06-capstone/day-30-cab-defence.md) | A 20-minute defence + rollout plan |

📐 **[Solution Architecture](week-06-capstone/ARCHITECTURE.md)** — how the thirty days compose, diagrammed.

The week turns on one idea: **a number you computed about yourself is a claim, not evidence.** Four of the six technical criteria can be made to look excellent by a system that is quietly worse — so each day builds the apparatus that makes the honest number the cheap one to produce. Grading criteria are fixed in [`ASSESSMENT.md`](ASSESSMENT.md#the-capstone).

---

### [Week 7 — Day Two: The First Ninety Days in Production](week-07-operations/) ✅
> *Six weeks built a system and proved things about it. This week finds out what those proofs were worth once the fixtures started moving.*

The capstone graded a simulation. Here the sealed corpus, the ledger and the three-person board become a quarter of real operating pressure — a blind spot that ships in week 6, a public failure in week 7, and a budget that was only ever approved for three months.

| Day | Topic | Artifact |
|---|---|---|
| 31 | [The night it was wrong](week-07-operations/day-31-first-failure.md) | An agent postmortem + a written demotion |
| 32 | [Drift: the number that never moved](week-07-operations/day-32-drift.md) | A drift watch with your own baselines and an owner |
| 33 | [The model underneath you moved](week-07-operations/day-33-model-migration.md) | A re-qualification record granting tiers separately |
| 34 | [Installed is not used](week-07-operations/day-34-adoption.md) | An adoption report + interviews with those who left |
| 35 | [The renewal](week-07-operations/day-35-quarterly-review.md) | A quarterly review that leads with 0.81x |

📐 **[Solution Architecture](week-07-operations/ARCHITECTURE.md)** — the Day-2 control loop and the four decay paths.

The week turns on one finding: **everything that threatened the programme sat outside the agent.** The capability held — 164 incidents at $2.17 each with an auditable trail. What nearly ended it was a canary dashboard with no owner, a holdout that was true in September, twenty-three engineers who quietly stopped, and two days a week of somebody's calendar.

---

## 🧪 The through-line: one scenario, thirty-five days

Every lab in this program runs against the same fictional company and the same five services. You are not context-switching between twenty unrelated toy problems — you are building one system, one day at a time.

Read [`SCENARIO.md`](SCENARIO.md) before Day 1. It defines Northwind Commerce, its stack, its incident history, and its constraints.

```mermaid
flowchart TB
    subgraph W1["Week 1 · Control plane"]
        A["CLAUDE.md<br/>settings.json<br/>permissions"]
        B["OTel → Prometheus<br/>→ Grafana"]
    end
    subgraph W2["Week 2 · Knowledge"]
        C["sev-triage SKILL.md<br/>+ references/"]
        D["Eval harness<br/>vs ground truth"]
    end
    subgraph W3["Week 3 · Distribution"]
        E["aiops-platform<br/>plugin"]
        F["Private marketplace<br/>+ CI gates"]
    end
    subgraph W4["Week 4 · Autonomy"]
        G["Incident commander<br/>+ investigators"]
        H["Shadow → gated<br/>→ auto-remediate"]
    end
    subgraph W6["Week 6 · Proof"]
        I["Sealed corpus<br/>+ scoring harness"]
        J["Correlation gate<br/>safety + cost audit"]
    end
    W1 --> W2 --> W3 --> W4 --> W6 --> CAP["🏁 The CAB defence:<br/>60 technical + 40 presentation"]

    style CAP fill:#1a1a2e,color:#fff
    style W6 fill:#e8f0fe,stroke:#2b5fd9,stroke-width:2px
```

Week 5 runs alongside rather than inside this chain — it is an optional parallel project on the permission layer, and the capstone works with or without it.

---

## ✅ How you know it worked

By the end of Week 4 you should be able to walk into a change advisory board and answer all six of these without hedging:

1. **Which model handles which workload, and why?** — backed by a routing policy with cost-per-outcome numbers, not preferences.
2. **What is the agent allowed to touch?** — a permission policy and sandboxing posture you can hand to security.
3. **Where does its knowledge come from?** — version-controlled skills, reviewed like code, mined from your own incident history.
4. **How do you know it is right?** — an eval harness with a score against held-out ground truth.
5. **What does it cost, and what does it save?** — a dashboard with cost per engineer, per model, per incident.
6. **What happens when it is wrong?** — human-in-the-loop gates, a documented blast radius, and a rollback path.

Full rubrics are in [`ASSESSMENT.md`](ASSESSMENT.md).

---

## 🧰 Non-negotiable principles

These run through all seven weeks. They come from how Anthropic's own reference implementations are built — notably `oncall-kit`, whose `CLAUDE.md` makes the same division of labour explicit.

> **Propose, don't act.** The agent gathers evidence, forms a hypothesis, and proposes a fix. A human decides what to mitigate and when. Auto-remediation is earned per action type, never granted wholesale.

> **Every claim carries a link.** A diagnosis that says "the database is slow" is worthless. One that says "p99 on `payment-service` rose to 4.2s at 14:03, [dashboard link], correlating with deploy `a3f91c` at 14:01, [commit link]" is actionable.

> **Data before theory.** Pull the metrics and logs first, then form the hypothesis. The reverse order is how agents confabulate.

> **Files over memory.** Durable state — policy, bindings, lessons — lives in version-controlled files, not in a context window that will be compacted away.

> **Bind capabilities, not vendors.** Skills refer to "the metrics source", never "Datadog". One `STACK.md` maps capabilities to your real tools. Swap Datadog for Grafana and no skill changes.

---

## 📂 Folder structure

```
masterclass/
├── README.md                       ← you are here
├── SETUP.md                        ← Week 0 preflight
├── SCENARIO.md                     ← Northwind Commerce: the company, stack, incidents
├── ASSESSMENT.md                   ← rubrics, checkpoints, certification criteria
├── week-01-foundations/            ✅ available
│   ├── README.md
│   ├── day-01-model-landscape.md … day-05-telemetry-roi.md
│   └── lab-assets/
│       ├── CLAUDE.md                       golden-path agent directives
│       ├── settings.json                   permissions + model roles + telemetry
│       ├── model-routing-policy.md         Day 1 artifact template
│       ├── context-budget.md               Day 3 artifact template
│       ├── otel-collector-config.yaml      Day 5 pipeline
│       ├── prometheus-claude.yml           Day 5 scrape jobs
│       ├── alerts-claude.yml               Day 5 cost + efficiency alerts
│       └── docker-compose.yml              Day 5 stack
│
└── week-02-skills/                 ✅ available
    ├── README.md
    ├── day-06-skill-anatomy.md … day-10-skill-evals.md
    └── lab-assets/
        ├── trigger-queries.json            Day 6 trigger evals (8 pos / 8 near-miss)
        ├── STACK.md                        capability → vendor bindings
        ├── ONCALL.md                       severity, routing, closure policy
        ├── lessons.md                      seeded incident log + graduation rule
        ├── sev-triage/
        │   ├── SKILL.md                    thin body, routes to one reference
        │   ├── references/                 4 failure classes, provenance-tagged
        │   └── scripts/                    cluster_logs.py, build_timeline.py
        └── nw-postmortem/
            ├── SKILL.md                    composes with docx + xlsx
            ├── assets/                     postmortem template
            └── scripts/

   week-03-plugins-mcp/                     ✅ 5 lab days + tested plugin
   └── lab-assets/
       ├── nw-aiops/
       │   ├── .claude-plugin/plugin.json   manifest + userConfig for tokens
       │   └── hooks/                       4 gated hooks, 24 assertions green
       ├── mcp.json                         capability bindings, no credentials
       ├── settings-permissions.json        tool allowlist + 4-layer model
       ├── mcp-servers/prometheus_mcp.py    stdlib-only read-only MCP server
       ├── marketplace/                     SHA-pinned catalog + admission policy
       └── ci/                              skill validator, hook tests, filtering

   week-04-agents/                          ✅ complete
   week-05-knowledge-platform/              ✅ complete (optional)
   week-06-capstone/                        ✅ complete (the capstone)
   ├── ARCHITECTURE.md                      how the 30 days compose
   ├── day-26-assembly.md … day-30-cab-defence.md
   └── lab-assets/
       ├── score.py                         grading harness, 60 technical points
       ├── correlate.py                     clustering + burial detection
       ├── ledger.py                        safety audit + cost model
       ├── cab-brief.md                     Day 30 presentation template
       ├── corpus/                          12 incidents, 17-alert storm, ledger, seal
       └── examples/                        a failing submission and a passing one

   week-07-operations/                      ✅ complete (day two)
   ├── ARCHITECTURE.md                      the Day-2 loop + four decay paths
   ├── day-31-first-failure.md … day-35-quarterly-review.md
   └── lab-assets/
       ├── incident.py                      agent-error severity + containment
       ├── drift.py                         unlabelled proxies + canary replay
       ├── requalify.py                     tier-by-tier model re-qualification
       ├── adoption.py                      installed → used → trusted
       ├── qbr.py                           quarterly economics + kill criteria
       ├── postmortem-agent.md              Day 31 template
       ├── drift-watch.md                   Day 32 weekly procedure
       ├── requalification-record.md        Day 33 change record
       ├── qbr-brief.md                     Day 35 renewal presentation
       └── fixtures/                        164 incidents, 13 weeks, 14 teams
```

---

<p align="center">
  <a href="../README.md">⬅️ All About Claude</a> | <strong>Master Class</strong> | <a href="SETUP.md">Week 0: Setup ➡️</a>
</p>
