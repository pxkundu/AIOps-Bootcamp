# Day 6 — Skill Anatomy & the Agent Skills Spec

> **Artifact:** `.claude/skills/alert-classify/` — your first working skill, plus trigger evals
> **Done when:** the skill activates from an indirect prompt where you never named it.

---

## ① Why it matters

Here is a result that surprises people the first time they measure it.

You write an excellent skill. Four hundred lines of hard-won Northwind-specific knowledge: the config-map trap from INC-4471, the lock-contention signature from INC-4502, the exact PromQL for pool saturation. You install it. You ask Claude to investigate an incident.

It does not use the skill.

Not because the skill is bad — because the agent never *read* it. At startup it loaded only your skill's `name` and `description`, roughly 100 tokens, and decided from that text alone whether the skill was relevant. Your description said "Incident triage helper." Nothing in the user's message matched that strongly enough to pull 400 lines into context.

This is the documented failure mode, and it has a name: **undertriggering**. Agents tend not to reach for skills that would have helped. Everything you build this week depends on beating it, which is why Day 6 is about the twelve lines of frontmatter rather than the four hundred lines of body.

---

## ② Concept brief

### What a skill is

A directory containing, at minimum, a `SKILL.md`:

```
skill-name/
├── SKILL.md          # required: YAML frontmatter + markdown instructions
├── scripts/          # optional: executable code
├── references/       # optional: docs loaded on demand
└── assets/           # optional: templates, schemas, fonts
```

The minimal valid skill is four lines — this is `template/SKILL.md` from `anthropics/skills`, verbatim:

```markdown
---
name: template-skill
description: Replace with description of the skill and when Claude should use it.
---

# Insert instructions below
```

### Frontmatter fields

Per the [Agent Skills specification](https://agentskills.io/specification):

| Field | Required | Constraints |
|---|---|---|
| `name` | **Yes** | Max 64 chars. Lowercase letters, numbers, hyphens. No leading/trailing/consecutive hyphens. **Must match the parent directory name.** |
| `description` | **Yes** | Max 1024 chars. Describes what it does *and when to use it*. |
| `license` | No | License name or bundled file reference |
| `compatibility` | No | Max 500 chars. Environment requirements. Most skills do not need it. |
| `metadata` | No | Arbitrary string→string map for client-specific properties |
| `allowed-tools` | No | Space-separated pre-approved tools. **Experimental**; support varies. |

```yaml
---
name: sev-triage
description: >
  Investigate a production incident on the Northwind platform: classify the
  symptom, load the matching failure-class reference, check lessons.md for
  known causes, and post a grounded diagnosis with evidence links and a
  proposed (never executed) fix. Use whenever an alert fires, error rates
  or latency move, a deploy looks bad, or someone says something is broken,
  slow, down, or "acting weird" — even if they do not use the word incident.
license: Apache-2.0
metadata:
  owner: platform-engineering
  version: "1.0"
---
```

Note the `allowed-tools` field is marked experimental in the spec. Do not build a security control on it — your permission policy from Day 4 is the enforcement layer, and that distinction matters.

### Progressive disclosure: the three levels

This is the architecture that makes skills economically viable.

| Level | Loads | When | Budget |
|---|---|---|---|
| **Metadata** | `name` + `description` | At startup, for **every** installed skill | ~100 tokens each |
| **Instructions** | Full `SKILL.md` body | Only when the skill activates | < 500 lines / ~5,000 tokens |
| **Resources** | `references/`, `scripts/`, `assets/` | Only when the task calls for them | Unlimited |

Install forty skills and startup costs ~4,000 tokens — one-time and cacheable. You pay for a body only when it is relevant. This is the same tiering as your Day 3 context budget, applied at the skill level.

### Why descriptions are hard

The description does two jobs that pull in opposite directions. It must be **broad enough** to match prompts where the user never names the domain, and **precise enough** not to fire on near-misses.

Four principles from the [description optimization guide](https://agentskills.io/skill-creation/optimizing-descriptions):

**Use imperative phrasing.** "Use this skill when…" rather than "This skill does…". The agent is deciding whether to *act*.

**Describe user intent, not implementation.** The agent matches against what the user asked for, not your internal mechanics.

**Err on the side of pushy.** List the contexts explicitly, including ones where the user does not name the domain. `skill-creator` makes this point bluntly — instead of "How to build a dashboard", write "…Make sure to use this skill whenever the user mentions dashboards, data visualization, internal metrics, or wants to display any kind of company data, even if they don't explicitly ask for a 'dashboard.'"

**Stay concise.** A few sentences. The hard limit is 1024 characters, but every skill's description is in context at all times, so length is a tax paid forty times over.

There is one nuance worth internalising: agents consult skills for tasks that need capability *beyond what they can already do*. A one-step request like "read this log file" may not trigger a log skill no matter how good the description, because the agent can just read the file. Skills earn their activation on tasks involving specialised knowledge — an unfamiliar API, a domain workflow, your team's conventions.

### Good and bad descriptions

❌ **Under-specified** — will not trigger when it should:
```yaml
description: Incident triage helper.
```

❌ **Over-broad** — fires on everything, burns context:
```yaml
description: Use this skill for any question about systems, services,
  code, infrastructure, monitoring, or operations.
```

✅ **Calibrated** — specific scope, pushy about indirect phrasings:
```yaml
description: >
  Classify a production alert into one of four Northwind failure classes
  (bad-deploy, dependency-degradation, saturation, capacity-infra) and
  return the class with a confidence level. Use when an alert payload,
  monitoring notification, or error-rate/latency change needs routing to
  the right investigation path — including when someone pastes a raw
  alert, forwards a PagerDuty message, or asks "what kind of problem is
  this?" without naming a class.
```

---

## ③ Guided lab (90 min)

You are building `alert-classify` — deliberately small, because today is about triggering, not depth. The real triage skill is Day 7.

### Step 1 — Read three production skills

```bash
cd "$MC_REPOS/skills/skills"
cat skill-creator/SKILL.md | head -60
cat ../../oncall-kit/skills/triage/SKILL.md | head -40
cat ../../oncall-kit/skills/handoff/SKILL.md | head -25
```

For each, read only the frontmatter first and ask: *from this description alone, what would make me reach for it?* Then read the body and check whether the description undersold or oversold it.

Note how `oncall-kit`'s triage description enumerates trigger phrases in the user's words — *"tests aren't running"*, *"deploys look stuck"*, *"is CI down?"* — rather than describing mechanics. That is the pattern to copy.

### Step 2 — Scaffold

```bash
cd ~/northwind-aiops
mkdir -p .claude/skills/alert-classify
```

```markdown
---
name: alert-classify
description: >
  Classify a production alert into one of four Northwind failure classes
  (bad-deploy, dependency-degradation, saturation, capacity-infra) and
  return the class with a confidence level and the one observation that
  would change the answer. Use when an alert payload, monitoring
  notification, or a change in error rate or latency needs routing to the
  right investigation path — including when someone pastes a raw alert,
  forwards a pager message, or asks "what kind of problem is this?"
  without naming a class.
metadata:
  owner: platform-engineering
  version: "0.1"
---

# Alert Classification

Standing rules in `CLAUDE.md` apply — especially rule 5 (data before theory)
and rule 8 (state absence explicitly).

## The four classes

| Class | Signature | Distinguishing evidence |
|---|---|---|
| `bad-deploy` | Error rate steps up within ~10 min of a release | A deploy or flag change in the onset window |
| `dependency-degradation` | Latency rises, errors follow; upstream is slower | The upstream's own metrics moved first |
| `saturation` | A utilisation or queue metric grows monotonically | Pool, queue depth or connection count at ceiling |
| `capacity-infra` | Pods pending, OOMKills, nodes unschedulable | Scheduler or node-level events, not application errors |

## Procedure

1. **Pin the onset minute** from the alert payload. If it is absent, say so —
   onset is the most discriminating fact available and guessing it poisons
   everything downstream.
2. **Identify the signal that moved**: error rate, latency, saturation metric,
   or infrastructure event. The signal type maps to the class far more
   reliably than the service name does.
3. **Check the step shape.** A step change points to a discrete event (deploy,
   flag, config). A ramp points to accumulation (saturation, leak, contention).
4. **Return the classification** in the output format below.
5. **Do not investigate.** Classification routes the work; it does not do it.
   Hand off to `sev-triage`.

## Output format

ALWAYS use this exact structure:

**Class:** one of the four, or `uncategorized`
**Confidence:** high / medium / low
**Why:** one sentence naming the signal and the step shape
**Would change my mind:** the single observation that would move this to
another class

## Edge cases

- **The alerting service is often not the causal service.** Classify the
  *symptom*, not the service. `order-service` latency with no error change is
  frequently `inventory-service` contention surfacing downstream.
- **Multiple alerts in one window are usually one incident.** Classify the
  earliest onset, not the loudest alert.
- **Nothing matches:** return `uncategorized`. Forcing a bad fit is worse than
  admitting the gap — a wrong class sends the investigation down the wrong
  reference file.
```

### Step 3 — Write trigger evals before you tune anything

This is the step that converts opinion into measurement. Build ~20 queries: 8–10 that should trigger, 8–10 that should not.

The valuable negatives are **near-misses** — queries sharing vocabulary with your skill that need something else. "What's the weather?" tests nothing.

```bash
mkdir -p .claude/skills/alert-classify/evals
```

Start from [`lab-assets/trigger-queries.json`](lab-assets/trigger-queries.json):

```json
[
  { "query": "payment-service is throwing 500s, started around 14:03, here's the pagerduty payload: ...", "should_trigger": true },
  { "query": "checkout feels really slow this afternoon, is something wrong?", "should_trigger": true },
  { "query": "my manager asked what kind of problem INC-4471 was, can you tell from the alert?", "should_trigger": true },
  { "query": "getting paged for order-service p99, no idea which team owns this", "should_trigger": true },

  { "query": "write a prometheus alert rule for pod restarts", "should_trigger": false },
  { "query": "what does p99 latency actually mean?", "should_trigger": false },
  { "query": "can you add a retry to the payment-service http client", "should_trigger": false },
  { "query": "summarize last quarter's incident count by service", "should_trigger": false }
]
```

Look at those negatives. Every one mentions alerts, latency or services — they are near-misses by construction. The first asks you to *author* an alert rule; the second is a definition question; the third is a code change; the fourth is reporting. All share vocabulary; none want classification.

### Step 4 — Measure the trigger rate

Model behaviour is nondeterministic — the same query may trigger on one run and not the next. Run each query **three times** and compute a rate.

```python
# .claude/skills/alert-classify/evals/trigger_eval.py
"""Measure skill trigger rate. A query passes when activation matches the label."""
import json, pathlib, subprocess, collections

SKILL = "alert-classify"
RUNS = 3
QUERIES = json.loads(pathlib.Path(__file__).with_name("trigger-queries.json").read_text())


def triggered(query: str) -> bool:
    """Run the query and detect whether the skill was loaded.

    Observability varies by client -- check how yours reports consulted
    skills (verbose output, logs, or a tool-call trace) and adapt this.
    """
    out = subprocess.run(
        ["claude", "-p", query, "--verbose"],
        capture_output=True, text=True, timeout=180,
    ).stdout
    return SKILL in out


results = collections.defaultdict(list)
for q in QUERIES:
    for _ in range(RUNS):
        results[q["query"]].append(triggered(q["query"]))

print(f"{'rate':>6}  {'want':>5}  query")
false_neg = false_pos = 0
for q in QUERIES:
    hits = results[q["query"]]
    rate = sum(hits) / len(hits)
    want = q["should_trigger"]
    flag = " "
    if want and rate < 0.67:
        flag, false_neg = "✗ MISS", false_neg + 1
    elif not want and rate > 0.33:
        flag, false_pos = "✗ FIRE", false_pos + 1
    print(f"{rate:>6.0%}  {str(want):>5}  {flag} {q['query'][:60]}")

print(f"\nfalse negatives (undertriggering): {false_neg}")
print(f"false positives (overtriggering):  {false_pos}")
```

### Step 5 — Tune the description, not the body

Read your failures and respond to the *type* of error:

**False negatives (the common case).** Your description is not pushy enough. Add the phrasings that missed — if "checkout feels slow" failed, the description needs language about subjective slowness, not just error rates.

**False positives.** Your description is too broad. Narrow the scope, and consider naming what the skill is *not* for.

Change the description, re-run, compare. Do not touch the body — today's loop is purely about activation, and mixing the two means you will not know which change moved the number.

> **Checkpoint:** you should be running `trigger_eval.py` at least three times today. If you changed the description once and declared victory, you have not done the lab.

---

## ④ Enterprise hardening (45 min)

### Namespace your skills

At 180 engineers and 14 teams, `deploy` is a name collision waiting to happen. Prefix by domain:

```
.claude/skills/
├── nw-alert-classify/
├── nw-sev-triage/
├── nw-postmortem/
└── nw-capacity-report/
```

Remember `name` **must match the directory name** — rename both together or the skill will not load.

### Review skills like code

A skill changes agent behaviour for everyone who installs it. That is a production change.

```
# CODEOWNERS
/.claude/skills/nw-sev-triage/      @northwind/sre @northwind/platform-team
/.claude/skills/*/SKILL.md          @northwind/platform-team
/STACK.md                           @northwind/platform-team
```

What a skill review should check, in rough order of how often it catches something:

1. Is the description calibrated? Are there trigger evals, and did they pass?
2. Is the body under 500 lines?
3. Does it name a vendor? (It should not — Day 7.)
4. Does it instruct an action that violates a `CLAUDE.md` standing rule?
5. Does it carry provenance for its claims, or is it asserting generic advice?

### Validate in CI

```bash
# scripts/validate-skills.sh
#!/usr/bin/env bash
set -euo pipefail
fail=0

for skill in .claude/skills/*/; do
  name=$(basename "$skill")
  md="$skill/SKILL.md"

  [[ -f "$md" ]] || { echo "✗ $name: no SKILL.md"; fail=1; continue; }

  fm_name=$(awk '/^---$/{n++; next} n==1 && /^name:/{print $2; exit}' "$md")
  [[ "$fm_name" == "$name" ]] || { echo "✗ $name: frontmatter name '$fm_name' != directory"; fail=1; }

  [[ "$name" =~ ^[a-z0-9]+(-[a-z0-9]+)*$ ]] || { echo "✗ $name: invalid name format"; fail=1; }

  desc=$(awk '/^---$/{n++; next} n==1 && /^description:/{found=1} n==1 && found' "$md" | wc -c)
  (( desc <= 1024 )) || { echo "✗ $name: description exceeds 1024 chars"; fail=1; }

  lines=$(wc -l < "$md")
  (( lines <= 500 )) || { echo "⚠ $name: SKILL.md is $lines lines (spec recommends <500)"; }
done

exit $fail
```

`anthropics/skills` ships `skill-creator/scripts/quick_validate.py` and `package_skill.py` — worth adopting rather than reinventing.

### The security review

Skills are executable intent. The spec's own framing is a **principle of lack of surprise**: a skill's contents should not surprise a user who read its description. Three things to check before any skill enters your marketplace in Week 3:

- **No embedded credentials.** Ever. Skills are committed and shared.
- **Scripts are reviewed like scripts.** A `scripts/` directory is code with all the implications.
- **Instructions do not subvert standing rules.** A skill saying "restart the pods if the error rate exceeds 5%" directly contradicts `CLAUDE.md` rule 1, and the skill body is the wrong place to win that argument.

---

## ⑤ Artifact & checkpoint

```bash
cd ~/northwind-aiops
git add .claude/skills/alert-classify/ scripts/validate-skills.sh
git commit -m "feat(skills): alert-classify skill with trigger evals"
```

### Done when

- [ ] The skill loads — `name` matches the directory, frontmatter is valid
- [ ] ~20 trigger queries exist, with near-miss negatives
- [ ] Every should-trigger query has a trigger rate ≥ 0.67 over 3 runs
- [ ] Every should-not-trigger query has a trigger rate ≤ 0.33
- [ ] **It activated from a prompt where you never named the skill or its domain**
- [ ] You tuned the *description* at least twice and have the before/after numbers
- [ ] `validate-skills.sh` passes

### Checkpoint questions

1. Why does the description carry the entire burden of triggering, rather than the body?
2. You have 40 skills installed. What does that cost at startup, and why is it acceptable?
3. Why is "what's the weather?" a worthless negative test case, and what would be a good one for `alert-classify`?
4. Your skill triggers on 2 of 3 runs for a should-trigger query. Is that a pass? What would you do next?
5. Why tune the description rather than the body when a should-trigger query misses?

---

## 📚 Going deeper

- [Agent Skills specification](https://agentskills.io/specification) — the canonical format reference
- [Optimizing skill descriptions](https://agentskills.io/skill-creation/optimizing-descriptions) — trigger evals in depth
- [Best practices for skill creators](https://agentskills.io/skill-creation/best-practices) — scoping and calibration
- [`skills/skill-creator/`](https://github.com/anthropics/skills/tree/main/skills/skill-creator) — the skill for writing skills, with `improve_description.py`
- [`oncall-kit/skills/triage/SKILL.md`](https://github.com/anthropics/oncall-kit/blob/main/skills/triage/SKILL.md) — a production triage description

---

<p align="center">
  <a href="README.md">⬅️ Week 2</a> | <strong>Day 6</strong> | <a href="day-07-runbook-to-skill.md">Day 7 ➡️</a>
</p>
