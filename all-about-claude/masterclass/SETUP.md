# Week 0 — Preflight

> Do this before Day 1. Budget 90 minutes. If something here fails, fix it now rather than debugging it mid-lab.

---

## 1. Accounts and access

| What | Why you need it | Notes |
|---|---|---|
| **Anthropic Console account** | API key for SDK labs (Week 4) | [console.anthropic.com](https://console.anthropic.com) |
| **Claude Code access** | Weeks 1–3 run almost entirely here | A Claude subscription or API credits |
| **GitHub account** | Plugin marketplace + CI labs (Week 3) | A repo you can push to |
| **Docker Desktop / Engine** | Prometheus, Grafana, OTel collector | 8 GB RAM allocated minimum |

> **Enterprise note:** if your organisation routes Claude through **Amazon Bedrock**, **Claude Models on Google Cloud**, **Microsoft Foundry**, or the **Claude Platform on AWS**, you do not need a direct Anthropic API key. Day 1 covers how model IDs differ per platform and the labs call that out where it matters.

---

## 2. Toolchain

```bash
# Claude Code
npm install -g @anthropic-ai/claude-code
claude --version

# Python 3.11+ (Week 2 scripts, Week 4 Agent SDK)
python3 --version
python3 -m pip install --upgrade uv

# Node 20+ (hooks, mods, TypeScript SDK)
node --version

# Supporting CLIs
# jq for JSON wrangling, gh for the CI labs
jq --version
gh --version
```

Authenticate once:

```bash
claude
# follow the login flow, then /exit
```

---

## 3. Clone the source repositories

Every lab references real files in Anthropic's public repos. Clone them to one place so you can read along.

```bash
mkdir -p ~/claude-masterclass-repos && cd ~/claude-masterclass-repos

for r in \
  skills \
  claude-plugins-official \
  knowledge-work-plugins \
  launch-your-agent \
  claude-quickstarts \
  claude-code-playground \
  oncall-kit \
  claude-code-monitoring-guide \
  claude-agent-sdk-python \
  cwc-workshops
do
  git clone --depth 1 "https://github.com/anthropics/$r.git"
done
```

Set an environment variable the labs refer to:

```bash
echo 'export MC_REPOS="$HOME/claude-masterclass-repos"' >> ~/.zshrc
source ~/.zshrc
```

**Smoke test** — this should print the Agent Skills template:

```bash
cat "$MC_REPOS/skills/template/SKILL.md"
```

Expected output:

```markdown
---
name: template-skill
description: Replace with description of the skill and when Claude should use it.
---

# Insert instructions below
```

---

## 4. The lab environment

The master class runs against the **Northwind Commerce** stack — five instrumented microservices behind Prometheus, Grafana and Loki. See [`SCENARIO.md`](SCENARIO.md) for what they do and how they fail.

### Option A — you have already done AIOps Bootcamp Weeks 1–2 ✅

You are done. Your existing stack is the lab environment:

```bash
cd ../../week-02-data-engineering/day-03-metrics/project
docker compose up -d
docker compose ps        # expect prometheus, grafana, and the 5 exporters
```

Confirm Grafana at <http://localhost:3000> and Prometheus at <http://localhost:9090>.

### Option B — starting fresh

Bring up the same stack directly:

```bash
cd ../../week-02-data-engineering/day-03-metrics/project
docker compose up -d
python3 simulators/traffic_simulator.py &   # generates baseline load
```

Give it ten minutes of traffic so the time series have something to say before you start Week 1 Day 5.

### Option C — zero infrastructure

Weeks 1–3 can run entirely against the **`oncall-kit` fixture corpus**: 48 synthetic incidents with an answer key, no connections and nothing real to clean up.

```bash
cd "$MC_REPOS/oncall-kit"
claude
# then paste the single instruction from test-fixtures/RUNBOOK.md
```

This is the lowest-friction path and it is genuinely good — the fixture doubles as the kit's own regression test. You will miss the live-telemetry portions of Day 5 and Day 17.

---

## 5. Your working repository

Create the repo where your artifacts land. Every day's "Artifact" beat commits here.

```bash
mkdir -p ~/northwind-aiops && cd ~/northwind-aiops
git init

mkdir -p .claude/skills .claude/plugins docs/policy agents evals observability

cat > README.md <<'EOF'
# Northwind AIOps — Claude Master Class working repository

Artifacts produced during the 4-week Claude Master Class.

- `.claude/`        Claude Code configuration, skills, plugins
- `docs/policy/`    Model routing, permissions, context budget
- `agents/`         Agent SDK implementations (Week 4)
- `evals/`          Eval harnesses and score reports
- `observability/`  OTel collector, Prometheus, Grafana provisioning
EOF

git add -A && git commit -m "chore: scaffold master class working repo"
```

---

## 6. Preflight checklist

Tick all eight before Day 1:

- [ ] `claude --version` prints a version and `claude` logs in successfully
- [ ] `python3 --version` is 3.11 or higher
- [ ] `node --version` is 20 or higher
- [ ] `$MC_REPOS` is set and contains all ten cloned repos
- [ ] `cat "$MC_REPOS/skills/template/SKILL.md"` prints the template
- [ ] Either the Docker stack is up **or** you have chosen Option C
- [ ] `~/northwind-aiops` exists with an initial commit
- [ ] You have read [`SCENARIO.md`](SCENARIO.md)

---

## 7. Cost expectations

Set expectations with whoever is paying before you start.

| Week | Dominant activity | Rough token profile |
|---|---|---|
| 1 | Reading, configuration, one telemetry lab | Low |
| 2 | Skill authoring + eval runs over a 48-incident corpus | Moderate — eval sweeps dominate |
| 3 | Plugin and hook development, CI dry runs | Low to moderate |
| 4 | Multi-agent fan-out + graded variant sweeps | Highest — Day 19 is the peak |

Three levers keep this cheap, and you will configure all three during the program:

- **Route by workload.** Haiku 5.5 for classification and routing, Sonnet 5.5 for the broad middle, Opus 5.5 for long-horizon agentic work. Day 1.
- **Cache aggressively.** Skill bodies and reference files are stable prefixes — exactly what prompt caching is for. Day 3.
- **Measure from day one.** You cannot optimise what you are not instrumenting. Day 5 stands up the dashboard.

---

<p align="center">
  <a href="README.md">⬅️ Master Class</a> | <strong>Setup</strong> | <a href="SCENARIO.md">Scenario ➡️</a>
</p>
