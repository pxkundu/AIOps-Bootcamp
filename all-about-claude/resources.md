# Curated Resources — Claude for Enterprise AIOps

A verified index of the repositories, specifications and documentation this master class is
built on. Every repository below was checked against the GitHub API when this page was
written — these are real paths, not reconstructions.

---

## 🏛️ The seven core Anthropic repositories

These are the backbone of the master class. Clone them all with the loop in
[`masterclass/SETUP.md`](masterclass/SETUP.md).

### 1. [`anthropics/skills`](https://github.com/anthropics/skills)
**Public repository for Agent Skills.** The exact skills Claude uses to produce Word
documents, PDFs, slide decks and spreadsheets — plus the spec and a template.

- `spec/agent-skills-spec.md` → points to the canonical spec at [agentskills.io/specification](https://agentskills.io/specification)
- `template/SKILL.md` — the minimal valid skill, four lines of frontmatter
- `skills/` — 19 production skills including `docx`, `pdf`, `pptx`, `xlsx`, `mcp-builder`,
  `skill-creator`, `webapp-testing`, `frontend-design`, `canvas-design`, `brand-guidelines`
- `.claude-plugin/marketplace.json` — installable as a marketplace

**Used in:** Week 2 throughout. Read `skills/skill-creator/` before authoring your own.

### 2. [`anthropics/claude-code-playground`](https://github.com/anthropics/claude-code-playground)
**The setups Anthropic's DevRel team actually uses.** Explicitly *not* best-practice canon —
its README says to treat it as "here is what we did", not "here is what you should do". That
framing is what makes it useful: it is how a team that lives in this tool configures it.

| Directory | Contents |
|---|---|
| `claude-code/claude-md/` | Real `CLAUDE.md` files with commentary on *why* |
| `claude-code/settings/` | `settings.json` examples |
| `claude-code/hooks/` | Hook examples, one folder per hook |
| `claude-code/workflows/` | End-to-end personal setups |
| `claude-code/mods/` | Plugins that redraw the Claude Code UI — `blast-radius`, `replay-theater`, `token-weather` |
| `demos/`, `launch-demos/` | Art-of-the-possible demos with the exact prompts used |

**Used in:** Week 1 Days 2–3. The `token-weather` mod gives you a live context-window gauge.

### 3. [`anthropics/claude-plugins-official`](https://github.com/anthropics/claude-plugins-official)
**The Anthropic-managed plugin directory.** Around 40 first-party plugins plus 14 external
integrations (Asana, GitHub, GitLab, Linear, Playwright, Terraform, Telegram, Discord, iMessage).

Most relevant to AIOps:

| Plugin | What it does |
|---|---|
| `plugin-dev` | Skills for building plugins: structure, hooks, commands, agents, MCP, settings |
| `claude-security` | Threat modelling, scanning, triage, patch generation — 17 specialised agents |
| `pr-review-toolkit` | `code-reviewer`, `silent-failure-hunter`, `type-design-analyzer`, `pr-test-analyzer` |
| `hookify` | User-configurable hooks from `.local.md` rule files |
| `claude-md-management` | Managing `CLAUDE.md` across a large organisation |
| `session-report` | Session summaries for usage reporting |
| `mcp-server-dev`, `agent-sdk-dev` | Development kits |

```bash
claude plugin marketplace add anthropics/claude-plugins-official
claude plugin install plugin-dev@claude-official
```

**Used in:** Week 3 throughout.

### 4. [`anthropics/knowledge-work-plugins`](https://github.com/anthropics/knowledge-work-plugins)
**Turns Claude into a role specialist.** Plugins for engineering, data, design, finance, legal,
HR, customer support, bio-research and enterprise search.

The `engineering/` plugin is directly applicable to AIOps — its skills are `architecture`,
`code-review`, `debug`, `deploy-checklist`, `documentation`, **`incident-response`**,
`standup`, `system-design`, `tech-debt`, `testing-strategy`.

Also note `data/` (`analyze`, `build-dashboard`, `sql-queries`, `statistical-analysis`,
`validate-data`) and `enterprise-search/` (`search-strategy`, `knowledge-synthesis`, `digest`).

Each plugin ships a `CONNECTORS.md` and `.mcp.json` — a good model for the capability-binding
pattern you build in Week 2.

**Used in:** Week 2 Day 9, Week 3 Days 13–14.

### 5. [`anthropics/launch-your-agent`](https://github.com/anthropics/launch-your-agent)
**It interviews you about your idea, then launches your agent and puts it on a schedule.**
Claude Code skills that take a founder from idea to a live Claude Managed Agent.

- `.claude/skills/launch-your-agent/` — the interview skill, with `references/interview.md`,
  `cma-api.md`, `mock-connectors.md`, `examples-bank.md`
- `cma-primitives.md` — Claude Managed Agent primitives
- `.claude/skills/wrap-up/` — the closing skill

**Used in:** Week 4. Also the single best worked example of a *conversational* skill.

### 6. [`anthropics/claude-quickstarts`](https://github.com/anthropics/claude-quickstarts)
**Deployable starter apps.** A customer support agent, a financial data analyst, computer-use
and browser-use demos, and an autonomous coding agent.

Notable for AIOps: `agents/` (the core agent pattern with tools), `autonomous-coding/`
(including `security.py` — worth reading before you write your own guardrails), and
`computer-use-best-practices/`.

**Used in:** Week 4 Days 16–17.

### 7. [`anthropics/oncall-kit`](https://github.com/anthropics/oncall-kit)
**The single most relevant repository in this list.** A reference implementation for putting
Claude in an incident channel: it investigates, posts a grounded diagnosis with a link behind
every claim, and a human decides.

Why it matters here:

- **Vendor-neutral by construction.** No skill names a tool. Skills refer to *capabilities*,
  and one generated `STACK.md` binds each capability to your real stack. Swap Datadog for
  Grafana and no skill changes.
- **Playbooks are mined, not written.** Setup reads your team's past incidents and drafts
  playbooks from what your team actually did.
- **It ships with an answer key.** `test-fixtures/` contains 48 synthetic incidents,
  `ground-truth.json` and `ANSWER-KEY.md` — so you can *score* your work.
- **The division of labour is explicit.** `CLAUDE.md` states it as an invariant: Claude
  gathers evidence, proposes, verifies, communicates. Humans decide what to mitigate and when.

```bash
git clone https://github.com/anthropics/oncall-kit
cd oncall-kit && claude
# paste the one instruction from test-fixtures/RUNBOOK.md -- zero connections needed
```

**Used in:** the lab corpus for Weeks 2 and 4, and the fallback environment in `SETUP.md`.

---

## 🔭 Observability, security & governance

| Repo | Why it is here |
|---|---|
| [`claude-code-monitoring-guide`](https://github.com/anthropics/claude-code-monitoring-guide) | **Week 1 Day 5's backbone.** OTel collector config, Prometheus scrape config, Grafana dashboard JSON, and a complete ROI methodology in `claude_code_roi_full.md` |
| [`sandbox-runtime`](https://github.com/anthropics/sandbox-runtime) | Lightweight filesystem and network restriction for agent processes — enforcement below the model |
| [`claude-code-security-review`](https://github.com/anthropics/claude-code-security-review) | AI-powered security review as a GitHub Action |
| [`defending-code-reference-harness`](https://github.com/anthropics/defending-code-reference-harness) | Skills for threat modelling, scanning, triage and patching, plus an autonomous scanner |
| [`oss-scanner`](https://github.com/anthropics/oss-scanner) | Open-source dependency scanning |

---

## 🤖 Agent SDK & advanced patterns

| Repo | Contents |
|---|---|
| [`claude-agent-sdk-python`](https://github.com/anthropics/claude-agent-sdk-python) | Python Agent SDK |
| [`claude-agent-sdk-typescript`](https://github.com/anthropics/claude-agent-sdk-typescript) | TypeScript Agent SDK |
| [`claude-agent-sdk-demos`](https://github.com/anthropics/claude-agent-sdk-demos) | Working demo applications |
| [`agent-sdk-workshop`](https://github.com/anthropics/agent-sdk-workshop) | Guided workshop |
| [`single-agent-loop-kit`](https://github.com/anthropics/single-agent-loop-kit) | The minimal agent loop |
| [`cwc-long-running-agents`](https://github.com/anthropics/cwc-long-running-agents) | Patterns for agents that run for hours |

### [`anthropics/cwc-workshops`](https://github.com/anthropics/cwc-workshops) — the hidden gem

Materials from Anthropic-run *Code with Claude* workshops. Several map directly onto this
curriculum:

| Workshop | Relevance |
|---|---|
| `rightmodel/` | Audit an eval suite and sweep it across models and inference parameters for best quality-per-dollar — **the exact pattern in Week 1 Day 1 and Week 4 Day 19** |
| `ship-your-first-managed-agent/` | A Streamlit on-call dashboard with an offline SRE agent panel: runbook skill, custom tools, multiagent incident commander with an investigator per page, memory stores, PDF postmortem output |
| `agent-decomposition/` | Decompose a 400-line-prompt agent into skills + code execution + callable agents, with evals verifying each step |
| `eval-driven-agent-development/` | Six graded variants with a two-layer grader (programmatic metrics + LLM-as-judge) — **Week 4 Day 19's model** |
| `agents-that-remember/` | Memory primitives: cross-session memory stores, then transcript consolidation |
| `building-blocks/` | Six short Python programs, one per platform feature: code execution, programmatic tool calling, tool search, the advisor tool, effort, and the memory tool with context editing |
| `production-ready-agent/`, `research-desk/` | Multi-agent systems with coordinators, parallel sub-agents, memory and MCP |

---

## 📖 Learning & prompt engineering

| Resource | Contents |
|---|---|
| [`claude-cookbooks`](https://github.com/anthropics/claude-cookbooks) | The canonical notebook collection: tool use, RAG, prompt caching, sub-agents |
| [`prompt-eng-interactive-tutorial`](https://github.com/anthropics/prompt-eng-interactive-tutorial) | Anthropic's interactive prompt engineering tutorial |
| [`courses`](https://github.com/anthropics/courses) | Anthropic's educational courses |
| [`code-migration-kit-with-claude-code`](https://github.com/anthropics/code-migration-kit-with-claude-code) | Prompts, templates and scripts for large-scale language migrations |

---

## 🏭 Industry & role packs

| Repo | Domain |
|---|---|
| [`financial-services`](https://github.com/anthropics/financial-services) | Financial services workflows |
| [`claude-for-legal`](https://github.com/anthropics/claude-for-legal) | Legal workflow plugins |
| [`life-sciences`](https://github.com/anthropics/life-sciences) | Life sciences marketplace |
| [`healthcare`](https://github.com/anthropics/healthcare) | Healthcare workflows |
| [`commerce-agents`](https://github.com/anthropics/commerce-agents) | Shopping and merchant agent blueprints |
| [`k12-teacher-skills`](https://github.com/anthropics/k12-teacher-skills) | Skills and eval rubrics for K-12 |

---

## 📐 Specifications & documentation

| Resource | What it covers |
|---|---|
| [agentskills.io/specification](https://agentskills.io/specification) | **The Agent Skills spec.** Frontmatter fields (`name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools`), directory conventions, progressive disclosure, validation |
| [docs.claude.com — Models overview](https://docs.claude.com/en/docs/about-claude/models/overview) | Current lineup, IDs per platform, pricing, context windows, retirement dates |
| [Claude Code documentation](https://docs.claude.com/en/docs/claude-code) | Settings, hooks, permissions, monitoring, plugins |
| [Model Context Protocol](https://modelcontextprotocol.io) | The MCP specification |
| [`modelcontextprotocol/servers`](https://github.com/modelcontextprotocol/servers) | Reference MCP servers for Postgres, Slack, GitHub, Drive and more |
| [`claude-constitution`](https://github.com/anthropics/claude-constitution) | The foundational document describing Claude's values and behaviour |

---

## 🧩 Plugin marketplaces

```bash
# Anthropic-maintained
claude plugin marketplace add anthropics/claude-plugins-official

# Community-submitted, security-scanned and reviewed
claude plugin marketplace add anthropics/claude-plugins-community

# Role-specific knowledge work
claude plugin marketplace add anthropics/knowledge-work-plugins

# Agent Skills
claude plugin marketplace add anthropics/skills
```

[`claude-plugins-community`](https://github.com/anthropics/claude-plugins-community) is a
read-only mirror synced nightly from Anthropic's review pipeline — every listed plugin has
passed automated security scanning. It is also the model for the private marketplace you
build in Week 3 Day 14.

---

## 🌍 Community

| Resource | Focus |
|---|---|
| [Agent Skills Discord](https://agentskills.io) | Official community for the skills ecosystem |
| [`hesreallyhim/awesome-claude-code`](https://github.com/hesreallyhim/awesome-claude-code) | Community index of plugins, skills and orchestrators |
| [`erkcet/awesome-claude-code`](https://github.com/erkcet/awesome-claude-code) | `CLAUDE.md` templates, MCP servers, hook recipes |

---

## 🔗 Related material in this folder

- [`masterclass/`](masterclass/) — the 4-week curriculum
- [`all-about-skills.md`](all-about-skills.md) — `SKILL.md` and `CLAUDE.md` as a configuration paradigm
- [`enterprise-integration-patterns.md`](enterprise-integration-patterns.md) — ready-to-adapt configs for GitHub Actions, Slack, Datadog, Jira and AWS SAM

---

> **A note on freshness.** Repository contents, model IDs and pricing change faster than any
> curated list. Everything here was verified against the GitHub API and official documentation
> at the time of writing. Before relying on a model ID or price, check
> [docs.claude.com](https://docs.claude.com/en/docs/about-claude/models/overview).
