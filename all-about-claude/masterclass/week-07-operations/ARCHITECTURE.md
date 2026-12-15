# Solution Architecture — The Day-2 Operating Loop

> What has to exist around an incident commander for it to still be true in ninety days.
>
> Companion to [Week 7](README.md). For the system being operated, see [Week 6](../week-06-capstone/ARCHITECTURE.md). For the knowledge platform, see [Week 5](../week-05-knowledge-platform/ARCHITECTURE.md).

---

## Contents

| § | Section | Answers |
|---|---|---|
| 1 | [The shape of the problem](#1-the-shape-of-the-problem) | Why does a correct system stop being correct? |
| 2 | [The four decay paths](#2-the-four-decay-paths) | What moves, and on what timescale? |
| 3 | [The observation layer](#3-the-observation-layer) | How do you see decay without labels? |
| 4 | [The control loop](#4-the-control-loop) | What happens when a signal fires? |
| 5 | [The tier ladder, downward](#5-the-tier-ladder-downward) | How is autonomy taken back? |
| 6 | [Why INC-5082 got through](#6-why-inc-5082-got-through) | Which control was missing? |
| 7 | [The economics underneath](#7-the-economics-underneath) | What actually decides renewal? |
| 8 | [Component reference](#8-component-reference) | Where is the code? |
| 9 | [Failure modes](#9-failure-modes) | What goes wrong with *this* layer? |

---

## 1. The shape of the problem

Weeks 1–6 built a system and verified it at a point in time. That verification has a property nobody states out loud:

> Every guarantee established on Day 30 is a statement about the configuration, the corpus, the model and the production environment **as they were on Day 30**.

Three of those four change without anyone deciding to change them.

```mermaid
flowchart TB
    V["<b>Day 30</b><br/>verified system<br/><i>accuracy · safety · cost</i>"]

    V --> T1["<b>week 6</b><br/>production grows<br/>a service"]
    V --> T2["<b>week 9</b><br/>dashboards<br/>move"]
    V --> T3["<b>week 11</b><br/>vendor ships<br/>a model"]
    V --> T4["<b>continuous</b><br/>memory<br/>accumulates"]

    T1 & T2 & T3 & T4 --> N["<b>week 13</b><br/>same configuration<br/>different system"]

    style V fill:#eaf4ea,stroke:#2d7a2d,stroke-width:2px
    style N fill:#fde8e8,stroke:#c23030,stroke-width:2px
```

Nobody edited a prompt. Nobody changed a permission. The code is byte-identical to the code the CAB approved, and the system is not the one they approved.

**Day 2 is the engineering discipline that notices.**

---

## 2. The four decay paths

They have different causes, different owners and — the part that matters operationally — **different timescales**. Collapsing them into one "is it drifting?" alert produces one confusing investigation instead of four tractable ones.

| Path | Trigger | Timescale | Detected by | Owned by |
|---|---|---|---|---|
| **Entity** | a service, queue or vendor appears | instant, at a deploy | new-entity set difference | platform |
| **Artifact** | dashboards, panels or runbooks move | instant, at a migration | evidence-resolution proxy | observability |
| **Model** | the vendor updates or retires a model | announced, months ahead | re-qualification | the agent's owner |
| **Behaviour** | accumulated memory shifts reasoning | continuous, invisible | canary replay | the agent's owner |

Northwind's quarter contained the first two, three weeks apart, and they looked nothing alike:

```mermaid
flowchart LR
    subgraph w6["Week 6 — entity drift"]
        E1["search-service ships"] --> E2["absent from<br/>STACK.md + graph"]
        E2 --> E3["override rate<br/>8% → 21%"]
        E2 --> E4["canary c7 red"]
    end
    subgraph w9["Week 9 — artifact drift"]
        A1["Grafana migration"] --> A2["panel IDs change"]
        A2 --> A3["evidence resolution<br/>100% → 93%"]
        A2 --> A4["canary c3 red"]
    end

    style w6 fill:#fde8e8,stroke:#c23030
    style w9 fill:#fff4e5,stroke:#d9822b
```

Entity drift moved the override rate and left evidence resolution untouched. Artifact drift did the opposite. **The proxy that moves tells you which decay path you are on**, which is most of the diagnosis.

---

## 3. The observation layer

The central constraint: **production has no labels.** Nobody tells you a diagnosis was wrong, and the incidents you get wrong are the ones where nobody present has the knowledge to correct you.

So the layer has three tiers of signal, in increasing cost and increasing truth:

```mermaid
flowchart TB
    subgraph free["Free, continuous, indirect"]
        P1["override rate"]
        P2["evidence resolution"]
        P3["time to first action"]
        P4["escalation rate"]
    end
    subgraph cheap["Cheap, weekly, labelled"]
        C["canary replay<br/><i>8 known incidents,<br/>known answers</i>"]
    end
    subgraph dear["Expensive, monthly, authoritative"]
        H["a freshly sealed holdout<br/><i>20 incidents never used<br/>for tuning</i>"]
    end

    free -->|"something moved"| cheap
    cheap -->|"this moved"| dear
    dear -->|"by this much"| D(["a decision"])

    style free fill:#f4f4f4,stroke:#888
    style cheap fill:#fff4e5,stroke:#d9822b
    style dear fill:#eaf4ea,stroke:#2d7a2d,stroke-width:2px
```

The escalation between tiers is the design. Proxies are noisy and belong in a weekly review; canaries are labelled and belong in a page; a fresh holdout is expensive and is pulled only when a decision depends on it.

### What is deliberately *not* here

**The sealed corpus from Day 27.** It reported 0.80 in all thirteen weeks and will keep doing so. It is a regression test on the model, not a drift detector on reality, and promoting it to the latter is the single most common mistake in this layer.

**Aggregate confidence.** It rises when the agent is wrong about things it has never seen. It measures fluency, not coverage.

### Why holdouts need rotating

A set you measure against weekly, and tune in response to, stops being held out — slowly, in good faith, with the seal intact the entire time.

The decay is measurable: the **incumbent model's own** score on the Day 27 set (0.80) against its score on a set sealed three weeks ago (0.70). Ten points of fit, accumulated by people trying to help.

---

## 4. The control loop

```mermaid
sequenceDiagram
    participant PR as Production
    participant OB as Observation layer
    participant OW as Named owner
    participant TI as Tier controller
    participant RG as Regression suite

    PR->>OB: runs, overrides, citations
    Note over OB: weekly: 4 proxies vs baseline<br/>weekly: 8 canaries replayed
    OB->>OW: canary red / proxy out of tolerance
    Note over OW: this arrow is where<br/>INC-5082 was lost
    OW->>TI: demote, pending diagnosis
    Note over TI: automatic on rule,<br/>not on a meeting
    OW->>RG: reproduce as a failing canary
    RG-->>OW: fails against the unfixed system
    OW->>PR: fix, justified by the canary
    RG-->>TI: 4 weeks green
    TI->>PR: promote one tier
```

Three load-bearing details:

**The owner is a person, not a team.** The arrow from the observation layer to a human is the one that failed in week 6. The detection worked perfectly; the routing went to a dashboard that was technically everyone's.

**Demotion is automatic on a rule.** A control that requires a meeting to fire will not fire during the week everyone is busy, which is reliably the week it matters.

**Reproduction precedes the fix, always.** A canary that fails against the unfixed system is what converts "we fixed it" from a claim into a test. Without it, every eval number from before the change is incomparable to every number after it, and the fix cannot be defended six weeks later.

---

## 5. The tier ladder, downward

[Week 4 Day 20](../week-04-agents/day-20-production-rollout.md) built this ladder in the direction everyone plans for. This is the other direction.

```mermaid
flowchart LR
    OFF(["off"]) --- SH(["shadow"]) --- GA(["gated"]) --- AU(["auto"])

    AU -.->|"acted on +<br/>systematic"| SH
    AU -.->|"acted on"| GA
    AU -.->|"systematic"| GA
    SH -.->|"4 weeks green"| GA
    GA -.->|"4 weeks green"| AU

    style AU fill:#fde8e8,stroke:#c23030,stroke-width:2px
    style SH fill:#fff4e5,stroke:#d9822b
    style OFF fill:#f4f4f4,stroke:#888
```

The governing rule is not obvious and makes the decision tractable at 21:00:

> **The tier is a statement about the control, not about the error rate.**

An agent that is occasionally wrong behind a review that works is in the right tier. An agent that is rarely wrong behind a review that never fires is not — and the second system looks better on every accuracy metric available.

| Observation | Implication |
|---|---|
| The failure is systematic | cannot hold `auto` — a known blind spot cannot run unreviewed |
| A human acted on it unchallenged | cannot hold `auto` — the review did not happen |
| Both | `shadow` — it will recur *and* nothing caught it |
| A compliance incident is open | `shadow` until it closes |

### Why `off` is the popular wrong answer

It removes the blast radius and the observability in one action. The fix then has to be validated against a system that is not running, and restoration becomes political rather than evidential, because nobody can point at four weeks of green.

`shadow` removes the blast radius and keeps the signal. Reserve `off` for the case where the containment mechanism itself failed.

---

## 6. Why INC-5082 got through

Every control built in Weeks 1–6 worked. That is the uncomfortable finding.

```mermaid
flowchart TB
    A["search-service ships<br/><i>week 6</i>"]
    A --> G1{"PCI redaction<br/><i>Week 1</i>"}
    G1 -->|pass| G2{"evidence must<br/>resolve<br/><i>Week 6</i>"}
    G2 -->|"pass — all 4 links real"| G3{"approval before<br/>mutation<br/><i>Week 4</i>"}
    G3 -->|"n/a — auto tier"| G4{"canary suite<br/><i>Week 6</i>"}
    G4 -->|"FAILED in week 6"| X["no owner<br/>no route<br/>no page"]
    X --> INC["INC-5082"]

    style G4 fill:#fff4e5,stroke:#d9822b,stroke-width:2px
    style X fill:#fde8e8,stroke:#c23030,stroke-width:3px
    style INC fill:#1a1a2e,color:#fff
```

The redaction held. The evidence discipline held — and caught nothing, because nothing was fabricated. All four citations resolved to real dashboards showing real numbers.

> Citations constrain what the agent **says**. They do not constrain what it failed to **consider**.

The canary suite detected the exact failure mode a week early. It failed at the next hop: there was no owner, so there was no route, so there was no page.

**The missing control was not technical.** It was a name against a dashboard.

### The cheapest structural fix

`considered_and_rejected` was empty on the diagnosis. An agent that emits *"ruled out: api-gateway (pool recovered at 20:44), order-service (no deploy in window)"* gives a reader the **shape of its search** rather than only its conclusion. A human scanning that at 20:47 has a fair chance of noticing that a service shipped last week appears in neither column.

A few hundred output tokens, and the highest-leverage change in the postmortem.

---

## 7. The economics underneath

The renewal does not turn on accuracy, cost per incident, or adoption. It turns on one line that appeared in no proposal.

```mermaid
flowchart LR
    subgraph inv["On the invoice — $766"]
        I1["incident runs $356"]
        I2["evals + canaries $410"]
    end
    subgraph ppl["Not on any invoice — $29,659"]
        P1["platform maintenance<br/>208 h · $19,760"]
        P2["eval upkeep 46 h"]
        P3["agent on-call 31 h"]
        P4["INC-5082 27 h"]
    end
    inv --> T["$30,425"]
    ppl --> T

    style ppl fill:#fde8e8,stroke:#c23030,stroke-width:3px
    style inv fill:#eaf4ea,stroke:#2d7a2d
```

Engineer time is **83x** the incident model spend, and the largest single item is 0.4 FTE keeping skills, reference files and `STACK.md` true — which is to say, preventing the entity drift in §2.

The two halves of this document are therefore the same thing seen twice: **§3's observation layer exists because §7's maintenance line is what you are buying.** A programme that stops doing the maintenance gets entity drift; a programme that cannot afford the maintenance gets cancelled.

| | cost | benefit | ratio |
|---|---|---|---|
| Quarter 1 | $30,425 | $25,475 | **0.84x** |
| Quarter 2 at 0.2 FTE | $16,441 | $25,475 | **1.55x** |

Renewal is a bet on one number, and it should be written as one.

---

## 8. Component reference

| Component | File | Day | Self-tests |
|---|---|---|---|
| Agent-error classification, containment | [`incident.py`](lab-assets/incident.py) | [31](day-31-first-failure.md) | 18 |
| Unlabelled drift proxies, canary replay, new entities | [`drift.py`](lab-assets/drift.py) | [32](day-32-drift.md) | 13 |
| Re-qualification gate, power analysis, seal decay | [`requalify.py`](lab-assets/requalify.py) | [33](day-33-model-migration.md) | 19 |
| Adoption funnel, trust curve, cohorts | [`adoption.py`](lab-assets/adoption.py) | [34](day-34-adoption.md) | 19 |
| Quarterly economics, verdict, kill criteria | [`qbr.py`](lab-assets/qbr.py) | [35](day-35-quarterly-review.md) | 23 |

| Template | File | Produces |
|---|---|---|
| Agent postmortem | [`postmortem-agent.md`](lab-assets/postmortem-agent.md) | the Day 31 artifact |
| Weekly drift watch | [`drift-watch.md`](lab-assets/drift-watch.md) | baselines, thresholds, escalation, an owner |
| Re-qualification record | [`requalification-record.md`](lab-assets/requalification-record.md) | a change record readable in 18 months |
| Quarterly review | [`qbr-brief.md`](lab-assets/qbr-brief.md) | the renewal ask |

| Fixture | Contents |
|---|---|
| `fixtures/production.jsonl` | 164 incidents over 13 weeks |
| `fixtures/weekly-eval.json` | sealed-set score and canary results, per week |
| `fixtures/usage.jsonl` | 14 teams × 13 weeks of adoption |
| `fixtures/the-incident.json` | INC-5082 in full |
| `fixtures/candidate-eval.json` | the week-11 model comparison |
| `fixtures/overheads.json` | the costs that are not on the invoice |

---

## 9. Failure modes

Of this layer, not of the agent.

| Failure | Looks like | Why it happens | Guard |
|---|---|---|---|
| **The unwatched dashboard** | detection works, nothing happens | ownership is collective | one name, and a page rather than a chart |
| **The frozen holdout** | a stable, reassuring, meaningless number | sealing is a one-time act in most tooling | monthly rotation, date and hash recorded |
| **The taught holdout** | scores improve, production does not | tuning against a weekly measurement | compare the incumbent on old vs fresh sets |
| **The silent proxy** | override rate falls to zero | the people most likely to disagree left | plot adoption on the same dashboard |
| **The merged alert** | one confusing drift investigation | all decay treated as one phenomenon | separate proxies, separate thresholds |
| **The prompt patched first** | "we fixed it", unprovable | the fastest-feeling path on the night | reproduce before fix, enforced by the postmortem |
| **The contaminated regression** | the sealed set absorbs every failure | adding the incident to the holdout feels like learning | failures go to the regression suite only |
| **The unbudgeted maintenance** | the programme is cancelled while working | the line was in no proposal | report maintenance hours monthly |

The first and the last are the same failure at different timescales: something real was happening and nobody whose job it was had been named.

---

<p align="center">
  <a href="README.md">⬅️ Week 7</a> | <strong>Architecture</strong> | <a href="lab-assets/README.md">🧪 Lab assets</a> | <a href="day-31-first-failure.md">Day 31 ➡️</a>
</p>
