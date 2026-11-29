# Week 1 — Lab Assets

Reference implementations for the Week 1 labs. These are **starting points to adapt**, not
drop-in answers. The numbers in the policy documents are placeholders — the artifact only
counts once you have replaced them with values you measured.

---

| File | Day | Copy to | Purpose |
|---|---|---|---|
| [`model-routing-policy.md`](model-routing-policy.md) | 1 | `docs/policy/` | Workload → model routing with escalation criteria and cost projection |
| [`CLAUDE.md`](CLAUDE.md) | 2 | repo root | Standing rules, build commands, authorised incident pathway |
| [`settings.json`](settings.json) | 2, 4 | `.claude/` | Permission allowlist, deny rules, model roles, telemetry env |
| [`context-budget.md`](context-budget.md) | 3 | `docs/policy/` | Four-tier context budget, caching strategy, per-workload ceilings |
| [`otel-collector-config.yaml`](otel-collector-config.yaml) | 5 | `observability/` | OTLP receiver → Prometheus exporter, with attribute scrubbing |
| [`prometheus-claude.yml`](prometheus-claude.yml) | 5 | `observability/` | Scrape jobs for Claude Code and outcome metrics |
| [`alerts-claude.yml`](alerts-claude.yml) | 5 | `observability/` | Cost burn rate, cache regression, acceptance rate alerts |
| [`docker-compose.yml`](docker-compose.yml) | 5 | `observability/` | Collector, plus optional standalone Prometheus/Grafana |

---

## Quick start

```bash
cd ~/northwind-aiops
LAB="<path-to-this-repo>/all-about-claude/masterclass/week-01-foundations/lab-assets"

mkdir -p docs/policy .claude observability

cp "$LAB/CLAUDE.md"                    ./CLAUDE.md
cp "$LAB/settings.json"                .claude/settings.json
cp "$LAB/model-routing-policy.md"      docs/policy/
cp "$LAB/context-budget.md"            docs/policy/
cp "$LAB"/{otel-collector-config.yaml,prometheus-claude.yml,alerts-claude.yml,docker-compose.yml} observability/
```

Then work through the days in order and edit each file as its lab directs.

---

## Before you use these

**Strip the `$comment` keys from `settings.json`** if your validator rejects unknown fields.
They are there to explain the reasoning, not to be loaded.

**Confirm the metric names.** The PromQL in `alerts-claude.yml` and the Day 5 dashboard
assumes metric names that vary across Claude Code versions. Check what you actually get:

```bash
curl -s localhost:8889/metrics | grep claude_code
```

**Do not inherit the benchmark table.** `model-routing-policy.md` §5 contains illustrative
numbers in italics. A routing policy built on someone else's benchmark is a guess with a
template — run `route_bench.py` and replace them.

**Port choices avoid collisions.** The standalone Prometheus and Grafana in
`docker-compose.yml` bind to 9091 and 3001 so they do not clash with the AIOps Bootcamp stack
on 9090 and 3000. If you already run that stack, start only the collector and add the scrape
jobs to your existing Prometheus instead.

---

<p align="center">
  <a href="../README.md">⬅️ Week 1</a>
</p>
