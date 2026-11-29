# STACK.md — capability → connection map

<!-- This is the ONLY file in the pack that names vendors. Skills refer to
     capabilities; this file binds them. Regenerate when connections change.

     Probe before you record. A binding marked ✅ that nobody tested is worse
     than one marked unbound, because the first failure happens mid-incident. -->

Generated: 2026-11-29 · Channel: `#northwind-oncall` · Probed by: platform-engineering

| Capability | Bound to | Probe result | Notes |
|---|---|---|---|
| `metrics` | Prometheus 2.54 (`localhost:9090`) + Grafana (`:3000`) | ✅ queried `up`, `northwind_*`, `http_request_duration_seconds` | Dashboards: `svc-overview`, `saturation`, `claude-ops` |
| `logs` | Loki 3.x (`localhost:3100`) | ✅ ran a LogQL query over 24h | Labels: `service`, `env`, `trace_id`. **PCI redaction applies to `payment-service`** |
| `traces` | Tempo (`localhost:3200`) | ✅ retrieved a trace by ID | Sampled at 10%; tail sampling on errors |
| `deploys` | ArgoCD (`argocd.northwind.internal`) | ✅ read sync history and app state; **NOT tested: triggering syncs (not permitted)** | Apps in the `nw-*` namespace |
| `code` | GitHub (`northwind/platform`) | ✅ read CODEOWNERS, recent PRs, commit diffs | Read-only token. Config lives in `deploy/overlays/` — **a separate change feed from code** |
| `flags` | LaunchDarkly | ✅ read flag states and change history; **NOT tested: writes (none permitted)** | Flag changes are timeline events. Ramp-downs are proposed as plans and executed by humans |
| `pager` | PagerDuty | ✅ read last 5 incidents; **NOT tested: creating pages** | Service `northwind-platform`; escalation policy `platform-primary` |
| `incidents` | Threads in `#northwind-oncall`, opened with a `🔴 INC:` prefix | ✅ can read; post requires human approval | A human opens and closes. Claude never closes (see `ONCALL.md`) |
| `alert-channels` | `#northwind-alerts` (automated), `#northwind-oncall` (human) | ✅ member of both | `#northwind-alerts` is automated-only — no chatter, safe to sweep for correlation |
| `chat` | Slack | ✅ read channel history | Posting is gated on human approval (`CLAUDE.md` rule 1) |

## Gaps

- **No binding for the CDN (Fastly).** Edge-layer incidents are invisible to
  the timeline; responders must check the Fastly dashboard manually. Degrades
  `bad-deploy` triage when the change was an edge config push.
- **Traces sampled at 10%.** For low-volume endpoints a trace may simply not
  exist. Absence of a trace is **not** evidence of absence of a request —
  state this explicitly rather than concluding from it (`CLAUDE.md` rule 8).
- **No binding for the database's own metrics** beyond what the exporter
  publishes. Lock-wait and replication-lag investigations require a human with
  psql access. This is the most-felt gap in `saturation` triage.

## Access posture

**All bindings are read-only, always.** This pack does not hold write
credentials to monitored systems.

The only outbound actions permitted are: sending a page via `pager`, and
posting to `chat` — both gated on explicit human approval in-channel per
`CLAUDE.md` rule 1.

The `flags` binding is read-only like all others. Ramp-downs are proposed as
plans that a human executes. There is no "it's just a flag" exception.

**PCI boundary:** `payment-service` logs pass through the redaction hook
(`.claude/hooks/redact-pci.py`) before entering context. The hook fails closed
— if redaction cannot run, the query is denied rather than passed through. See
Week 1 Day 4.

## Changing a binding

1. Probe the new connection and record what you actually tested
2. Update the row, including what you did **not** test
3. Update **Gaps** if the new binding closes or opens one
4. Open a PR — `STACK.md` is in CODEOWNERS for `@northwind/platform-team`

**No skill file changes.** If swapping a vendor requires editing a skill, the
skill is naming a vendor and that is the bug to fix:

```bash
grep -ri "prometheus\|loki\|argocd\|pagerduty\|launchdarkly\|grafana\|tempo" \
  .claude/skills/ && echo "✗ vendor leak into skills" || echo "✓ clean"
```
