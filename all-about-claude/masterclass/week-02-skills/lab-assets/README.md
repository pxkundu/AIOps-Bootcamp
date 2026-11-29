# Week 2 Lab Assets

Working reference implementations for the Week 2 labs. These are **starting
points to adapt**, not files to copy blindly — a skill pack that encodes
someone else's incidents is exactly the failure mode Day 7 warns about.

Read them, then mine your own corpus and replace the content.

---

## Contents

| File | Day | What it is |
|---|---|---|
| [`trigger-queries.json`](trigger-queries.json) | 6 | 16 trigger-eval queries, 8 positive and 8 near-miss negatives |
| [`STACK.md`](STACK.md) | 7 | Capability bindings for Northwind's ten connections, with probe results and gaps |
| [`ONCALL.md`](ONCALL.md) | 7 | Severity policy, urgency tiers, routing tree, declaration and closure rules |
| [`lessons.md`](lessons.md) | 7 | Seeded incident log with all three entry formats and the graduation rule |
| [`sev-triage/SKILL.md`](sev-triage/SKILL.md) | 7–8 | The triage skill — ~140 lines, thin body, routes to one reference |
| [`sev-triage/references/bad-deploy.md`](sev-triage/references/bad-deploy.md) | 7–8 | The deep reference: symptoms, ordered checks, 8-row correlation table, extracted rules |
| [`sev-triage/references/saturation.md`](sev-triage/references/saturation.md) | 7–8 | Medium-shape reference |
| [`sev-triage/references/dependency-degradation.md`](sev-triage/references/dependency-degradation.md) | 7–8 | Medium-shape reference |
| [`sev-triage/references/capacity-infra.md`](sev-triage/references/capacity-infra.md) | 7–8 | Medium-shape reference |
| [`sev-triage/scripts/cluster_logs.py`](sev-triage/scripts/cluster_logs.py) | 8 | Collapses thousands of log lines into ~10 patterns. Standard library only |
| [`sev-triage/scripts/build_timeline.py`](sev-triage/scripts/build_timeline.py) | 8–9 | Merges change events into one ordered timeline |
| [`nw-postmortem/SKILL.md`](nw-postmortem/SKILL.md) | 9 | Postmortem skill — owns content, delegates rendering to `docx`/`xlsx` |
| [`nw-postmortem/assets/postmortem-template.md`](nw-postmortem/assets/postmortem-template.md) | 9 | The exact document structure |

---

## Install

```bash
cd ~/northwind-aiops
MC="$MC_REPOS/../AIOps-Bootcamp/all-about-claude/masterclass/week-02-skills/lab-assets"

mkdir -p .claude/skills
cp -r "$MC/sev-triage"    .claude/skills/
cp -r "$MC/nw-postmortem" .claude/skills/
cp "$MC/STACK.md" "$MC/ONCALL.md" "$MC/lessons.md" .

chmod +x .claude/skills/*/scripts/*.py
```

Verify the scripts run before relying on them in an incident:

```bash
python3 .claude/skills/sev-triage/scripts/cluster_logs.py --help
python3 .claude/skills/sev-triage/scripts/build_timeline.py --help
```

---

## Checks these assets should pass

**No vendor names leak into skills.** `STACK.md` is the only file allowed to
name a tool:

```bash
grep -ri "prometheus\|loki\|argocd\|pagerduty\|launchdarkly\|grafana\|tempo" \
  .claude/skills/ && echo "✗ vendor leak" || echo "✓ clean"
```

**Bodies stay under the 500-line guidance:**

```bash
wc -l .claude/skills/*/SKILL.md .claude/skills/*/references/*.md
```

**Every correlation row carries provenance.** Rows without a `(seen N×)` tag
were written from general knowledge rather than mined from evidence — find the
incident that justifies them or cut them:

```bash
grep -c "seen " .claude/skills/sev-triage/references/*.md
```

**Trigger queries are valid JSON:**

```bash
python3 -m json.tool .claude/skills/sev-triage/evals/trigger-queries.json > /dev/null \
  && echo "✓ valid"
```

---

## What to replace, in priority order

1. **Every incident ID.** `INC-44xx` and `INC-45xx` are fictional. Yours come
   from your pager export.
2. **Every correlation table row.** These encode the Northwind fixture
   universe. A row that did not come from your incidents is folklore in your
   environment, however true it is in general.
3. **`STACK.md` bindings.** Probe each one and record what you actually tested,
   including what you did not.
4. **`ONCALL.md` severity and routing.** Your definitions, your teams, your
   escalation policy.
5. **`lessons.md`.** Delete the seed entries once you have three of your own.

The parts worth keeping as-is: the **structure** of the reference files
(symptoms → ordered first checks → correlation table → extracted rules), the
**diagnosis output format**, the **graduation rule**, and the **access posture**
section of `STACK.md`.

---

## Provenance

These assets adapt patterns from:

- [`anthropics/oncall-kit`](https://github.com/anthropics/oncall-kit) — the
  triage skill shape, capability binding via `STACK.md`, the `lessons.md`
  entry formats and graduation rule, and the diagnosis output format
- [`anthropics/skills`](https://github.com/anthropics/skills) — the Agent
  Skills format, `skill-creator`'s writing guidance, and the `docx`/`xlsx`
  skills composed with on Day 9
- [agentskills.io](https://agentskills.io/specification) — the specification
  and progressive-disclosure budgets

Both repositories are Apache-2.0. Read the originals; they contain detail this
course compresses.

---

<p align="center">
  <a href="../README.md">⬅️ Week 2</a> | <strong>Lab Assets</strong> | <a href="../day-06-skill-anatomy.md">Day 6 ➡️</a>
</p>
