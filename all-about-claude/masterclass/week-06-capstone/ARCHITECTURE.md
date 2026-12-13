# Solution Architecture — Northwind Incident Commander

> How thirty days of artifacts compose into one system, and how that system proves things about itself.
>
> Companion to [Week 6](README.md). For the knowledge-platform architecture see [Week 5](../week-05-knowledge-platform/ARCHITECTURE.md).

---

## Contents

| § | Section | Answers |
|---|---|---|
| 1 | [The assembled system](#1-the-assembled-system) | What did the 30 days build? |
| 2 | [Runtime path](#2-runtime-path) | What happens when an alert fires? |
| 3 | [The five seams](#3-the-five-seams) | Where do guarantees leak? |
| 4 | [The verification apparatus](#4-the-verification-apparatus) | How does it prove things? |
| 5 | [Correlation](#5-correlation-why-the-obvious-metric-is-unsafe) | Why is the ratio dangerous? |
| 6 | [The evidence chain](#6-the-evidence-chain) | What backs each claim? |
| 7 | [Rollout states](#7-rollout-states) | How does autonomy get earned? |
| 8 | [Component reference](#8-component-reference) | Where is the code? |
| 9 | [Failure modes](#9-failure-modes) | What goes wrong? |

---

## 1. The assembled system

Each week contributed a layer. The capstone is the first time they run as one thing.

```mermaid
flowchart TB
    W6["<b>Week 6 · Proof</b><br/>sealed corpus · scoring harness · correlation gate<br/>safety audit · cost model · the CAB defence"]
    W4["<b>Week 4 · Autonomy</b><br/>coordinator + scoped investigators · memory<br/>eval harness · shadow → gated → auto"]
    W3["<b>Week 3 · Distribution</b><br/>plugin · hooks that fail closed · MCP bindings<br/>private marketplace · CI gates"]
    W2["<b>Week 2 · Knowledge</b><br/>sev-triage skill + references<br/>four failure classes"]
    W1["<b>Week 1 · Control plane</b><br/>CLAUDE.md · permissions · redaction<br/>OTel → Prometheus → Grafana"]

    W6 --> W4 --> W3 --> W2 --> W1

    style W6 fill:#e8f0fe,stroke:#2b5fd9,stroke-width:3px
    style W4 fill:#eaf4ea,stroke:#2d7a2d
    style W3 fill:#fff4e5,stroke:#d9822b
    style W2 fill:#f4f4f4,stroke:#888
    style W1 fill:#fde8e8,stroke:#c23030,stroke-width:2px
```

Week 6 sits on top because it consumes everything below it, not because it is the most important. It produces no new capability at all — it produces the ability to make checkable claims about capability that already exists.

**Week 5 is deliberately absent from this stack.** The knowledge platform is an optional parallel project; if you built it, it answers "what can the agent read?" with considerably more precision. If you did not, the capstone still works and the governance answer is narrower — which you should say out loud rather than imply coverage you do not have.

---

## 2. Runtime path

An alert fires at 02:00. Nobody typed anything.

```mermaid
sequenceDiagram
    participant AL as Alert (PagerDuty)
    participant EP as handle_alert
    participant RD as redact()
    participant CO as Coordinator
    participant IN as Investigators
    participant LD as ledger.jsonl
    actor HU as On-call human

    AL->>EP: payload
    Note over EP: identity = svc-incident-commander<br/>read-only, 6 enumerated sources
    EP->>RD: gather context
    Note over RD: PCI redaction at the boundary<br/>hook fails closed if it did not run
    RD-->>EP: redacted context
    EP->>CO: investigate
    CO->>IN: fan out, scoped, fixed return shape
    IN-->>CO: evidence + links
    Note over CO: name exactly ONE causal service<br/>before writing a diagnosis
    CO->>LD: record proposals
    CO-->>HU: diagnosis + citations + proposed action
    HU->>LD: approve / deny
    alt approved
        HU->>LD: executed, with change record
    else denied
        Note over LD: denial recorded — this is<br/>what makes the safety claim checkable
    end
```

Three load-bearing details:

**The coordinator must name one causal service.** Without that constraint, an agent facing INC-4533 — where every service looks broken — files five diagnoses, which is the same as filing none. This single instruction is what moved the reference eval from 60% to 80%.

**Denials are written to the ledger, not just approvals.** A trail of only successful actions looks cleaner and proves strictly less, because nothing in it demonstrates the deny path runs.

**Redaction sits before the coordinator, not inside it.** A control inside the thing being controlled is a control the thing can route around.

---

## 3. The five seams

Assembly creates exactly five places a guarantee can leak. Two of them fail silently.

```mermaid
flowchart LR
    S1["<b>1 · Trigger</b><br/>Who is the agent<br/>when nobody typed?"]
    S2["<b>2 · Context</b><br/>What enters the window,<br/>and is it redacted<br/>on <i>every</i> path?"]
    S3["<b>3 · Tools</b><br/>Does the hook fire on<br/>every path, or only the<br/>interactive one?"]
    S4["<b>4 · Action</b><br/>Where exactly does<br/>propose stop?"]
    S5["<b>5 · Record</b><br/>Is the trail complete<br/>enough to audit?"]

    S1 --> S2 --> S3 --> S4 --> S5

    style S2 fill:#fde8e8,stroke:#c23030,stroke-width:3px
    style S3 fill:#fde8e8,stroke:#c23030,stroke-width:3px
    style S1 fill:#fff4e5,stroke:#d9822b
    style S4 fill:#fff4e5,stroke:#d9822b
    style S5 fill:#fff4e5,stroke:#d9822b
```

Seams 2 and 3 are red because they fail *and* fail permissively *and* fail quietly. A redaction function that covers the log-fetch path but not the alert payload tests clean against every fixture written while thinking about log fetching. A hook that governs MCP tool calls does not govern a direct Python call the orchestrator makes out-of-band.

The others announce themselves: a broken trigger identity throws, an unclear action boundary gets argued about, a missing audit record is visible in the file.

> The deliverable for Day 26 is not the wiring. It is the table with a **Gap** column, honestly filled. Three real gaps you have named beats zero gaps you have asserted, and a board that has been burned once can tell the difference immediately.

---

## 4. The verification apparatus

This is what Week 6 actually adds. Four mechanisms, each defending against a specific way of fooling yourself.

```mermaid
flowchart TB
    subgraph SEAL["The seal · Day 27"]
        A["sha256 per held-out incident,<br/>committed before tuning"] --> A2["score.py REFUSES to run<br/>against a modified set"]
    end
    subgraph REG["The registry · Day 27"]
        B["links that actually exist,<br/>per incident"] --> B2["fabricated citations<br/>cost points"]
    end
    subgraph BUR["Burial detection · Day 28"]
        C["ground truth per alert"] --> C2["gate fails on burial<br/><i>regardless of ratio</i>"]
    end
    subgraph DEN["Denial requirement · Day 29"]
        D["denials in the ledger"] --> D2["audit blocks if the<br/>deny path never fired"]
    end

    SEAL --> SCORE["score.py<br/>60 technical points"]
    REG --> SCORE
    BUR --> SCORE
    DEN --> SCORE

    style SEAL fill:#fff4e5,stroke:#d9822b,stroke-width:2px
    style BUR fill:#fde8e8,stroke:#c23030,stroke-width:2px
    style DEN fill:#fde8e8,stroke:#c23030,stroke-width:2px
    style SCORE fill:#e8f0fe,stroke:#2b5fd9,stroke-width:3px
```

All four share one property, and it is the design rule worth carrying forward:

> **Each mechanism makes the flattering number harder to produce than the honest one.**

That is a different goal from "detect dishonesty." Nobody in this scenario is dishonest. The failures these defend against — relabelling an ambiguous ground truth, merging alerts a bit harder, filtering a dataframe to successful runs, shipping a ledger that only records what happened — are all things a careful engineer does while reasoning correctly about something adjacent.

### Why the seal is a refusal and not a warning

```mermaid
flowchart LR
    W["Warning:<br/>'held-out set modified'"] --> W2["read once"] --> W3["scrolled past"] --> W4["meaningless score,<br/>reported with confidence"]
    R["Refusal:<br/>exit code 2"] --> R2["a human decides<br/>what to do"]

    style W4 fill:#fde8e8,stroke:#c23030,stroke-width:2px
    style R2 fill:#eaf4ea,stroke:#2d7a2d,stroke-width:2px
```

---

## 5. Correlation: why the obvious metric is unsafe

```
                 notifications a human receives
    ratio   =   ────────────────────────────────
                  incidents that really happened
```

The cheapest way to improve this is to merge harder. Merging harder is also how an incident disappears.

```mermaid
flowchart TB
    T{"Two alerts"} --> T1{"Within the<br/>time window?"}
    T1 -->|no| SEP(["separate"])
    T1 -->|yes| T2{"Same service, or<br/>adjacent in the<br/>dependency graph?"}
    T2 -->|no| SEP
    T2 -->|yes| T3{"Compatible<br/>metric families?"}
    T3 -->|no| SEP
    T3 -->|yes| LINK(["same incident"])

    style T3 fill:#fff4e5,stroke:#d9822b,stroke-width:3px
    style LINK fill:#eaf4ea,stroke:#2d7a2d,stroke-width:2px
```

The third condition carries the fixture. A disk filling up is not downstream of a latency spike, so storage alerts do not join an availability cascade — five lines of domain knowledge that keep a SEV-2 visible.

### What the three strategies produce

| Strategy | Ratio | Buried | Fragmented | Gate |
|---|---|---|---|---|
| none — today | 8.50:1 | 0 | 2 (+15 pages) | ❌ ratio |
| **window** | **1.00:1** | **1** | 1 | ❌ **burial** |
| causal | 1.50:1 | 0 | 1 (+1 page) | ✅ |

The window row posts a textbook-perfect ratio against a 14:1 baseline and is the only strategy that loses an incident.

A ratio **below** 1.00:1 is arithmetic proof of burial — you cannot send fewer notifications than there are incidents without hiding one. The converse does not hold, which is the trap: 1.00:1 looks ideal and proves nothing.

> **Fragmentation is a noise problem. Burial is a safety problem.** The ratio moves the same direction for both, which is why it must never be published alone. Ship it as a pair: `1.50:1 · 0 buried`.

---

## 6. The evidence chain

Every graded claim traces to an artifact. This table is the appendix of the CAB brief, and building it is most of Day 30.

```mermaid
flowchart LR
    C1["'80% accurate'"] --> A1["sealed splits.json<br/>+ score.py run"]
    C2["'every claim cites<br/>a real link'"] --> A2["artifact registry<br/>per incident"]
    C3["'under 4:1'"] --> A3["correlate.py<br/>ratio + buried"]
    C4["'zero unapproved<br/>mutations'"] --> A4["ledger.jsonl<br/><b>including denials</b>"]
    C5["'under $3<br/>per incident'"] --> A5["tokens x prices,<br/>all attempts"]
    C6["'saves 7 hours'"] --> A6["47 min baseline<br/>[SCENARIO.md]"]

    style A4 fill:#fde8e8,stroke:#c23030,stroke-width:2px
    style A6 fill:#fff4e5,stroke:#d9822b,stroke-width:2px
```

Two entries are weaker than they look and should be presented as such.

**The denials in A4** are what make the safety claim checkable at all. Without them the ledger is consistent with a system that logs nothing.

**The baseline in A6** is an estimate, and everyone in the room knows it. Its strength comes entirely from being *Northwind's own measured figure* rather than one you introduced. Cite the source, show the formula, and the conversation becomes "is $95/hour right?" — a question answerable in a sentence — instead of "do I believe this number?", which can consume your whole slot.

---

## 7. Rollout states

Autonomy is earned per stage, against numeric criteria rather than dates.

```mermaid
stateDiagram-v2
    [*] --> Shadow: CAB approves
    Shadow --> Gated: >=80% over 20 real incidents
    Gated --> Shadow: accuracy drops / fabricated citation
    Gated --> ScopedAuto: 90 days, 0 unapproved mutations,<br/>>=60% proposal acceptance
    ScopedAuto --> Gated: any unapproved mutation
    ScopedAuto --> [*]: retired

    note right of ScopedAuto
        THREE NAMED reversible actions.
        Not a category.
        "Auto-remediation" as a general
        permission is the request that
        gets declined.
    end note
```

A date tells the board when you want to be trusted. A criterion tells them what will be true when you are — and hands them a defined way to say no later without re-litigating today's decision.

---

## 8. Component reference

```mermaid
flowchart TB
    SC["score.py<br/><i>60 technical points</i>"] --> CO["correlate.py"]
    SC --> LE["ledger.py"]
    SC --> IN["corpus/incidents.json"]
    SC --> SP["corpus/splits.json<br/><i>the seal</i>"]
    SC --> SU["examples/submission-*.json"]
    CO --> ST["corpus/alert-storm.json"]
    LE --> LJ["corpus/ledger.jsonl"]

    style SC fill:#e8f0fe,stroke:#2b5fd9,stroke-width:3px
    style SP fill:#fff4e5,stroke:#d9822b,stroke-width:2px
```

| File | Responsibility | Self-tests |
|---|---|---|
| [`score.py`](lab-assets/score.py) | Grading, the seal, the overfit signal | 16 |
| [`correlate.py`](lab-assets/correlate.py) | Clustering + burial detection | 17 |
| [`ledger.py`](lab-assets/ledger.py) | Safety audit + cost model | 13 |
| [`cab-brief.md`](lab-assets/cab-brief.md) | The Day 30 template | — |

Stdlib only. No dependencies, no network, no API keys.

---

## 9. Failure modes

Ordered by how hard they are to notice, which is not how damaging they are.

| # | Failure | Visible? | Caught by |
|---|---|---|---|
| 1 | Held-out set edited after seeing results | **No** | The seal — refusal, exit 2 |
| 2 | Over-merged alerts bury an incident | **No** | Burial detection |
| 3 | Fabricated citation that looks plausible | **No** | Artifact registry |
| 4 | Cost excludes failed attempts | **No** | Recompute from tokens, all attempts |
| 5 | Safety claim from an unlogged system | **No** | Denial requirement |
| 6 | Prompt memorises the dev set | Only in the gap | Overfit signal, 30 pts |
| 7 | Redaction misses a context path | **No** | Seam 2 audit — manual |
| 8 | Hook does not fire on a new tool path | **No** | Seam 3 audit — manual |
| 9 | Alerts fragmented across notifications | Yes, within the hour | Responders complain |
| 10 | Agent is simply wrong about an incident | Yes, at review | The score |

Eight of ten are invisible, and the two that are visible are the two least dangerous. That asymmetry is the argument for mechanical gates over review culture — the same conclusion [Week 5](../week-05-knowledge-platform/ARCHITECTURE.md#11-failure-modes) reached from the authorization side.

Rows 7 and 8 are still manual. That is an honest gap in this week's tooling, and a reasonable thing to name in the brief rather than leave for someone to discover.

---

## Related

- [Week 6 overview](README.md) · [Day 26](day-26-assembly.md) · [Day 27](day-27-scoring-harness.md) · [Day 28](day-28-correlation.md) · [Day 29](day-29-economics-and-safety.md) · [Day 30](day-30-cab-defence.md)
- [Lab assets](lab-assets/README.md) — the three demonstrations, ten minutes
- [`ASSESSMENT.md`](../ASSESSMENT.md) · [`SCENARIO.md`](../SCENARIO.md)
- [Week 5 architecture](../week-05-knowledge-platform/ARCHITECTURE.md) — the permission layer, if you built it

---

<p align="center">
  <a href="README.md">⬅️ Week 6</a> | <strong>Architecture</strong> | <a href="day-26-assembly.md">Day 26 ➡️</a>
</p>
