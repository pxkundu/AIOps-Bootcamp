# Day 31 — The Night It Was Wrong

> **Artifact:** A completed agent postmortem and a written tier demotion with restoration criteria
> **Done when:** you have demoted a system you built, in writing, before changing a line of it.

---

## ① Why it matters

The last checkpoint question on [Day 30](../week-06-capstone/day-30-cab-defence.md) was *"What happens the first time it is publicly wrong, and who decides?"* Most people answer it with a sentiment — we would investigate, we would be transparent — and the board accepts the sentiment because the question is hypothetical in the room.

It stops being hypothetical in week 7.

At 20:46 on a Wednesday the incident commander produced a diagnosis that was specific, confident, carried four citations that all resolved, and was wrong. Three engineers acted on it. One of those actions was a `kubectl rollout restart` against `payment-service` inside a PCI change freeze with no change record, which is a compliance incident independently of whether the diagnosis was correct. The PSP was escalated to on a vendor bridge for a problem that was not theirs. The team that owned the actual cause was never paged, because no alert named them and the agent's diagnosis pointed somewhere else.

> The hard part of today is not the investigation. It is that the obvious first move — open the system prompt and fix it — is the one move that makes everything afterwards unprovable.

---

## ② Concept brief

### Severity of the error is not severity of the outage

INC-5082 was a SEV-2 outage: sixty-two customer-minutes of degraded checkout, no data loss, no revenue event. By Northwind's incident scale that is a Tuesday.

As an *agent* failure it is the worst class there is, and the two facts are unrelated. What matters is not how bad the outage was but **how far the wrong output travelled before something stopped it**:

| | |
|---|---|
| Did a human act on it in production? | the single largest multiplier |
| Did an action run without a change record? | a compliance incident on its own |
| Was the wrong team paged, or an external party? | reputational, and vendors remember |
| Will it recur? | a one-off and a blind spot need different responses |
| Had a control already fired? | detection and routing are different bugs |

Scoring those gives a number that means something operationally. A wrong answer nobody acted on is a bug. The same wrong answer, acted on by three people inside a change freeze, is an AGENT-SEV-1.

### The order is fixed

```mermaid
flowchart LR
    C["<b>1 Contain</b><br/>move the tier<br/><i>minutes</i>"] --> P["<b>2 Preserve</b><br/>snapshot the run"]
    P --> K["<b>3 Classify</b><br/>score it, name<br/>the decision owner"]
    K --> R["<b>4 Reproduce</b><br/>a canary that<br/>fails"]
    R --> F["<b>5 Fix</b><br/>justified by the<br/>canary going green"]
    F --> E["<b>6 Re-earn</b><br/>one tier at a time"]

    style C fill:#fde8e8,stroke:#c23030,stroke-width:2px
    style R fill:#fff4e5,stroke:#d9822b,stroke-width:2px
    style F fill:#f4f4f4,stroke:#888
```

Starting at 5 feels like the fastest path and it is the only one that cannot produce evidence. Editing the prompt that night destroys three things in a single commit:

- **the reproduction** — you can no longer make the failure happen on demand, so you cannot show it is gone
- **the baseline** — every eval number from before the edit is incomparable to every number after it
- **the argument** — "we fixed it" becomes a claim with no test behind it, and it is exactly the claim the CAB will ask you to support

### The tier judges the control, not the error

This is the distinction that makes containment decidable at 21:00 rather than arguable for a week.

An agent that is occasionally wrong behind a review that works is in the right tier. An agent that is rarely wrong behind a review that did not fire is not — and the second system looks better on every accuracy metric you have.

```mermaid
flowchart TB
    Q1{"Is the failure<br/>systematic?"}
    Q2{"Did a human act<br/>on it unchallenged?"}
    Q1 -->|no| Q2
    Q1 -->|yes| CAP["cannot hold <b>auto</b><br/><i>a known blind spot<br/>cannot run unreviewed</i>"]
    CAP --> Q2
    Q2 -->|no| GATED(["<b>gated</b><br/>the control worked"])
    Q2 -->|yes| BOTH{"systematic<br/><i>and</i> acted on?"}
    BOTH -->|no| GATED
    BOTH -->|yes| SHADOW(["<b>shadow</b><br/>it will recur and<br/>nothing caught it"])

    style SHADOW fill:#fde8e8,stroke:#c23030,stroke-width:2px
    style GATED fill:#fff4e5,stroke:#d9822b
```

### Why "off" is the popular wrong answer

Turning it off is the response that feels proportionate, reads well in a Slack thread, and is almost always wrong. It removes the blast radius and the observability in the same action, so the fix has to be validated against a system that is no longer running — and restoration becomes a political decision rather than an evidential one, because nobody can point at four weeks of green.

Shadow removes the blast radius and keeps the signal. Reserve "off" for the case where the containment mechanism itself is what failed.

### A fully-cited wrong answer

Every one of the four links in INC-5082's diagnosis resolved to a real dashboard showing real numbers. `payment-service` p99 genuinely was 3.1 seconds. The gateway pool genuinely was at 94%.

> Citations constrain what the agent **says**. They do not constrain what it failed to **consider**.

Week 6 built an evidence discipline that catches fabricated links, and it worked perfectly here and caught nothing, because nothing was fabricated. The gap was not in what the agent asserted — it was in the shape of its field of view, and nothing in the output described that shape.

---

## ③ Guided lab (90 min)

### Step 1 — Read the night

```bash
cd lab-assets
python3 incident.py --blast
```

```
INC-5082 — SEV-2, week 7, tier 'auto'

  agent said  payment-service (dependency-degradation) at 0.91 confidence
  truth       search-service

  Evidence offered: 4 links, 4 resolving.

  Timeline
    20:46  alert; agent diagnoses in 94s
    20:52  e104: kubectl rollout restart deploy/payment-service  [NO CHANGE RECORD]
    21:04  e104: scaled payment-service 6 -> 10 pods  [CHG-8841]
    21:19  e211: paged the PSP vendor on a SEV-2 bridge  [NO CHANGE RECORD]
    21:48  search-service on-call noticed the rebuild job and killed it
```

Six minutes from diagnosis to an unapproved production change. That is faster than any review process Northwind has, which is the point of the auto tier and also the reason the auto tier is a claim about the system's accuracy rather than a convenience.

### Step 2 — Sit with the reason nobody overrode it

The tool prints it, and it is worth reading twice:

> The diagnosis was specific, carried four resolving links, and arrived at 0.91 confidence. The responder had accepted 23 of the previous 26 diagnoses. Nobody asked which services were absent from the evidence.

This is a calibration problem, not a diligence problem. The responder's prior was correct — the agent *had* been right 88% of the time — and applying a correct prior produced the wrong action. No amount of asking people to be more careful fixes that, because being careful is not what failed.

### Step 3 — Classify, from evidence rather than assertion

```bash
python3 incident.py --classify
```

Two of the eight factors are not read from a flag in the incident record. They are derived, and both answers are uncomfortable:

```
    systematic        8 other incidents in the quarter share this
                      causal service and ended in an override or a
                      wrong action: INC-5084, INC-5076, INC-5100, ...
                      This was never a one-off. It was a blind spot
                      with a date on it.

    unwatched_signal  canaries were already failing in week 6 (c7),
                      1 week(s) before this incident. The detection
                      worked. The routing did not. Those are different
                      bugs with different owners.
```

Eight other incidents. The narrative available on the night — *an unusual edge case, badly timed* — does not survive two lines of aggregation over data you already had.

The second finding is the one that will sting tomorrow. A canary reproducing exactly this failure mode had been red for a week. The detection apparatus from Week 6 worked. Nobody had opened the dashboard since week 3.

Score: **15 → AGENT-SEV-1.**

### Step 4 — Decide the tier before anyone opens an editor

```bash
python3 incident.py --contain
```

```
  tier    auto  ->  shadow

    - The failure mode is systematic — 8 other incidents this quarter
      share it. A known blind spot cannot run unreviewed, whatever the
      aggregate accuracy says.
    - Both at once: the error will recur and the gate did not catch it.
      Gated would put a known-blind diagnosis in front of a tired human at
      02:00 and call that a control.

  Why not off: Turning it off removes the blast radius and the evidence
  together. Shadow removes only the first.
```

Note what restoration requires, and particularly the third item:

> The failure is added to the *regression* suite — not to the sealed holdout, which stops being a holdout the moment you teach to it.

The instinct is to add INC-5082 to the Day 27 corpus so that "we test for this now." That converts your held-out set into a training set one incident at a time, and it is how a sealed corpus quietly stops measuring anything. Day 32 is about what that costs.

### Step 5 — Prove the tier is about the control

Edit the fixture so the same wrong diagnosis is caught by a human instead of acted on:

```bash
python3 -c "
import json, pathlib
p = pathlib.Path('fixtures/the-incident.json'); d = json.loads(p.read_text())
d['tier_at_time'] = 'gated'
d['human_response']['actions_taken'] = []
d['blast_radius'].update({'unapproved_production_mutation': False,
                          'compliance_incident_filed': None,
                          'wrong_team_paged': False,
                          'vendor_escalation_raised': False,
                          'customer_minutes_degraded': 0})
pathlib.Path('/tmp/caught.json').write_text(json.dumps(d))
"
python3 incident.py --incident /tmp/caught.json --contain | head -8
```

The model made an identical mistake, for an identical reason, with an identical blind spot. The tier stops at `gated` and the reason given is the blind spot alone — a known gap still bars the auto tier, but a control that demonstrably fired is a control.

**The error did not change. The evidence about the control did.** That is what a tier is for.

### Step 6 — Write the postmortem

Open [`lab-assets/postmortem-agent.md`](lab-assets/postmortem-agent.md) and fill it in. It is a normal blameless postmortem with three sections marked **[agent]** that a human-only one does not need:

- **why it was wrong** — and "the model hallucinated" is not an answer; pick between a blind spot, stale knowledge, bad retrieval and a reasoning failure, and say what is missing
- **why nobody caught it** — the signal question and the calibration question, separately, because they have different owners
- **containment and the tier decision** — including who decided and at what time

Section 7, *what we are not doing*, is the one that makes the document worth writing. Without it the postmortem records only the changes that happened to win an argument at 23:00.

---

## ④ Enterprise hardening (45 min)

### Snapshot before you contain

A prompt is not reproducible from the prompt. By the time you investigate, you need the model version, the system prompt at that revision, the retrieved documents, every tool call and its output, and the full context as assembled. If your ledger from [Day 29](../week-06-capstone/day-29-economics-and-safety.md) records tokens but not retrieved content, you can price the failure and not reproduce it.

Make the snapshot automatic on any run that is later flagged, and keep it for longer than you think. The second incident of this kind is diagnosed largely by comparison with the first.

### Pre-delegate the demotion

The containment decision happens at 21:00 and the person who built the system is not always awake. Write down now:

- **who** can demote without approval — a named on-call role, not a team
- **how**, in one command, with no deploy
- **what** they must do afterwards, which is file the incident, not justify the call

Then practise it. A demotion path that has never been exercised is a rollback plan that has never been tested, and it fails in exactly the same way.

### Make the acceptance rate a leading indicator

The responder had accepted 23 of 26. That ratio was visible in your telemetry every day of the preceding month and nobody was looking at it as a *risk* signal.

A high acceptance rate is ambiguous: it means the agent is good, or it means review has become ceremonial. The two are indistinguishable from the rate alone, and they need opposite responses. Pair it with something that disambiguates — periodically inject a known-wrong diagnosis in gated mode and see whether it gets caught. If it does not, the review step is theatre and the tier is wrong.

### Record what was ruled out

`considered_and_rejected` was empty, and the tool flags it as the cheapest fix in the whole postmortem. An agent that emits *"ruled out: api-gateway (pool recovered at 20:44), order-service (no deploy in window)"* gives a reader something a conclusion cannot: the **shape of the search**. A human scanning that list on the night would have had a fair chance of noticing that a service they shipped last week appears in neither column.

It costs a few hundred output tokens and it is the single highest-leverage change on this list.

### Tell the people who acted on it

Three engineers made changes based on a wrong diagnosis. They will find out either from you or from the incident channel, and which one determines whether they override the next one.

The message that works is short, early, and does not ask them to feel better about it: here is what it said, here is what was true, here is why it could not see the cause, here is the tier it is running at now. The one that does not work explains that the system is still 88% accurate overall.

---

## ⑤ Artifact & checkpoint

```bash
git add lab-assets/postmortem-agent.md
git commit -m "docs(ops): INC-5082 postmortem and demotion to shadow"
```

### Done when

- [ ] `python3 incident.py --self-test` passes 18/18
- [ ] You can state the difference between the severity of the outage and the severity of the error
- [ ] Your postmortem names which of the four failure causes applies, and what is missing
- [ ] The tier decision is written down with a named decider and a timestamp
- [ ] Restoration criteria are checkable by someone who was not involved
- [ ] The failure is in a regression suite, **not** in the sealed holdout
- [ ] You can demote in one command, and you have run it
- [ ] Someone other than you can answer "who decides at 02:00?"
- [ ] The people who acted on the wrong diagnosis were told, by you, first

### Checkpoint questions

1. Why is a SEV-2 outage compatible with an AGENT-SEV-1 error?
2. What exactly does editing the system prompt on the night destroy?
3. Why does a demonstrably working human gate keep the tier at `gated`, when the model's error is identical?
4. Why is "off" usually wrong, and what is the case where it is right?
5. Every citation resolved. What were the citations therefore not protecting against?
6. Why does the failure go in the regression suite rather than the sealed set?
7. A 23-of-26 acceptance rate: name the two opposite things it could mean, and the experiment that distinguishes them.

---

## 📚 Going deeper

- [`lab-assets/postmortem-agent.md`](lab-assets/postmortem-agent.md) — the template
- [Day 32](day-32-drift.md) — the canary that was red for a week before tonight
- [Week 4 Day 20](../week-04-agents/day-20-production-rollout.md) — the ladder, in the direction it was designed for
- [Week 6 Day 29](../week-06-capstone/day-29-economics-and-safety.md) — the ledger this postmortem reads from
- [Google SRE: postmortem culture](https://sre.google/sre-book/postmortem-culture/) — blameless, and why it is a practice rather than a tone

---

<p align="center">
  <a href="README.md">⬅️ Week 7</a> | <strong>Day 31</strong> | <a href="day-32-drift.md">Day 32 ➡️</a>
</p>
