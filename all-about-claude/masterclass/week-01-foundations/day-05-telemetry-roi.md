# Day 5 — Telemetry, Cost Attribution & ROI

> **Artifact:** `observability/` — OTel collector, Prometheus job, Grafana dashboard
> **Done when:** a Grafana panel shows cost broken down by **model** and by **user**.

---

## ① Why it matters

Northwind approved $4,000/month for one quarter. In twelve weeks someone will ask whether to renew, and the answer will be decided by whatever evidence exists at that moment.

If your answer is "the team says it helps," the budget does not renew. Enthusiasm is not evidence, and the person deciding has heard enthusiasm about tools before.

If your answer is a dashboard showing $2,840 spent, 47 incidents triaged, $60 per incident, 31 engineer-hours saved at a loaded rate of $95/hr — that is a 1.6× return with the arithmetic visible — the conversation is short and it goes your way.

The catch is that you cannot produce that dashboard retroactively. The telemetry has to be running from the beginning, which is why this is Day 5 and not Week 4.

There is a second reason, and it is the one that pays off sooner: you cannot optimise what you are not measuring. The routing policy you wrote on Day 1 was based on a twenty-case benchmark. Real usage will contradict parts of it, and the dashboard is how you find out which parts.

---

## ② Concept brief

### Claude Code emits OpenTelemetry

Set a handful of environment variables and Claude Code exports metrics and logs over OTLP. [`anthropics/claude-code-monitoring-guide`](https://github.com/anthropics/claude-code-monitoring-guide) is a complete worked implementation — collector config, Prometheus scrape config, Grafana dashboard JSON, and the ROI methodology — and the labs below follow its shape.

```
Claude Code ──OTLP──▶ OTel Collector ──▶ Prometheus ──▶ Grafana
   (gRPC :4317)        (Prometheus          (TSDB)        (dashboards,
                        exporter :8889)                    alerts)
```

The architecture is deliberately boring and that is the point. It is the same pipeline Northwind already runs for its five services, so there is no new system to operate — the agent becomes one more thing emitting metrics into a stack the on-call team already knows.

### What to measure

Four families. Most teams instrument the first and stop, which is how you end up with a cost number and no way to defend it.

| Family | Metrics | The question it answers |
|---|---|---|
| **Cost** | Spend by model, by user, by team, by session | What are we paying, and for what? |
| **Tokens** | Input, output, cache read, cache write | Is our context engineering working? |
| **Activity** | Sessions, turns, tool calls, duration | Is anyone actually using this? |
| **Outcome** | Incidents triaged, diagnoses accepted, hours saved | Is it working? |

The fourth family is the one that makes the renewal case, and it is the only one Claude Code cannot emit for you. Cost is automatic. Value has to be instrumented deliberately, by you, against your own definition of a good outcome.

### The cache ratio is your efficiency metric

Day 3 built a caching strategy. This is where you find out whether it survived contact with real usage:

```promql
sum(rate(claude_code_cache_read_tokens_total[1h]))
/
sum(rate(claude_code_input_tokens_total[1h]))
```

Above 0.6 is healthy. A sudden drop usually means someone put something volatile into the stable prefix — a timestamp, a session ID, a dict that serialises in nondeterministic order. It is a cheap metric to alert on and it catches a whole class of expensive mistakes within an hour instead of at month end.

### An ROI formula you can defend

The weak version of this calculation assumes the agent replaces the entire incident. It does not, and claiming it does is how the number gets picked apart in the meeting.

```
Saved hours  = incidents_triaged × (baseline_diagnosis_min − agent_diagnosis_min) / 60
Saved value  = saved_hours × loaded_hourly_rate
ROI          = (saved_value − claude_spend) / claude_spend
```

Three things make this credible rather than aspirational:

**Use a measured baseline.** Northwind's 47-minute MTTD→diagnosis is in `SCENARIO.md` because somebody measured it. If you do not have a baseline, spend a week collecting one before you claim an improvement against it.

**Count only accepted diagnoses.** A diagnosis the on-call engineer ignored saved nothing. Instrument acceptance explicitly — a reaction emoji in the incident channel is enough, and it is honest.

**Use the loaded rate, and say so.** Salary plus benefits plus overhead. State the number you used. A reviewer who disagrees with your rate can substitute theirs and still follow the arithmetic, which is exactly what you want.

Be equally explicit about what the number excludes: interrupted-work cost, the quality difference between a rushed 3 AM diagnosis and a structured one, and the compounding value of postmortems that now actually get written. These are real and they are hard to quantify, so leave them out of the headline and mention them as upside. An understated number that survives scrutiny beats a generous one that does not.

---

## ③ Guided lab (90 min)

### Step 1 — Read the reference implementation

```bash
cd "$MC_REPOS/claude-code-monitoring-guide"
ls
cat claude_code_roi_full.md | head -100
cat otel-collector-config.yaml
cat prometheus.yml
```

Note how `sample-report-output.md` is structured — it is a useful template for the weekly report you will automate in Step 5.

### Step 2 — Stand up the pipeline

```bash
mkdir -p ~/northwind-aiops/observability && cd ~/northwind-aiops/observability
```

Copy the configs from [`lab-assets/`](lab-assets/): `otel-collector-config.yaml`, `prometheus-claude.yml`, `docker-compose.yml`.

If you already have the bootcamp's Prometheus running from Weeks 1–2, do not start a second one — add a scrape job to the existing config instead:

```yaml
# append to your existing prometheus.yml
  - job_name: 'claude-code'
    static_configs:
      - targets: ['otel-collector:8889']
```

Then bring up the collector:

```bash
docker compose up -d otel-collector
docker compose ps
```

### Step 3 — Point Claude Code at it

```bash
cat >> ~/.claude/settings.json <<'EOF'
{
  "env": {
    "CLAUDE_CODE_ENABLE_TELEMETRY": "1",
    "OTEL_METRICS_EXPORTER": "otlp",
    "OTEL_LOGS_EXPORTER": "otlp",
    "OTEL_EXPORTER_OTLP_PROTOCOL": "grpc",
    "OTEL_EXPORTER_OTLP_ENDPOINT": "http://localhost:4317",
    "OTEL_RESOURCE_ATTRIBUTES": "team=platform,env=dev"
  }
}
EOF
```

> Merge this into your existing `env` block rather than appending a second JSON object — the file must stay valid JSON.

`OTEL_RESOURCE_ATTRIBUTES` is how per-team attribution works. Set it per team in managed policy and every metric arrives pre-labelled, which saves you from reconstructing ownership later from usernames.

Generate some traffic and confirm it lands:

```bash
cd ~/northwind-aiops && claude
# run a few real tasks, then /exit

curl -s localhost:8889/metrics | grep claude_code | head -20
```

If that returns nothing, check the collector logs before changing anything else — the usual cause is the endpoint, the protocol, or a port the container cannot reach.

### Step 4 — Build the dashboard

Import `grafana/dashboards/working-dashboard.json` from the monitoring guide as a starting point, then build these six panels. The exact metric names depend on your Claude Code version — confirm against `curl localhost:8889/metrics` and adjust.

**1. Spend, month to date**
```promql
sum(increase(claude_code_cost_usd_total[30d]))
```

**2. Cost by model** — validates your Day 1 routing policy
```promql
sum by (model) (increase(claude_code_cost_usd_total[7d]))
```

**3. Cost by user** — finds both power users and runaway loops
```promql
topk(20, sum by (user) (increase(claude_code_cost_usd_total[7d])))
```

**4. Cache hit ratio** — validates your Day 3 context work
```promql
sum(rate(claude_code_cache_read_tokens_total[1h]))
/ sum(rate(claude_code_input_tokens_total[1h]))
```

**5. Adoption** — distinguishes "the team uses this" from "three people use this"
```promql
count(count by (user) (increase(claude_code_session_count_total[7d]) > 0))
```

**6. Cost per incident** — the headline number
```promql
sum(increase(claude_code_cost_usd_total[7d]))
/ sum(increase(northwind_incidents_triaged_total[7d]))
```

Panel 6 needs a metric only you can emit, which is Step 5.

### Step 5 — Instrument the outcome

This is the step that separates a cost dashboard from an ROI dashboard.

```python
# observability/outcomes.py
"""Emit AIOps outcome metrics. The denominator of every ROI calculation."""
from prometheus_client import Counter, Histogram, start_http_server

incidents_triaged = Counter(
    "northwind_incidents_triaged_total",
    "Incidents where an agent produced a diagnosis",
    ["service", "severity", "failure_class"],
)

diagnosis_accepted = Counter(
    "northwind_diagnosis_accepted_total",
    "Diagnoses the on-call engineer confirmed as correct",
    ["service", "failure_class"],
)

time_to_diagnosis = Histogram(
    "northwind_time_to_diagnosis_seconds",
    "Alert fired → diagnosis posted",
    ["severity", "source"],              # source: "agent" | "human"
    buckets=(30, 60, 120, 300, 600, 1800, 3600),
)

def record(service, severity, failure_class, seconds, accepted):
    incidents_triaged.labels(service, severity, failure_class).inc()
    time_to_diagnosis.labels(severity, "agent").observe(seconds)
    if accepted:
        diagnosis_accepted.labels(service, failure_class).inc()

if __name__ == "__main__":
    start_http_server(9108)
```

Labelling `time_to_diagnosis` by `source` is what makes the before/after comparison defensible. You are no longer comparing against a remembered baseline — you have both distributions in the same histogram, measured the same way.

Add a seventh panel:

```promql
# Acceptance rate — the honest quality metric
sum(rate(northwind_diagnosis_accepted_total[7d]))
/ sum(rate(northwind_incidents_triaged_total[7d]))
```

### Step 6 — Alert on cost anomalies

A runaway loop can burn a month's budget overnight. Catch it in an hour.

```yaml
# observability/alerts-claude.yml
groups:
  - name: claude-cost
    rules:
      - alert: ClaudeSpendBurnRateHigh
        expr: sum(rate(claude_code_cost_usd_total[1h])) * 24 * 30 > 6000
        for: 30m
        labels: { severity: warning }
        annotations:
          summary: "Claude spend on pace for ${{ $value | humanize }}/mo vs $4000 budget"

      - alert: ClaudeCacheHitRatioLow
        expr: |
          sum(rate(claude_code_cache_read_tokens_total[1h]))
          / sum(rate(claude_code_input_tokens_total[1h])) < 0.4
        for: 1h
        labels: { severity: warning }
        annotations:
          summary: "Cache hit ratio {{ $value | humanizePercentage }} — check for a volatile prefix"

      - alert: ClaudeSingleUserSpike
        expr: |
          topk(1, sum by (user) (increase(claude_code_cost_usd_total[1h]))) > 50
        for: 15m
        labels: { severity: critical }
        annotations:
          summary: "{{ $labels.user }} spent ${{ $value }} in one hour — possible runaway loop"
```

---

## ④ Enterprise hardening (45 min)

### Attribute to teams, not just users

Usernames do not survive reorgs and do not roll up into a budget conversation. Set `OTEL_RESOURCE_ATTRIBUTES` per team in managed policy:

```
team=payments,cost_center=CC-4471,env=production
```

Now chargeback is a Grafana query instead of a spreadsheet exercise, and when Payments asks why their number went up, the answer is already labelled.

### Automate the weekly report

The monitoring guide includes `report-generation-prompt.md` and `sample-report-output.md` precisely for this. Close the loop — use Claude to write the report about Claude:

```bash
# observability/weekly-report.sh
#!/usr/bin/env bash
set -euo pipefail

START=$(date -v-7d +%Y-%m-%dT%H:%M:%SZ 2>/dev/null || date -d '7 days ago' -Is)
END=$(date -Is)

q() { curl -sG localhost:9090/api/v1/query --data-urlencode "query=$1"; }

{
  echo "## Raw metrics $START → $END"
  echo "### Spend by model";  q 'sum by (model) (increase(claude_code_cost_usd_total[7d]))'
  echo "### Spend by team";   q 'sum by (team) (increase(claude_code_cost_usd_total[7d]))'
  echo "### Incidents";       q 'sum(increase(northwind_incidents_triaged_total[7d]))'
  echo "### Acceptance";      q 'sum(rate(northwind_diagnosis_accepted_total[7d])) / sum(rate(northwind_incidents_triaged_total[7d]))'
} > /tmp/claude-metrics.txt

claude -p "Using the metrics in /tmp/claude-metrics.txt, write this week's Claude
Code ROI report for the Northwind platform team. Follow the structure in
\$MC_REPOS/claude-code-monitoring-guide/sample-report-output.md.
State the loaded hourly rate you used. Call out anything anomalous.
Do not editorialise — if the data does not support a claim, say so." \
  > "reports/$(date +%Y-%m-%d)-roi.md"
```

Schedule it Monday morning. A report that arrives unprompted gets read; one that has to be requested does not.

### Retention and privacy

Telemetry includes usernames and session metadata. Two things to settle before this reaches 180 engineers:

- **Do not export prompt content.** Metrics and metadata are sufficient for every question above. Prompt bodies are a data-classification problem you do not need.
- **Set retention deliberately.** 90 days of raw metrics, downsampled aggregates beyond that, is a reasonable default. Document it.

And be transparent that it exists. Per-user cost metrics are a surveillance concern if they appear without warning. Frame it the way you frame any other platform metric — capacity planning and runaway-loop detection, not individual performance — and say so in writing before you turn it on.

### Close the loop to Day 1

In four weeks, revisit your routing policy against panel 2. You will likely find at least one workload where real traffic contradicts your twenty-case benchmark — a classifier that is slower than expected, or an escalation path triggering far more than the circuit breaker anticipated.

That revision is the point of the whole exercise. The policy was a hypothesis; the dashboard is the experiment.

---

## ⑤ Artifact & checkpoint

```bash
cd ~/northwind-aiops
git add observability/
git commit -m "feat(observability): OTel pipeline, cost attribution, ROI dashboard"
```

### Done when

- [ ] `curl localhost:8889/metrics | grep claude_code` returns metrics
- [ ] Grafana shows cost by **model** and by **user**
- [ ] The cache hit ratio panel reflects your Day 3 work
- [ ] At least one outcome metric is emitting
- [ ] Three cost alerts are loaded in Prometheus
- [ ] You can state cost per incident as a number

### Checkpoint questions

1. Why is cost-by-model the panel that validates your Day 1 routing policy, and what would a surprise there mean?
2. Your cache hit ratio drops from 0.72 to 0.18 overnight. What is the most likely cause and where do you look first?
3. Why count only *accepted* diagnoses in the ROI formula?
4. A single user spends $180 in an hour. What are the three plausible explanations and how do you distinguish them?
5. What does your ROI number deliberately exclude, and why is leaving it out the stronger choice?

---

## 📚 Going deeper

- [`anthropics/claude-code-monitoring-guide`](https://github.com/anthropics/claude-code-monitoring-guide) — the full reference implementation
- [`claude_code_roi_full.md`](https://github.com/anthropics/claude-code-monitoring-guide/blob/main/claude_code_roi_full.md) — complete methodology
- [`troubleshooting.md`](https://github.com/anthropics/claude-code-monitoring-guide/blob/main/troubleshooting.md) — when metrics do not appear
- [Claude Code monitoring documentation](https://docs.claude.com/en/docs/claude-code/monitoring-usage)
- [`session-report` plugin](https://github.com/anthropics/claude-plugins-official/tree/main/plugins/session-report)

---

<p align="center">
  <a href="day-04-security-sandboxing.md">⬅️ Day 4</a> | <strong>Day 5</strong> | <a href="README.md">Week 1 wrap-up ➡️</a>
</p>
