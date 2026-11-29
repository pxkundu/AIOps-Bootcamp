# Day 9 — Document Skills: Postmortems & Exec Reporting

> **Artifact:** `.claude/skills/nw-postmortem/` producing a real `.docx` and `.xlsx`
> **Done when:** a postmortem generates end-to-end from an incident record with no manual editing.

---

## ① Why it matters

Northwind completes **31% of its postmortems**. The target is 90%.

Nobody at Northwind thinks postmortems are a waste of time. They skip them because writing one takes four hours: reconstructing a timeline from Slack, chasing down who deployed what, formatting a document to match the template the VP expects, and filing action items in Jira. By the time the incident is resolved, the engineer who lived through it is exhausted and three days behind on their actual work.

Look at the consequence in the scenario numbers: 38% of Northwind's incidents are repeats. Those two statistics are the same statistic. Lessons that are never written down cannot be found by the next person, so the organisation re-learns them at full price.

This is a near-perfect agent task — structured input, a known output format, and a human who only needs to review and correct rather than author. And it is where Week 2's work finally leaves the terminal and lands in front of people who do not use Claude.

---

## ② Concept brief

### The document skills are production code

`anthropics/skills` ships the skills Claude uses to produce real Office documents. These are not demos:

| Skill | What it does | Notable contents |
|---|---|---|
| [`docx`](https://github.com/anthropics/skills/tree/main/skills/docx) | Word documents | Tracked changes (`accept_changes.py`), comments (`comment.py`), OOXML schema validation |
| [`xlsx`](https://github.com/anthropics/skills/tree/main/skills/xlsx) | Spreadsheets | Formula recalculation (`recalc.py`), schema validators |
| [`pptx`](https://github.com/anthropics/skills/tree/main/skills/pptx) | Presentations | Chart, slide and theme helpers |
| [`pdf`](https://github.com/anthropics/skills/tree/main/skills/pdf) | PDFs | Form filling, field extraction, bounding-box validation |

Look at what `docx` actually bundles: the full ISO-IEC 29500-4 OOXML schema set, Microsoft's `wml-*` extension schemas, and validators under `scripts/office/validators/`. That is there because generating valid OOXML by hand is genuinely hard and failures are silent — a malformed document opens with a repair prompt in Word, which is exactly the thing you do not want happening in front of a VP.

**The lesson generalises beyond documents:** when a well-maintained skill exists for a hard, deterministic problem, compose with it. Do not reimplement OOXML generation inside your postmortem skill.

### Composing skills

Your `nw-postmortem` skill owns the *content* decisions — what goes in a Northwind postmortem, how the timeline is built, what makes an action item acceptable. It delegates the *format* mechanics to `docx`.

```
nw-postmortem/              ← content: structure, timeline, 5-whys, action items
├── SKILL.md
├── assets/
│   └── postmortem-template.md
└── scripts/
    └── build_timeline.py   ← deterministic: merge evidence into a timeline

      ↓ delegates rendering to

docx/                       ← format: valid OOXML, comments, tracked changes
```

This is the coherent-unit principle from the best-practices guide. A skill that covered both Northwind's postmortem conventions *and* OOXML generation is trying to do two jobs, and would be harder to activate precisely and harder to maintain.

### Blameless means structurally blameless

A blameless postmortem is not one that avoids names. It is one whose structure makes systemic causes easier to write than individual ones.

The difference shows up in the template. Ask "what did Dan do wrong?" and you get blame. Ask these and you get systems:

- What made this failure mode *possible*?
- What made it *hard to detect*?
- What made it *hard to diagnose*?
- What would have made it *impossible*?

Encode that in the skill and blamelessness stops depending on the author's mood at 11 PM.

### The output format must be exact

From `skill-creator`'s writing patterns — when a skill produces a document, specify the structure verbatim:

```markdown
## Report structure
ALWAYS use this exact template:
# [Title]
## Executive summary
## Key findings
## Recommendations
```

Imperative, explicit, no room for improvisation. For a document that goes to a VP every time, consistency *is* the feature.

### Where the data comes from

The postmortem skill does not re-investigate. It reads what already exists:

| Section | Source |
|---|---|
| Timeline | `deploys`, `flags`, `metrics` bindings + the incident record |
| Root cause | The `sev-triage` diagnosis |
| Blast radius | `metrics` — affected request percentage, duration |
| Detection gap | `pager` — alert time vs. metric onset time |
| Action items | Human decisions captured in the incident thread |
| Prior art | `lessons.md`, grepped by class tag |

That last row is the one with compounding value. A postmortem that says *"this is the third saturation incident on `inventory-service` this quarter (INC-4402, INC-4455, this one)"* changes the conversation from "fix this bug" to "fix this class," and it costs one grep.

---

## ③ Guided lab (90 min)

### Step 1 — Read the real document skills

```bash
cd "$MC_REPOS/skills/skills"
cat docx/SKILL.md | head -70
ls docx/scripts/
ls docx/scripts/office/validators/
cat xlsx/SKILL.md | head -40
```

Note how `docx/SKILL.md` describes *when* to use each script rather than restating OOXML. The schemas are reference material the agent never loads unless validation fails — progressive disclosure at the resource level.

### Step 2 — Install them

```bash
claude plugin marketplace add anthropics/skills
```

Or copy the ones you need directly:

```bash
cd ~/northwind-aiops
cp -r "$MC_REPOS/skills/skills/docx" .claude/skills/
cp -r "$MC_REPOS/skills/skills/xlsx" .claude/skills/
```

Verify:

```bash
claude
> Create a one-page Word document titled "Test" with a heading and a two-row table.
```

If this fails, resolve it before continuing — the rest of the lab builds on it. Check `docx/SKILL.md`'s `compatibility` field for system dependencies.

### Step 3 — Build the postmortem skill

```bash
mkdir -p ~/northwind-aiops/.claude/skills/nw-postmortem/{assets,scripts}
```

Start from [`lab-assets/nw-postmortem/`](lab-assets/nw-postmortem/). The frontmatter, pushy per Day 6:

```yaml
---
name: nw-postmortem
description: >
  Write a blameless postmortem for a resolved Northwind incident: reconstruct
  the timeline from deploy, flag and metric evidence, perform root-cause
  analysis, identify detection and diagnosis gaps, and produce a Word document
  plus a tracking spreadsheet of action items. Use when an incident is resolved
  and needs writing up, when someone says "we should do a postmortem", "write
  this up", "incident review", or "retro" for an outage, or when asked to
  summarise what happened in an incident for a wider audience.
metadata:
  owner: platform-engineering
  version: "1.0"
---
```

The body's procedure:

1. **Gather** the incident record, the `sev-triage` diagnosis, and the metric window.
2. **Build the timeline** with `scripts/build_timeline.py` — merge deploys, flags, alerts and human actions into one ordered table. Do not assemble this by hand; ordering errors are the most common postmortem defect.
3. **Check prior art** — grep `lessons.md` by class tag. If this is the Nth of a class, say so with the IDs.
4. **Compute the detection gap** — metric onset to alert fire to human acknowledgement. Each interval has a different owner and a different fix.
5. **Root cause via five whys**, stopping at a systemic cause, never at a person.
6. **Write action items** — each with an owner, a due date, and a type (prevent / detect / mitigate).
7. **Render** the document with `docx` and the tracker with `xlsx`.
8. **STOP.** A human reviews and signs off before it is published. (Rule 1.)

The template in `assets/postmortem-template.md`:

```markdown
# Postmortem: {{INCIDENT_ID}} — {{TITLE}}

**Severity:** {{SEV}} · **Duration:** {{DURATION}} · **Author:** {{AUTHOR}}
**Status:** DRAFT — pending human review

## Executive summary
Three sentences, written for someone who was not involved: what broke, who
was affected, and what we are changing. No jargon, no metric names.

## Impact
| Dimension | Value |
|---|---|
| Users affected | {{USERS}} ({{PCT}}% of traffic) |
| Duration | {{START}} → {{END}} ({{MINUTES}} min) |
| Services | {{SERVICES}} |
| Revenue impact | {{REVENUE}} |

## Timeline
| Time (UTC) | Event | Source |
|---|---|---|
{{TIMELINE_ROWS}}

## Root cause
{{MECHANISM}} — each claim linked to its evidence.

### Five whys
1. Why did {{SYMPTOM}}? → {{W1}}
2. Why did {{W1}}? → {{W2}}
3. Why did {{W2}}? → {{W3}}
4. Why did {{W3}}? → {{W4}}
5. Why did {{W4}}? → {{W5}}

Stop at a systemic cause. If an answer names a person, the question was wrong —
ask what made the mistake possible instead.

## What made this possible
- **Possible:** {{WHAT_ALLOWED_IT}}
- **Hard to detect:** {{DETECTION_GAP}} (metric onset {{T_ONSET}} → alert
  {{T_ALERT}} → ack {{T_ACK}})
- **Hard to diagnose:** {{DIAGNOSIS_GAP}}
- **Would have prevented it:** {{PREVENTION}}

## Prior art
{{PRIOR_INCIDENTS}} — from `lessons.md`. If this is the Nth of its class, the
action items should address the class, not this instance.

## What went well
Genuinely. Fast rollback, good comms, a runbook that worked — name it, so it
survives the next reorg.

## Action items
| # | Action | Type | Owner | Due | Ticket |
|---|---|---|---|---|---|
{{ACTION_ROWS}}

Types: **prevent** (stops recurrence) · **detect** (finds it faster) ·
**mitigate** (reduces blast radius). A postmortem with only "prevent" items is
usually optimistic about prevention.

## Lessons
The reusable rule, phrased so it is useful to someone who was not here.
Appended to `lessons.md` with tag #{{CLASS}}.
```

### Step 4 — The timeline script

Timeline assembly is deterministic. Give it to a script.

```python
#!/usr/bin/env python3
"""Merge incident evidence into one ordered timeline.

Reads newline-delimited JSON events from stdin or files and emits a markdown
table. Each event: {"ts": ISO8601, "event": str, "source": str}

    build_timeline.py deploys.jsonl flags.jsonl alerts.jsonl --onset 2026-11-28T14:03:00Z
"""
import argparse, json, sys
from datetime import datetime


def parse(ts: str) -> datetime:
    return datetime.fromisoformat(ts.replace("Z", "+00:00"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--onset", help="metric onset timestamp; marks the T0 row")
    ap.add_argument("--window-before", type=int, default=120,
                    help="minutes before onset to include (default 120 -- the "
                         "INC-4471 cause was 40 min before the obvious one)")
    args = ap.parse_args()

    events = []
    streams = [open(f) for f in args.files] or [sys.stdin]
    for stream in streams:
        for line in stream:
            if line.strip():
                events.append(json.loads(line))

    if not events:
        print("No events. Check the bindings in STACK.md and the query window.")
        return 1

    events.sort(key=lambda e: parse(e["ts"]))

    onset = parse(args.onset) if args.onset else None
    if onset:
        lo = onset.timestamp() - args.window_before * 60
        events = [e for e in events if parse(e["ts"]).timestamp() >= lo]

    print("| Time (UTC) | Δ to onset | Event | Source |")
    print("|---|---|---|---|")
    for e in events:
        t = parse(e["ts"])
        delta = ""
        if onset:
            mins = (t - onset).total_seconds() / 60
            delta = "**T0**" if abs(mins) < 0.5 else f"{mins:+.0f} min"
        print(f"| {t:%Y-%m-%d %H:%M:%S} | {delta} | {e['event']} | {e.get('source','')} |")

    if onset:
        print(f"\n_Window: {args.window_before} min before onset. "
              f"Widen it if nothing here explains the symptom — the cause is "
              f"often older than the most recent change._")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

The `--window-before` default of 120 minutes is not arbitrary. INC-4471's cause shipped forty minutes before the deploy everyone blamed, and a thirty-minute default would have hidden it.

### Step 5 — Generate a real postmortem

```bash
cd ~/northwind-aiops && claude
```

```
> INC-4471 is resolved. payment-service error rate went from 0.2% to 11%
> starting 14:03 on 2026-11-28, recovered at 14:52 after we reverted the
> connection-pool config. Fourteen alerts fired across four services.
> Write it up.
```

Note that the prompt never says "postmortem" — that is the Day 6 triggering test, applied for real.

Check the output against five criteria:

- [ ] Executive summary is readable by someone non-technical
- [ ] Timeline extends **past** the obvious deploy to the real cause
- [ ] Detection gap is computed, not asserted
- [ ] Five whys terminates at a systemic cause, naming no individual
- [ ] Action items have owners, dates and a mix of prevent/detect/mitigate

### Step 6 — The action-item tracker

```
> Also produce an xlsx tracking all open action items from the last five
> postmortems: incident, action, type, owner, due date, status. Conditional
> formatting to flag anything overdue.
```

This is where the exec-reporting value lands. The spreadsheet answers *"are we actually doing the things we said we would?"* — which is, in most organisations, the question postmortems are worst at.

---

## ④ Enterprise hardening (45 min)

### Redaction applies to documents too

A postmortem about `payment-service` is a PCI-scope document. It will be emailed, attached to tickets and shared with vendors.

- Run the Day 4 redaction over every evidence excerpt *before* it enters the document
- Never paste raw log lines — use clustered output from `cluster_logs.py`
- Mark classification in the footer: `Internal — PCI-scope incident`

A document is a worse place for a leak than a context window, because it persists and gets forwarded.

### Keep it DRAFT until a human signs off

The skill produces a draft. The status line says `DRAFT — pending human review` and the skill must not remove it.

This is rule 1 again in document form, and it is not pedantry. A postmortem is an organisational artifact that attributes cause. An agent-generated attribution published without review is how you get a blameless process that quietly blames the wrong team.

### Wire it into the lifecycle

The highest-leverage integration is the dullest: generate the draft automatically when an incident is marked resolved, assign it to the IC, and give them 48 hours to review rather than four hours to write.

That inverts the economics. Northwind's 31% completion rate is a *cost* problem, and reviewing a draft costs forty minutes instead of four hours.

### Close the loop to `lessons.md`

Every published postmortem appends an entry tagged with its failure class. After three entries sharing a mechanism, the graduation rule promotes it into a reference file by PR.

So the full cycle is:

```
incident → triage (Day 7) → postmortem (Day 9) → lessons.md
   → (3× same mechanism) → reference file → better triage
```

The system gets better at the classes it sees most. That is the compounding return that justifies the whole week, and it only works if postmortems actually get written — which is why 31% was never a documentation problem.

---

## ⑤ Artifact & checkpoint

```bash
cd ~/northwind-aiops
git add .claude/skills/nw-postmortem/ .claude/skills/docx/ .claude/skills/xlsx/
git commit -m "feat(skills): postmortem generation composing docx and xlsx"
```

### Done when

- [ ] `docx` and `xlsx` are installed and produce valid files
- [ ] `nw-postmortem` triggers without the word "postmortem" in the prompt
- [ ] A complete postmortem generates from one prompt, no manual editing
- [ ] The timeline extends past the obvious change to the real cause
- [ ] The detection gap is computed from timestamps
- [ ] Five whys ends at a systemic cause and names no individual
- [ ] The document is marked DRAFT
- [ ] An action-item tracker spreadsheet generates
- [ ] Redaction runs over every evidence excerpt

### Checkpoint questions

1. Why compose with the `docx` skill rather than generating a `.docx` yourself?
2. What makes a postmortem structurally blameless, as opposed to politely blameless?
3. Why is the detection gap split into onset→alert and alert→ack?
4. Why default the timeline window to 120 minutes before onset?
5. Northwind's completion rate is 31%. Why is that a cost problem rather than a discipline problem, and what does that imply about where to integrate?

---

## 📚 Going deeper

- [`skills/docx/`](https://github.com/anthropics/skills/tree/main/skills/docx) — tracked changes, comments, OOXML validation
- [`skills/xlsx/`](https://github.com/anthropics/skills/tree/main/skills/xlsx) — formula recalculation and validators
- [`skills/pdf/`](https://github.com/anthropics/skills/tree/main/skills/pdf) — form filling and field extraction
- [`knowledge-work-plugins/engineering/skills/incident-response/`](https://github.com/anthropics/knowledge-work-plugins/tree/main/engineering/skills/incident-response) — a four-phase incident workflow ending in a postmortem
- [`oncall-kit/skills/handoff/SKILL.md`](https://github.com/anthropics/oncall-kit/blob/main/skills/handoff/SKILL.md) — the weekly handoff, a close cousin of this skill

---

<p align="center">
  <a href="day-08-progressive-disclosure.md">⬅️ Day 8</a> | <strong>Day 9</strong> | <a href="day-10-skill-evals.md">Day 10 ➡️</a>
</p>
