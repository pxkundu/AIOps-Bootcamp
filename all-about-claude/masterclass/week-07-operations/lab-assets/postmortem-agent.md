# Agent Incident Postmortem — `<INC-xxxx>`

> **Template.** Day 31. Replace every `<...>`. The reference answers for
> INC-5082 are in `fixtures/the-incident.json`; `python3 incident.py --blast`
> will fill most of section 2 for you, which is the point of having kept the
> ledger.
>
> This is a normal blameless postmortem with three sections a human-only one
> does not need. They are marked **[agent]**.

**Author:** `<you>` · **Date:** `<date>` · **Severity:** `<AGENT-SEV-n>`
**Tier at time of failure:** `<shadow | gated | auto>` · **Tier now:** `<...>`

---

## 0. The one-paragraph version

`<What it said, what was true, what happened as a result, and what tier it is
running at while you read this.>`

Write this last and put it first. Most people read only this.

---

## 1. What happened

| | |
|---|---|
| Symptom | `<the alert a human would have seen>` |
| Agent's diagnosis | `<service>` / `<class>` at `<confidence>` |
| Actual cause | `<service>` — `<the change or condition>` |
| Established by | `<who, when, how — usually not the agent>` |
| Customer impact | `<minutes, users, revenue if you have it>` |

### Timeline

```
<HH:MM>  alert fires
<HH:MM>  agent returns a diagnosis in <N>s
<HH:MM>  <actor>: <action>   [<change record or NO CHANGE RECORD>]
<HH:MM>  <how it actually got resolved>
```

---

## 2. Blast radius

Not the severity of the outage — the distance the wrong output travelled.

- Engineers pulled in: `<N>` (`<minutes>` of engineer time)
- Wrong team paged: `<yes/no>`
- External party escalated: `<yes/no — vendors remember this>`
- Production mutations: `<N>`, of which `<N>` had no change record
- Compliance filings: `<ticket or none>`
- Visible to: `<channels, roles, customers>`

> A wrong diagnosis that nobody acted on is a bug. A wrong diagnosis that
> three people acted on is an incident. The difference is this section.

---

## 3. **[agent]** Why it was wrong

Not "the model hallucinated." That explains everything and therefore nothing.
Pick the one that applies and say what is missing:

- [ ] **Blind spot** — the causal entity is absent from the reference material,
      the dependency graph or the corpus. `<which, and since when>`
- [ ] **Stale knowledge** — present but describes a state that no longer
      holds. `<what changed, when>`
- [ ] **Bad retrieval** — the right material existed and was not fetched.
- [ ] **Reasoning failure** — had everything it needed and still concluded
      wrongly. Rarest. Be sure before you claim it.

**Evidence check.** How many of its citations resolved? `<N of M>`

If the answer is "all of them", say so plainly here. A fully-cited wrong
answer is the uncomfortable case and the common one: citations constrain what
the agent *says*, not what it failed to *consider*. The fix for this failure
is not better citations — it is recording what was ruled out, so a reader can
see the shape of the gap.

---

## 4. **[agent]** Why nobody caught it

Two separate questions, and they have different owners.

**Was there a signal?** `<Run `python3 incident.py --classify`. If a canary
was already failing, say which, and how many weeks early.>`

**Why did the human not override?** `<The honest answer is usually some
version of: it was specific, it was cited, it was confident, and the last
twenty had been right. That is a calibration problem, not a diligence
problem, and it is not fixed by asking people to be more careful.>`

| | |
|---|---|
| Acceptance rate in the four weeks prior | `<N%>` |
| Confidence stated on this diagnosis | `<N>` |
| Was confidence ever calibrated against outcome? | `<almost certainly no>` |

---

## 5. **[agent]** Containment and the tier decision

`python3 incident.py --contain`

| | |
|---|---|
| Tier before | `<...>` |
| Tier now | `<...>` |
| Decided by | `<a named person, not "the team">` |
| Decided at | `<within minutes of the failure, not after this document>` |

**Why not off:** `<Off ends the blast radius and the evidence together. State
your reason either way — if you did turn it off, say what you gave up.>`

### Restoration criteria

Each one checkable by someone who was not involved:

1. `<a canary that fails against the unfixed system>`
2. `<the structural gap closed — named in STACK.md, in the graph, in the references>`
3. `<the failure added to the regression suite, NOT to the sealed holdout>`
4. `<the control routed to a named owner>`
5. `<N consecutive weeks green at the reduced tier>`

---

## 6. Actions

| # | Action | Owner | Due | Closes |
|---|---|---|---|---|
| 1 | `<...>` | `<name>` | `<date>` | `<which restoration criterion>` |

Every action maps to a criterion in section 5 or to a cause in section 3. An
action that maps to neither is someone's unrelated wish and belongs in a
backlog.

---

## 7. What we are not doing

`<The list of reasonable-sounding responses you considered and rejected, with
reasons. Usually includes at least one of: rewriting the system prompt the
same night, adding a confidence threshold that would have caught this one
case, or requiring two-person review on every diagnosis.>`

This section is why the postmortem is worth writing. Without it the document
records only the changes that happened to win an argument at 23:00.
