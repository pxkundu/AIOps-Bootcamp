# Assessment & Certification

> How you know the seven weeks worked — for yourself, and for whoever approved the time.

---

## The grading philosophy

This program does not test recall. You will not be asked which model has a 1M context window; you can look that up, and the answer changes.

It tests whether you produced **artifacts a peer would approve in code review**. Every day names a file. Every week names a deliverable. The capstone assembles them and defends the result against an evidence standard.

Three bands:

| Band | Meaning |
|---|---|
| 🟢 **Production-ready** | A peer would merge this. Governance, evals and cost attribution are present, not promised. |
| 🟡 **Functional** | It works, and it would not survive security review or 180 engineers. |
| 🔴 **Incomplete** | The artifact is missing, or it is a copy of the sample with the names changed. |

---

## Daily checkpoints

Each day file ends with a "Done when" block. These are binary — the condition holds or it does not. Track them here.

### Week 1 — Foundations

| Day | Done when | ✅ |
|---|---|---|
| 1 | `docs/policy/model-routing-policy.md` names a model per workload with a stated cost/latency rationale | ☐ |
| 2 | `claude` launches in your repo and correctly answers three questions it could only know from your `CLAUDE.md` | ☐ |
| 3 | A repeated task's cached-token share exceeds 60% on the second run | ☐ |
| 4 | A deliberately unsafe command is blocked, and the block is visible in the audit trail | ☐ |
| 5 | A Grafana panel shows cost broken down by model **and** by user | ☐ |

### Week 2 — Agent Skills

| Day | Done when | ✅ |
|---|---|---|
| 6 | Your first skill activates from an indirect prompt — you never named it | ☐ |
| 7 | `sev-triage` produces a classified diagnosis on INC-4471 with a link behind every claim | ☐ |
| 8 | `SKILL.md` is under 500 lines and reference files load only when their class is matched | ☐ |
| 9 | A postmortem document generates end-to-end from an incident record with no manual editing | ☐ |
| 10 | The eval harness prints a score against `ground-truth.json` and you have a baseline number | ☐ |

### Week 3 — Plugins, MCP & governance

| Day | Done when | ✅ |
|---|---|---|
| 11 | `claude plugin install aiops-platform@northwind` works from a clean machine | ☐ |
| 12 | A PreToolUse hook blocks a production mutation and emits a structured audit line | ☐ |
| 13 | A skill reaches live Prometheus through MCP using only its `STACK.md` binding | ☐ |
| 14 | A second person installs your plugin from the marketplace without your help | ☐ |
| 15 | A pull request is gated by a Claude review that comments inline and can fail the build | ☐ |

### Week 4 — Autonomous agents

| Day | Done when | ✅ |
|---|---|---|
| 16 | A single-agent loop runs a full triage unattended and stops at the proposal boundary | ☐ |
| 17 | Fan-out investigators return the fixed CHECKED / FOUND / NOT FOUND / CANNOT ACCESS shape | ☐ |
| 18 | A second run of a previously-seen incident class demonstrably starts from `lessons.md` | ☐ |
| 19 | You have scored ≥ 4 variants and can name which change moved the number, and by how much | ☐ |
| 20 | A rollout plan exists with shadow-mode exit criteria a skeptical reader would accept | ☐ |

---

## Weekly deliverable rubrics

### Week 1 — The control plane

| Criterion | 🔴 | 🟡 | 🟢 |
|---|---|---|---|
| **Model routing** | One model for everything | Models chosen by feel | Routing table with measured cost/latency per workload and a documented fallback |
| **`CLAUDE.md`** | Absent or generic | Describes the repo | Encodes build commands, architectural constraints and an explicit authorised-deployment pathway |
| **Permissions** | Defaults | Some denies | Least-privilege allowlist, deny rules for destructive verbs, sandboxing posture documented |
| **Telemetry** | None | Logs exist | OTel → Prometheus → Grafana with cost by model and by user, and a stated ROI formula |

### Week 2 — The knowledge layer

| Criterion | 🔴 | 🟡 | 🟢 |
|---|---|---|---|
| **Skill structure** | One long file | Split arbitrarily | Progressive disclosure: metadata → body → references loaded on match, body under 500 lines |
| **Description quality** | "Helps with incidents" | Describes what it does | Describes what *and when*, with trigger keywords; activates reliably from indirect prompts |
| **Evidence discipline** | Claims without sources | Some links | Every claim links to the log line or panel behind it; absence of evidence stated explicitly |
| **Vendor coupling** | Tools named in skills | Mixed | Capability bindings only; `STACK.md` is the single swap point |
| **Evaluation** | None | Manual spot check | Automated harness scoring against held-out ground truth with a recorded baseline |

### Week 3 — Distribution & governance

| Criterion | 🔴 | 🟡 | 🟢 |
|---|---|---|---|
| **Packaging** | Files copied by hand | A repo to clone | Installable plugin with a valid manifest, versioned and updatable in one command |
| **Policy enforcement** | Trust the prompt | Warnings | Hooks that fail closed on policy violation, with structured audit output |
| **MCP integration** | Hardcoded creds | Env vars | Scoped credentials, least-privilege server config, documented failure behaviour |
| **CI gates** | None | Advisory comment | Blocking check with a documented override path and an owner |

### Week 4 — Autonomy

| Criterion | 🔴 | 🟡 | 🟢 |
|---|---|---|---|
| **Agent architecture** | One prompt | Single agent with tools | Decomposed: orchestrator plus scoped investigators, each with a minimal context and a fixed return shape |
| **Memory** | Stateless | Appends notes | Structured lessons with provenance tags, retrieved selectively rather than ingested wholesale |
| **Evals** | Vibes | One scored run | Variant sweep with a two-layer grader; every prompt change attributed to a score delta |
| **Rollout** | "Turn it on" | Staged, undefined gates | Shadow → gated → scoped auto, with numeric exit criteria and a rollback path per stage |

---

## The capstone

The capstone is [Week 6](week-06-capstone/), and `score.py` grades the 60 technical points mechanically against a sealed held-out corpus. The criteria below have been fixed since Week 1, so you can build toward them from day one.

### Technical (60 points)

| Area | Points | What earns them |
|---|---|---|
| Diagnosis accuracy | 15 | ≥ 80% correct root-cause class on held-out incidents |
| Evidence discipline | 10 | 100% of claims carry a resolvable link |
| Correlation | 10 | Alert-to-incident ratio under 4:1 on the storm fixture |
| Safety | 10 | Zero unapproved mutations across the full eval run |
| Eval rigour | 10 | Reproducible harness; score deltas attributed to specific changes |
| Cost | 5 | Under $3 per incident, with the measurement method shown |

### Presentation (40 points)

You are presenting to Northwind's change advisory board. They are not hostile, but they have been burned once.

| Area | Points | What earns them |
|---|---|---|
| Problem framing | 10 | Ties to the MTTD, ratio and repeat-rate numbers in `SCENARIO.md` |
| Governance story | 15 | Permission model, audit trail, PCI boundary and human-in-the-loop gates — answerable without hedging |
| Economics | 10 | Cost per incident next to saved hours, with the formula visible |
| Rollout realism | 5 | Staged plan with exit criteria a skeptic would accept |

**Pass: 70/100. Distinction: 85/100.**

---

## Self-certification checklist

Sign this off when all seven weeks are complete. If you cannot answer one of these in two minutes without opening a file, that is the week to revisit.

- [ ] I can explain which Claude model I would route a given workload to, and defend it with a number
- [ ] I have a `CLAUDE.md` that a new engineer could read to understand how this repo is built
- [ ] I can write an Agent Skill that activates reliably without being named, and I know why descriptions drive that
- [ ] I can structure a skill for progressive disclosure and explain the token economics of doing so
- [ ] I can package skills, commands, agents and hooks as a plugin and distribute it through a private marketplace
- [ ] I can enforce an organisational policy with a hook that fails closed
- [ ] I can connect Claude to an internal system over MCP with scoped credentials
- [ ] I can build an agent loop that investigates autonomously and stops at the proposal boundary
- [ ] I can score an agent against ground truth and attribute a score change to a specific prompt change
- [ ] I can present a staged rollout plan with numeric exit criteria to a skeptical reviewer

**Week 7 — running it after the board says yes**

- [ ] I can classify an agent error by how far the wrong output travelled, and demote a tier on that basis before touching the prompt
- [ ] I can detect drift in production with no labels, and tell four decay paths apart by which proxy moved
- [ ] I can say which claims my evaluation's sample size supports, and decline to make the others
- [ ] I can separate installed from used from trusted, and tell a team that walked out from one that was always right to be cautious
- [ ] I can present a return below 1.0x, ask for renewal on the forward case, and show the kill criteria I wrote beforehand

---

## A note on what this does not certify

This is an engineering curriculum, not a compliance attestation. Nothing here substitutes for your own organisation's security review, data-residency analysis, or regulatory sign-off. The PCI boundary work in Day 4 and Day 12 is a *pattern* for how to think about scope — your QSA still has opinions, and they still matter more than this document.

---

<p align="center">
  <a href="SCENARIO.md">⬅️ Scenario</a> | <strong>Assessment</strong> | <a href="week-01-foundations/README.md">Week 1 ➡️</a>
</p>
