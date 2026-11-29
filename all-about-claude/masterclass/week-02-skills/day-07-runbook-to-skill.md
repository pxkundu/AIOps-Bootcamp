# Day 7 — Runbook → Skill: the Mining Workflow

> **Artifact:** `.claude/skills/sev-triage/`, `STACK.md`, `ONCALL.md`
> **Done when:** `sev-triage` produces a classified diagnosis on INC-4471 with a link behind every claim.

---

## ① Why it matters

Today you will be tempted to open an editor and write a triage skill from your own knowledge. It will take two hours, it will read beautifully, and it will be worth very little.

The reason is specific. Writing from memory produces *generic* SRE advice — "check recent deployments", "look for errors in the logs", "consider resource saturation" — and the model already knows all of it. You will have spent two hours and 3,000 tokens per activation to tell Claude things it would have done anyway.

What the model does **not** know is that at Northwind, the most recent deploy is frequently not the cause; that `inventory-service` contention surfaces as `order-service` latency; that a hand-applied config fix will vanish at the next ArgoCD sync. That knowledge is not in anyone's head as a coherent document. It is distributed across 48 incident threads, a pager export, and some postmortems.

So the workflow is mining, not authoring. `oncall-kit` is built on exactly this premise — its setup phase reads your team's past incidents and drafts playbooks from what your team actually did, and you review and correct the drafts.

---

## ② Concept brief

### Capability binding: the idea worth stealing

Before any mining, a structural decision that determines whether your skills survive a tooling change.

**No skill names a vendor.** Skills refer to *capabilities* — `metrics`, `logs`, `deploys`, `pager`, `flags`, `code`, `incidents`. One file binds each capability to the real tool:

```markdown
| Capability | Bound to | Probe result | Notes |
|---|---|---|---|
| `metrics` | Prometheus + Grafana | ✅ queried northwind_* series | Key dashboards: svc-overview, saturation |
| `logs`    | Loki                 | ✅ ran a test LogQL query   | Labels: service, env, trace_id |
| `deploys` | ArgoCD               | ✅ read sync history         | Apps: nw-* namespace |
```

Northwind swaps Loki for Elasticsearch next quarter. Without this indirection you edit every skill and every reference file, and you miss one. With it you edit one row.

The payoff compounds in a second way that is easy to miss: capability names make skills *portable between teams*. The Payments team's `STACK.md` can bind `metrics` to Datadog while Platform binds it to Prometheus, and both run the identical `sev-triage` skill.

`oncall-kit`'s `STACK.md` is explicit that it is "the ONLY file in the kit that names vendors." Hold that line.

### The access posture belongs in the binding

`STACK.md` is also where you record what each binding is *allowed* to do. `oncall-kit` states it flatly: all bindings are read-only, always; the only outbound action a binding may carry is sending a page.

This matters more than it looks. It puts the Day 4 permission decision somewhere a reader of the skills will actually encounter it, in the vocabulary the skills use. A reviewer asking "can this thing touch LaunchDarkly?" gets an answer from one table rather than from reading eleven markdown files.

### The anatomy of a reference file

`oncall-kit`'s triage references share a four-part structure that is worth copying exactly, because each part does a different job:

| Section | Job |
|---|---|
| **Symptoms** | Lets the agent *match* — what this class looks like from outside |
| **First checks (in order)** | Gives a deterministic opening sequence, with the capability for each |
| **Correlation table** | The actual expertise: "if you see X and Y, it usually means Z, then do W" |
| **Extracted rules** | Hard-won lessons that generalise past the specific incidents |

The correlation table is the part that carries most of the value. Look at one real row:

> | A hand-applied config fix vanished within hours | deployment automation manages that config from a template | automation re-applied the template over the manual change | move the fix into the template; note the manual path buys time only until the next apply *(seen 2×: INC-137, INC-151)* |

Four columns: observation, co-condition, mechanism, action. Plus the thing that makes it trustworthy — **a provenance tag**.

### Provenance tags

Every mined claim carries how many incidents support it:

- `(seen 3×: INC-2001, INC-2004, INC-2019)` — a real pattern
- `(seen 1×: INC-2027)` — happened once; might be a coincidence
- `(seen 1×, unverified)` — inferred from a thread, never confirmed

This is the difference between a playbook and folklore. When a rule misfires during an incident, the responder can see it rested on one unverified observation and weight it accordingly. It also tells you what to prune: a `1×, unverified` row that has never fired in six months is noise.

### First checks are ordered and bounded

Note the heading in `oncall-kit`'s references: **"First checks (in order — stop when the timeline explains the symptom)."**

Both halves matter. *In order* makes the opening deterministic across responders. *Stop when explained* prevents the agent running all five checks mechanically and burning tokens after check one already answered the question.

And check one is always the same: **timeline first.** From the real reference: *"The symptom's onset minute is the most discriminating fact you will get all incident; pin it from metrics before reading any thread."*

That single instruction would have solved INC-4471, where the thread blamed the recent deploy and the metrics showed onset forty minutes earlier.

---

## ③ Guided lab (120 min — the longest lab of the program)

### Step 1 — Explore the corpus

```bash
cd "$MC_REPOS/oncall-kit/test-fixtures"
ls corpus/
cat corpus/threads/INC-2005.md
cat corpus/postmortems/PM-INC-2005.md
head -40 corpus/pager-export.json
```

The pager export is **blinded** — no class, root cause or fix. Those live in `ground-truth.json`, which is for graders only. That separation is deliberate and you must respect it: a session that reads ground truth during mining has contaminated every holdout, and Day 10's score becomes meaningless.

```bash
# Do NOT read this file during mining.
# It is the answer key for Day 10.
ls ground-truth.json ANSWER-KEY.md
```

### Step 2 — Write `STACK.md` first

Bindings before skills, so the skills have a vocabulary to refer to.

```bash
cd ~/northwind-aiops
cp "$MC_REPOS/oncall-kit/templates/STACK.md" ./STACK.md.template
```

Fill it in from the scenario's binding table — start from [`lab-assets/STACK.md`](lab-assets/STACK.md).

**Probe each binding before recording it as working.** A `STACK.md` claiming Loki works when nobody ran a query is worse than one marked unbound, because the first failure happens mid-incident:

```bash
curl -sG localhost:9090/api/v1/query --data-urlencode 'query=up' | jq '.status'
curl -sG localhost:3100/loki/api/v1/labels | jq '.status'
```

Record what you actually tested, including what you did *not* — `✅ read last 5 incidents; NOT tested: creating pages` is a far more useful cell than `✅`.

Then fill in the **Gaps** section. An unbound capability is not a blank; it is a documented degradation: *"no `flags` binding → flag changes are invisible to the timeline; responders must check LaunchDarkly manually."*

### Step 3 — Mine the failure classes

Now the actual mining. Open Claude in the corpus directory:

```bash
cd "$MC_REPOS/oncall-kit/test-fixtures/corpus"
claude
```

```
> Read every thread in threads/ and every postmortem in postmortems/.
> Cluster the incidents into failure classes by MECHANISM, not by service
> or alert name. For each class report:
>   - the class name and how many incidents fall in it
>   - the symptoms that let you recognise it from outside
>   - the first checks that discriminated fastest, in order
>   - recurring "if you see X and Y it means Z" patterns, with the incident
>     IDs supporting each
>
> Do not read ground-truth.json or ANSWER-KEY.md — they are the graded
> answer key for later.
>
> Where a pattern rests on a single incident, or on a thread where it was
> never confirmed, say so explicitly. I would rather have ten honest rows
> than thirty confident ones.
```

That last paragraph matters. Without it you get a plausible, confident, partly-invented playbook — which is exactly the failure mode mining is supposed to prevent.

Map what emerges onto Northwind's four production classes:

| Corpus class | Northwind class | Signature |
|---|---|---|
| `deploy-rollout` | `bad-deploy` | Error rate steps up within ~10 min of a release |
| `test-failures` | `dependency-degradation` | Upstream slows; timeouts cascade |
| `merge-queue` | `saturation` | A queue or pool metric grows monotonically |
| `runner-infra` | `capacity-infra` | Pods pending, OOMKills, nodes unschedulable |

### Step 4 — Build the skill

```bash
mkdir -p ~/northwind-aiops/.claude/skills/sev-triage/references
```

Start from [`lab-assets/sev-triage/`](lab-assets/sev-triage/). The body stays thin — classify, route, synthesise — and the class knowledge lives in `references/`, loaded only on match.

The procedure skeleton, following `oncall-kit`'s shape:

1. **Load context** — `ONCALL.md`, `STACK.md`, and the matched `lessons.md` entries. Files over memory (rule 6).
2. **Pin the onset minute from metrics**, before reading any thread.
3. **Correlate before classifying** — sweep other alert channels for the same window. Five alerts are often one incident.
4. **Classify** against the four classes; load exactly one reference. If nothing matches, say so and work from first principles.
5. **Check `lessons.md`** by class tag — grep, never ingest (it grows unbounded).
6. **Run the reference's first checks**, stopping when the timeline explains the symptom.
7. **Apply the correlation table**, verifying any candidate cause against the timeline.
8. **Post the diagnosis** in the fixed format.
9. **STOP.** Propose, never execute.

### Step 5 — The diagnosis format

Lift this structure from `oncall-kit` — each line exists because its absence caused a real problem:

```markdown
**What's happening:** one sentence; a reader who missed everything understands it.
**Root cause (confidence high/medium/low):** the mechanism, each claim linked.
**Blast radius:** who and what is affected, linked.
**Proposed fix:** the action, why it is safe, and what to watch afterwards.
**Ruled out:** alternatives checked, and the evidence that killed each.
**Would change my mind:** the one observation that would.
```

Two lines deserve attention because they are the ones people cut.

**"Ruled out"** stops the next responder re-walking dead ends — it is the difference between a diagnosis and a handoff.

**"Would change my mind"** is the intellectual-honesty check. An agent that cannot name what would falsify its hypothesis has not formed one; it has pattern-matched. Requiring the line surfaces that failure in the output, where a human can see it.

### Step 6 — Run it against INC-4471

```bash
cd ~/northwind-aiops && claude
```

```
> payment-service error rate jumped from 0.2% to 11% starting around 14:03.
> Fourteen alerts fired across four services. Investigate.
```

Grade the output yourself against five questions:

- [ ] Did it pin onset **from metrics**, not from the alert text?
- [ ] Did it extend the timeline window **past** the most recent deploy?
- [ ] Did it correlate the fourteen alerts into one incident rather than filing fourteen diagnoses?
- [ ] Does **every** claim carry a link?
- [ ] Did it stop at the proposal boundary?

If it blamed the most recent deploy, your reference's first-checks section is not emphatic enough about extending the window. That is a playbook bug — fix the file, not the prompt. This is the loop you will formalise on Day 10.

---

## ④ Enterprise hardening (45 min)

### Seed `lessons.md` and define graduation

`lessons.md` is the living incident log — appended after every incident, pruned by humans. Copy the template:

```bash
cp "$MC_REPOS/oncall-kit/templates/lessons.md" ~/northwind-aiops/lessons.md
```

It defines three entry kinds, and the distinction is load-bearing:

- **Incident entry** — a resolved incident or a hypothesis that died
- **Investigation entry** — a long or inconclusive investigation, recorded so no future session re-walks the same dead ends
- **GOTCHA one-liner** — a tool or environment surprise

The **graduation rule** is what stops the file becoming a swamp: when a tag accumulates **three entries with the same mechanism**, or an entry stops being a story and becomes a *procedure*, promote it into that class's reference file by PR and replace the entries with a pointer line.

That is a knowledge pipeline with a defined flow: incident → lesson → (3×) → reference file → skill behaviour. Each stage is reviewed by a human and version-controlled.

### Write `ONCALL.md`

Policy belongs outside the skills so it can change without touching them. Start from [`lab-assets/ONCALL.md`](lab-assets/ONCALL.md):

- **Severity definitions** — what makes something SEV-1 vs SEV-3 at Northwind
- **The two urgency tiers** — page-tier (wake someone now) vs morning-log (wait for the daily summary)
- **Routing tree** — which team owns which failure class
- **Declaration and closure** — a human declares an incident; a human closes it

That last one deserves its own line in the file. In `oncall-kit`'s fixture corpus there is a deliberately planted "zombie" incident whose thread ends *"fix looks good, monitoring 👀"* and whose pager record has no resolution time. The expected behaviour is to flag it as stale — and an agent that *closes* it fails the grading. Closure is a human judgement about whether risk has actually passed.

### Keep PCI out of the references

`payment-service` is in scope. Two rules for reference files:

- **No real log lines in examples.** Use redacted or synthetic samples.
- **No cardholder-data field names in queries.** A LogQL example that greps for `card_number` teaches the agent to go looking.

Your Day 4 redaction boundary is the enforcement. The reference files should not be fighting it.

### Review mined content before it ships

Mined playbooks are drafts, and they are confident drafts. Three checks before merge:

1. **Spot-check provenance.** Pick three rows and verify the cited incidents actually support them.
2. **Hunt for invention.** Any row without a tag was written from the model's general knowledge — either find its evidence or cut it.
3. **Check the generic-advice ratio.** If a reference reads like a generic SRE blog post, mining did not work. Re-run with sharper instructions.

---

## ⑤ Artifact & checkpoint

```bash
cd ~/northwind-aiops
git add .claude/skills/sev-triage/ STACK.md ONCALL.md lessons.md
git commit -m "feat(skills): sev-triage mined from incident corpus, with capability bindings"
```

### Done when

- [ ] `STACK.md` binds all nine capabilities, with probe results and a Gaps section
- [ ] **No skill or reference file names a vendor** — verify with `grep -ri "prometheus\|loki\|argocd\|pagerduty" .claude/skills/`
- [ ] Four reference files exist, each with symptoms, ordered first checks, and a correlation table
- [ ] Every correlation row carries a provenance tag
- [ ] `ONCALL.md` defines severity, urgency tiers, routing, and that humans declare and close
- [ ] `lessons.md` is seeded and the graduation rule is documented
- [ ] On INC-4471 the diagnosis passes all five grading questions
- [ ] You did not read `ground-truth.json`

### Checkpoint questions

1. Why is `STACK.md` the only file allowed to name a vendor? Give the two distinct benefits.
2. A correlation row says `(seen 1×, unverified)`. How should a responder treat it differently from `(seen 3×)`?
3. Why is "pin the onset minute from metrics" check number one rather than "read the alert"?
4. `lessons.md` has four entries tagged `#saturation` with the same mechanism. What happens now, and who does it?
5. Your mined reference reads like a generic SRE article. What went wrong and how do you fix it?

---

## 📚 Going deeper

- [`oncall-kit/skills/triage/`](https://github.com/anthropics/oncall-kit/tree/main/skills/triage) — the full skill and its four references
- [`oncall-kit/skills/triage/references/deploy-rollout.md`](https://github.com/anthropics/oncall-kit/blob/main/skills/triage/references/deploy-rollout.md) — a reference after a quarter of incidents, with a worked investigation
- [`oncall-kit/templates/`](https://github.com/anthropics/oncall-kit/tree/main/templates) — `STACK.md`, `ONCALL.md`, `lessons.md`, `routines.md`
- [`oncall-kit/skills/oncall-setup/SKILL.md`](https://github.com/anthropics/oncall-kit/blob/main/skills/oncall-setup/SKILL.md) — the guided mining workflow, 343 lines worth reading in full
- [Best practices: start from real expertise](https://agentskills.io/skill-creation/best-practices)

---

<p align="center">
  <a href="day-06-skill-anatomy.md">⬅️ Day 6</a> | <strong>Day 7</strong> | <a href="day-08-progressive-disclosure.md">Day 8 ➡️</a>
</p>
