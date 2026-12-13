# Week 2 — Agent Skills: Your Runbooks Become Code

> **Theme:** A skill is a markdown file that teaches Claude to do one job the way *your* team does it. This is the highest-leverage week in the program.

> **Interactive week page:** **[Open Week 2 in your browser →](https://pxkundu.github.io/AIOps-Bootcamp/all-about-claude/masterclass/week-02-skills/)** — day-by-day index, lab-asset tour and a progress tracker.
> No server needed offline either: open [`index.html`](index.html) from this folder.

---

## Why this week exists

Week 1 built the control plane: routing, permissions, telemetry. None of it makes Claude any *better* at diagnosing a Northwind incident. It just makes it safe and measurable to try.

This week is where the capability actually arrives, and it arrives from an unexpected direction. You will not fine-tune anything, and you will barely write any code. You will write **markdown files that encode what your team already knows** — and then you will prove they work by scoring them against incidents whose answers you have.

The reframe that makes this click: Northwind's 47-minute diagnosis time is not a model problem. A competent SRE diagnoses INC-4471 in six minutes because they know that `payment-service` timeouts are usually upstream, that config-map changes land silently, and that the deploy feed lies about onset time. None of that is in any model's training data. It is in three people's heads and a Confluence page nobody has opened since March.

A skill is where that knowledge goes so an agent can use it at 3 AM.

---

## 🎯 Learning objectives

By Friday you will be able to:

1. **Write a skill that activates reliably** — and explain why the `description` field carries the entire burden of triggering
2. **Mine skills from incident history** rather than writing them from scratch, with provenance tags on every claim
3. **Bind capabilities, not vendors** — so swapping Datadog for Grafana never touches a skill
4. **Structure for progressive disclosure** — under 500 lines, with references that load only when matched
5. **Generate real documents** — postmortems and exec reports, using Anthropic's production `docx`/`xlsx`/`pdf` skills
6. **Score a skill against ground truth** with a two-layer eval: does it trigger, and is it right?

---

## 📅 The week

| Day | Topic | Core question | Artifact |
|---|---|---|---|
| 6 | [Skill anatomy & the Agent Skills spec](day-06-skill-anatomy.md) | What is a skill, and why does it activate? | First working `SKILL.md` + trigger evals |
| 7 | [Runbook → skill: the mining workflow](day-07-runbook-to-skill.md) | Where does the knowledge come from? | `sev-triage` + `STACK.md` + `ONCALL.md` |
| 8 | [Progressive disclosure, references & scripts](day-08-progressive-disclosure.md) | How do you keep it cheap as it grows? | Refactored multi-file skill pack |
| 9 | [Document skills: postmortems & reporting](day-09-document-skills.md) | How does the output leave the terminal? | Auto-generated postmortem + XLSX |
| 10 | [Evaluating skills against ground truth](day-10-skill-evals.md) | How do you know it works? | Eval harness + scored baseline |

---

## 🧭 Anchor repositories

| Repo | What you use it for |
|---|---|
| [`anthropics/skills`](https://github.com/anthropics/skills) | The spec, the template, `skill-creator`, and 19 production skills including `docx`, `pdf`, `pptx`, `xlsx` |
| [`anthropics/oncall-kit`](https://github.com/anthropics/oncall-kit) | The triage skill pattern, capability binding via `STACK.md`, the 48-incident corpus with an answer key, and the replay grading rubric |
| [`knowledge-work-plugins`](https://github.com/anthropics/knowledge-work-plugins) | `engineering/skills/incident-response/` — a different take on the same problem, worth contrasting |
| [agentskills.io](https://agentskills.io/specification) | The canonical spec, plus guides on descriptions, evaluation and scripts |

---

## 🔑 The five ideas this week turns on

### 1. The description carries the entire burden of triggering

At startup an agent loads only each skill's `name` and `description` — about 100 tokens apiece. That text is the *only* thing deciding whether your skill gets used. A perfect 400-line skill body with a vague description is dead weight.

The documented failure mode is **undertriggering**: agents tend not to reach for skills that would have helped. The counter-measure is to be deliberately pushy — list the contexts explicitly, including ones where the user never names the domain.

### 2. Add what the agent lacks; omit what it knows

Do not explain what a PDF is, what p99 means, or how HTTP works. Every token competes for attention with everything else in the window.

The test for each line: *would the agent get this wrong without this instruction?* If no, cut it.

### 3. Mine knowledge, do not invent it

A skill synthesised from your team's actual incidents will outperform one synthesised from a generic SRE article, because it captures *your* schemas, *your* failure modes, *your* recovery procedures.

This is why Day 7 mines the corpus instead of writing prose, and why every mined claim carries a provenance tag like `(seen 2×, unverified)`.

### 4. Bind capabilities, not vendors

No skill names a tool. Skills refer to `metrics`, `logs`, `deploys`, `pager`. One file — `STACK.md` — binds each capability to Northwind's real tool. Swap Datadog for Grafana and **no skill changes**.

This is the single best structural idea in `oncall-kit` and it is worth stealing wholesale.

### 5. A skill you have not scored is a skill you are guessing about

Day 10 is not optional polish. Two layers matter: a **trigger eval** (does it activate on the right prompts and stay quiet on near-misses?) and an **output eval** (is the diagnosis right?). The second must always run **with-skill versus baseline** — if the agent does just as well without your skill, your skill is costing tokens for nothing.

---

## ✅ Week 2 deliverable

A **working skill pack** in `~/northwind-aiops/.claude/skills/`:

- [ ] `sev-triage/SKILL.md` — under 500 lines, activates from indirect prompts
- [ ] `sev-triage/references/` — four failure classes, loaded only on match
- [ ] `STACK.md` — capability bindings for Northwind's nine tools
- [ ] `ONCALL.md` — severity policy and routing tree
- [ ] `lessons.md` — seeded from the corpus, with the graduation rule documented
- [ ] `postmortem/` — a document skill producing a real file
- [ ] `evals/` — trigger queries, a scoring harness, and a recorded baseline score

Graded against the Week 2 rubric in [`ASSESSMENT.md`](../ASSESSMENT.md#week-2--the-knowledge-layer).

---

## ⚠️ The failure mode to avoid this week

Writing a beautiful skill from your own head.

It will feel productive. It will read well. And it will encode generic SRE advice the model already knows, because you wrote it from memory rather than from evidence. The giveaway is a skill full of sentences like "check the logs for errors" and "consider recent deployments."

The corpus exists so you do not have to do this. Mine first, write second, and make every claim point at an incident that justifies it.

---

<p align="center">
  <a href="../week-01-foundations/day-05-telemetry-roi.md">⬅️ Week 1 Day 5</a> | <strong>Week 2</strong> | <a href="day-06-skill-anatomy.md">Day 6 ➡️</a>
</p>
