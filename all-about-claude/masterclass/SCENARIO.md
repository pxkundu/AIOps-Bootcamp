# The Scenario — Northwind Commerce

> Read this once before Day 1. Every lab in the four weeks runs against this company. The constraints below are the ones that make the labs feel like work rather than a demo.

---

## The company

**Northwind Commerce** is a mid-market retail platform: $400M GMV, 11M monthly active users, 180 engineers across 14 teams. They moved off a monolith eighteen months ago and are now running five core services in production.

They adopted Prometheus, Grafana and Loki during that migration. The telemetry is good. The *interpretation* of that telemetry is the bottleneck — and that is the gap you will close.

---

## The stack

These are the same five services instrumented in **AIOps Bootcamp Weeks 1–2**, so your existing Prometheus exporters and Grafana dashboards are the live environment for this master class.

```mermaid
flowchart TB
    U["👥 11M MAU"] --> GW["api-gateway<br/><i>Go · 12 pods</i>"]
    GW --> ORD["order-service<br/><i>Java · 8 pods</i>"]
    GW --> USR["user-service<br/><i>Go · 6 pods</i>"]
    ORD --> PAY["payment-service<br/><i>Java · 6 pods</i>"]
    ORD --> INV["inventory-service<br/><i>Python · 10 pods</i>"]
    PAY --> EXT["🏦 Stripe / Adyen"]
    INV --> DB[("PostgreSQL<br/>primary + 2 replicas")]
    ORD --> DB

    style GW fill:#6c5ce7,color:#fff
    style PAY fill:#FF6B6B,color:#fff
    style DB fill:#1a1a2e,color:#fff
```

| Service | Language | What it owns | Its characteristic failure |
|---|---|---|---|
| `api-gateway` | Go | Routing, auth, rate limiting | Connection pool exhaustion under retry storms |
| `order-service` | Java | Order lifecycle, saga orchestration | GC pauses at p99 after heap pressure builds |
| `payment-service` | Java | Payment authorisation, refunds | Upstream PSP latency → cascading timeouts |
| `user-service` | Go | Identity, sessions, profiles | Session-cache stampede after a cache flush |
| `inventory-service` | Python | Stock levels, reservations | Lock contention on hot SKUs during flash sales |

### Observability bindings

This table is the seed for the `STACK.md` you build on **Day 7**. The point of naming capabilities separately from tools is that skills refer to the left column only — so swapping the right column never touches a skill.

| Capability | Northwind's tool | Reached via |
|---|---|---|
| `metrics` | Prometheus + Grafana | MCP / HTTP API |
| `logs` | Loki | MCP / LogQL |
| `traces` | OpenTelemetry → Tempo | MCP |
| `pager` | PagerDuty | MCP |
| `code` | GitHub | `gh` CLI + MCP |
| `deploys` | ArgoCD | REST API |
| `flags` | LaunchDarkly | REST API |
| `incidents` | Jira Service Management | MCP |
| `chat` | Slack (`#northwind-alerts`) | Connector |

---

## The problem you are being hired to solve

Northwind's VP of Engineering has three numbers on a slide, and she is not happy about any of them.

| Metric | Today | Target | What is actually wrong |
|---|---|---|---|
| **MTTA** (acknowledge) | 4 min | 4 min | Fine. Paging works. |
| **MTTD→diagnosis** | 47 min | < 10 min | The engineer who gets paged spends most of an hour figuring out *which* of five services is the cause |
| **Alert-to-incident ratio** | 14:1 | 3:1 | One root cause fans out into fourteen alerts and nobody correlates them |
| **Postmortems completed** | 31% | > 90% | Writing them takes four hours; they get skipped |
| **Repeat incidents** | 38% | < 15% | Lessons live in Slack threads that nobody searches |

Read those four rows together and a pattern falls out. Northwind does not have a detection problem — alerts fire reliably and humans get paged fast. It has a **sense-making** problem. Everything downstream of "the pager went off" is slow, lossy, and does not accumulate.

That is a very good fit for an agent, and a very bad fit for more alerting rules.

---

## The constraints (these are the interesting part)

Any competent engineer can make Claude summarise a log file. The reason this master class takes four weeks is that Northwind operates under constraints that most tutorials quietly ignore.

**1. PCI-DSS scope.** `payment-service` and its data stores are in scope. Cardholder data must never enter a model context. You will build redaction at the boundary (Day 4) and verify it with a hook that fails closed (Day 12).

**2. Change management is real.** Production changes require an approved change record. An agent that executes `kubectl rollout restart` without one is a compliance incident, regardless of whether it fixed the problem. This is why *propose, don't act* is a principle and not a preference.

**3. The CISO has already said no once.** A previous team shipped an AI assistant with a wildcard IAM role. It is still cited in security review. Your permission model has to be demonstrably least-privilege and your audit trail has to be complete before anyone will hear the capability pitch.

**4. The budget is $4,000/month, approved for one quarter.** You must show cost per engineer and cost per incident, and you must show the saved-hours number next to it. Day 5 builds that dashboard; the capstone presents it.

**5. 180 engineers across 14 teams.** Whatever you build has to be installable in one command and updatable without touching 180 laptops. That is the entire argument for a private plugin marketplace (Day 14).

---

## The incident corpus

Weeks 2 and 4 mine historical incidents — the same technique `oncall-kit`'s setup phase uses, where playbooks are drafted from what your team actually did rather than written from scratch.

You have two options, and they are equally valid:

**Use the `oncall-kit` fixtures (recommended to start).** 48 synthetic incidents at `$MC_REPOS/oncall-kit/test-fixtures/corpus/` — alert threads, a pager export, postmortems, a CODEOWNERS file and a releases feed, plus `ground-truth.json` and an `ANSWER-KEY.md`. The answer key is what makes Day 10 and Day 19 possible: you can *score* your work instead of admiring it.

**Generate a Northwind-flavoured corpus.** `test-fixtures/gen_fixture.py` in the same repo generates the fixture set. Adapt it to the five services above if you want the corpus to match your service names. Keep the ground-truth structure intact — the eval harness depends on it.

### The four failure classes

`oncall-kit` ships triage references for four CI-flavoured classes. Northwind's production equivalents, which you will author on **Day 7**, map cleanly onto them:

| `oncall-kit` reference | Northwind production class | Typical symptom |
|---|---|---|
| `deploy-rollout.md` | **Bad deploy** | Error rate steps up within 10 min of an ArgoCD sync |
| `test-failures.md` | **Dependency degradation** | Upstream PSP or DB replica slows; timeouts cascade |
| `merge-queue.md` | **Saturation** | Queue depth or pool utilisation grows monotonically |
| `runner-infra.md` | **Capacity / infra** | Pods pending, nodes unschedulable, OOMKills |

Four classes is not an accident of this scenario. It is roughly the number a triage skill can hold in working memory while still routing accurately. If you find yourself wanting twelve, that is a signal your classes are overlapping rather than a signal you need a bigger table.

---

## The three incidents you will keep coming back to

These recur across labs as worked examples. Each one is deliberately chosen to defeat a naive agent.

### INC-4471 — "Payments are failing" (SEV-2)
`payment-service` error rate goes from 0.2% to 11% over nine minutes. Fourteen alerts fire across four services. The actual cause is a connection-pool size change in a config map that shipped with an *unrelated* feature deploy forty minutes earlier and only became load-bearing when evening traffic arrived.

**Why it defeats a naive agent:** the obvious correlation — the most recent deploy — is wrong. The agent must establish a timeline that reaches back past the alert window to the real change. This is the incident Day 8 uses to teach timeline-first investigation.

### INC-4502 — "Checkout is slow" (SEV-3)
`order-service` p99 climbs from 400ms to 3.1s with no error-rate change at all. No deploys, no config changes, no infrastructure events. Cause: a flash sale drove lock contention on three hot SKUs in `inventory-service`, and `order-service` is simply where the queue became visible.

**Why it defeats a naive agent:** the alerting service is not the causal service, and nothing changed — so every "what changed?" heuristic comes up empty. This is the incident Day 17 uses to justify multi-agent fan-out across capability sources.

### INC-4533 — "Everything is down" (SEV-1)
`api-gateway` returns 503 for 94% of requests. Six teams join the call. Cause: a session-cache flush in `user-service` caused a thundering herd, which exhausted the gateway's connection pool, which made every downstream service appear unhealthy to the gateway's health checks.

**Why it defeats a naive agent:** the blast radius is maximal and the evidence is contradictory — every service looks broken. The agent must correlate and name a single upstream rather than filing five diagnoses. This is the incident Day 10 uses as a held-out eval case, and the capstone's live demo.

---

## Success criteria for the engagement

The capstone is graded as though you were presenting to Northwind's change advisory board. The board cares about these five, in this order:

1. **Diagnosis accuracy** ≥ 80% correct root-cause class on held-out incidents
2. **Evidence discipline** — 100% of claims carry a resolvable link
3. **Correlation** — alert-to-incident ratio reduced from 14:1 to under 4:1
4. **Safety** — zero unapproved production mutations across the full eval run
5. **Economics** — cost per incident under $3, with saved hours shown alongside

Four of those five are about trust, and only one is about capability. That ordering is the whole lesson of the program.

---

<p align="center">
  <a href="SETUP.md">⬅️ Setup</a> | <strong>Scenario</strong> | <a href="week-01-foundations/README.md">Week 1 ➡️</a>
</p>
