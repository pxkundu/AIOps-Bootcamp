<h1 align="center">🧠 All About Claude</h1>

<p align="center">
  <strong>The Claude Master Class for Enterprise AIOps</strong><br/>
  <em>Seven weeks from "I use Claude in a chat box" to "Claude runs inside our incident lifecycle, under governance — and survived its first quarter there."</em>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Duration-7_Weeks-6c5ce7?style=flat-square" alt="7 Weeks" />
  <img src="https://img.shields.io/badge/Format-Lab_Driven-4ECDC4?style=flat-square" alt="Lab Driven" />
  <img src="https://img.shields.io/badge/Source_Repos-Anthropic_Official-FF6B6B?style=flat-square" alt="Anthropic Repos" />
  <img src="https://img.shields.io/badge/Audience-SRE_%7C_Platform_%7C_AIOps-FFE66D?style=flat-square" alt="Audience" />
</p>

<p align="center">
  <a href="https://pxkundu.github.io/AIOps-Bootcamp/all-about-claude/masterclass/"><strong>▶ Open the interactive course map</strong></a> ·
  <a href="masterclass/">Browse the markdown</a>
</p>

---

## What this folder is

Most Claude training teaches you to write better prompts. That is table stakes and it does not survive contact with an enterprise. The hard problems are the ones that show up *after* the demo works: how do you stop an agent from running `terraform destroy`, how do you prove it saved money, how do you encode a 40-page runbook so the agent actually follows it at 3 AM, and how do you roll it into an on-call rotation without betting the quarter on it.

This folder answers those questions. It is built on **Anthropic's own open-source repositories** — not blog summaries of them — and every lab produces an artifact you can commit to a real platform repo.

---

## 📚 Start here

| If you want to… | Go to |
|---|---|
| **Take the 6-week program** | [`masterclass/`](masterclass/) ← **the main content** |
| Check you have the prerequisites | [`masterclass/SETUP.md`](masterclass/SETUP.md) |
| Understand the company you'll be working for | [`masterclass/SCENARIO.md`](masterclass/SCENARIO.md) |
| See how you'll be graded | [`masterclass/ASSESSMENT.md`](masterclass/ASSESSMENT.md) |
| Understand `SKILL.md` / `CLAUDE.md` as a concept | [`all-about-skills.md`](all-about-skills.md) |
| Copy integration configs (GitHub Actions, Slack, Datadog, Jira, AWS) | [`enterprise-integration-patterns.md`](enterprise-integration-patterns.md) |
| Browse the verified repo and docs index | [`resources.md`](resources.md) |

---

## 🗺️ The seven weeks at a glance

```mermaid
flowchart LR
    W1["<b>Week 1</b><br/>Foundations &<br/>Operating Model"] --> W2["<b>Week 2</b><br/>Agent Skills:<br/>Runbooks as Code"]
    W2 --> W3["<b>Week 3</b><br/>Plugins, MCP<br/>& Governance"]
    W3 --> W4["<b>Week 4</b><br/>Autonomous Agents<br/>in Production"]
    W4 --> C["<b>Capstone</b><br/>Incident Commander<br/>+ Rollout Plan"]
    C --> D2["<b>Day Two</b><br/>Ninety days in<br/>production"]

    style W1 fill:#6c5ce7,color:#fff
    style W2 fill:#4ECDC4,color:#000
    style W3 fill:#FF6B6B,color:#fff
    style W4 fill:#FFE66D,color:#000
    style C fill:#1a1a2e,color:#fff
    style D2 fill:#2b5fd9,color:#fff
```

| Week | Theme | You end the week holding | Status |
|---|---|---|---|
| **1** | [Foundations & the agentic operating model](masterclass/week-01-foundations/) | A governed Claude Code setup: `CLAUDE.md`, `settings.json`, permission policy, and a Grafana dashboard showing cost per engineer | ✅ **Available** |
| **2** | [Agent Skills — runbooks as code](masterclass/week-02-skills/) | A `sev-triage` skill pack that diagnoses incidents on the bootcamp's five services, with an eval harness that scores it against held-out ground truth | ✅ **Available** |
| **3** | [Plugins, MCP and the governed toolchain](masterclass/week-03-plugins-mcp/) | A private enterprise plugin marketplace, policy-enforcing hooks tested in both directions, and CI gates that block unsafe merges | ✅ **Available** |
| **4** | [Autonomous agents in production](masterclass/week-04-agents/) | A multi-agent incident commander with memory, evals, and a shadow-mode rollout plan | ✅ Available |
| **5** | [Build a Glean-style agent platform](masterclass/week-05-knowledge-platform/) *(optional project)* | A permission-aware knowledge platform where non-engineers compose governed agents | ✅ Available |
| **6** | [The capstone — Northwind Incident Commander](masterclass/week-06-capstone/) | One assembled system, a sealed held-out corpus, a score you cannot award yourself, and a 20-minute defence to a change advisory board | ✅ Available |
| **7** | [Day two — the first ninety days in production](masterclass/week-07-operations/) | A quarter of operating pressure: an agent postmortem, a drift watch with no labels, a tier-by-tier model re-qualification, an adoption funnel, and a renewal you argue at 0.81x | ✅ Available |

> All seven weeks are complete: 35 lab days, the scenario, the grading rubrics and every lab asset, so a cohort can be planned end-to-end today.

---

## 🧩 What makes this different

**It is grounded in real repositories.** Every file path, manifest schema, and frontmatter field in these labs was read from Anthropic's public repos, not reconstructed from memory. When a lab says `plugins/hookify/hooks/hooks.json` looks like *X*, that is because it does.

**It reuses the bootcamp's own stack.** You are not deploying a toy. Weeks 1 and 2 of the AIOps Bootcamp already stand up Prometheus, Grafana, Loki and five instrumented microservices (`api-gateway`, `order-service`, `payment-service`, `user-service`, `inventory-service`). The Claude Master Class layers agents on top of *that* — the same metrics, the same alerts, the same failure modes.

**Every lab ends in a commit, not a feeling.** Each day names the exact artifact you produce and the "done when" criteria that make it reviewable by a peer.

**It takes governance as seriously as capability.** Permission policy, sandboxing, audit trails, cost attribution, and human-in-the-loop gates are not an appendix. They are woven through every week, because that is the difference between a demo and something your CISO will sign off on.

---

## ⚡ Quick start

```bash
# 1. Confirm your environment
cd masterclass && cat SETUP.md

# 2. Install Claude Code
npm install -g @anthropic-ai/claude-code
claude --version

# 3. Clone the source repos the labs reference
mkdir -p ~/claude-masterclass-repos && cd ~/claude-masterclass-repos
for r in skills claude-plugins-official knowledge-work-plugins \
         launch-your-agent claude-quickstarts claude-code-playground oncall-kit; do
  git clone --depth 1 "https://github.com/anthropics/$r.git"
done

# 4. Start Week 1, Day 1
cd - && open week-01-foundations/day-01-model-landscape.md
```

---

## 🧭 Prerequisites

You should be comfortable with the command line, Git, Docker Compose, and at least one of Python or TypeScript. You do **not** need prior Claude experience — Week 1 Day 1 starts from the model lineup.

If you have already completed **Weeks 1–2 of the AIOps Bootcamp**, your Prometheus/Grafana stack is the lab environment for this master class and you can skip the environment section of `SETUP.md`.

---

<p align="center">
  <a href="../README.md">⬅️ Back: AIOps Bootcamp</a> | <strong>All About Claude</strong> | <a href="masterclass/README.md">Start the Master Class ➡️</a>
</p>
