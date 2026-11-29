---
name: nw-postmortem
description: >
  Write a blameless postmortem for a resolved Northwind incident: reconstruct
  the timeline from deploy, flag and metric evidence, perform root-cause
  analysis, compute the detection and diagnosis gaps, and produce a Word
  document plus a spreadsheet tracking action items. Use when an incident is
  resolved and needs writing up, when someone says "we should do a postmortem",
  "write this up", "incident review", "retro", or "what happened with X" about
  a past outage, or when asked to summarise an incident for a wider or
  non-technical audience — even if they never say the word postmortem.
license: Apache-2.0
metadata:
  owner: platform-engineering
  version: "1.0"
---

# Northwind Postmortem

Standing rules in `CLAUDE.md` apply — especially **rule 1** (propose, don't
act) and **rule 4** (every claim carries a link).

This skill owns the *content* of a Northwind postmortem. It delegates document
rendering to the `docx` and `xlsx` skills — do not generate OOXML directly.

## Do not re-investigate

The investigation already happened. This skill reads what exists: the incident
record, the `sev-triage` diagnosis, the metric window, and `lessons.md`.

If the diagnosis is missing or thin, say so and stop. A postmortem built on a
guess is worse than no postmortem, because it gets filed and believed.

## Procedure

### 1. Gather

- The incident record from `incidents`
- The `sev-triage` diagnosis as posted
- The metric window from `metrics` — onset, peak, recovery
- Change events from `deploys`, `flags` and `code` for the window

### 2. Build the timeline with the script

Run `scripts/build_timeline.py` with `--onset` set to the **metric** onset, not
the alert time. Do not assemble the timeline by hand; ordering errors are the
most common postmortem defect and the script cannot make them.

Default window is 120 minutes before onset. Widen it if nothing in range
explains the symptom.

### 3. Check prior art

Grep `lessons.md` for this incident's class tag. If this is the Nth of a class,
say so explicitly with the incident IDs.

This single line changes the conversation from "fix this bug" to "fix this
class," and it is the cheapest high-value thing in the document.

### 4. Compute the detection gap

Three timestamps, two intervals, and they have different owners:

| Interval | What it measures | Who fixes it |
|---|---|---|
| metric onset → alert fired | Alerting coverage | Whoever owns the alert rules |
| alert fired → human acknowledged | Routing and paging | On-call process |

Compute these from timestamps. Never assert them.

If detection was human rather than automated, the gap is the whole window and
an alert-rule proposal belongs in the action items — paste-ready, with this
incident as provenance.

### 5. Root cause via five whys

Stop at a **systemic** cause.

If any answer names a person, the question was wrong. Re-ask it as "what made
that mistake possible?" The four questions that reliably produce systemic
answers:

- What made this failure mode possible?
- What made it hard to detect?
- What made it hard to diagnose?
- What would have made it impossible?

### 6. Write action items

Each needs an owner, a due date, and a type:

- **prevent** — stops recurrence
- **detect** — finds it faster next time
- **mitigate** — reduces blast radius when it recurs

A postmortem with only *prevent* items is usually optimistic about prevention.
Most classes need at least one *detect* item, and if detection was human, that
is not optional.

### 7. Render

Use `assets/postmortem-template.md` as the exact structure. Render the document
via the `docx` skill and the action-item tracker via `xlsx`.

Run the PCI redaction over every evidence excerpt before it enters the
document. A document persists and gets forwarded — it is a worse place for a
leak than a context window.

### 8. STOP

The document is marked `DRAFT — pending human review` and **you do not remove
that line**. A human reviews and signs off before publication.

A postmortem attributes cause. An agent-generated attribution published without
review is how a blameless process quietly blames the wrong team.

## Afterwards

Append the lesson to `lessons.md` with the class tag, in the incident-entry
format. If three entries now share a mechanism, propose the graduation into
that class's reference file as a PR.

## Scripts

- `scripts/build_timeline.py` — merge change events into one ordered timeline
