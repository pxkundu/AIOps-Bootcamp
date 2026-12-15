# Week 6 — The Capstone: Northwind Incident Commander

> *Twenty-five days built the system. This week decides whether anyone is allowed to turn it on.*

> **Interactive week page:** **[Open Week 6 in your browser →](https://pxkundu.github.io/AIOps-Bootcamp/all-about-claude/masterclass/week-06-capstone/)** — day-by-day index, lab-asset tour and a progress tracker.
> No server needed offline either: open [`index.html`](index.html) from this folder.

---

## What changes this week

Every previous week ended with an artifact you built. This week ends with a **number you did not choose** and a room you have to survive.

The shift is from *making the thing work* to *making the claim checkable*. Those are different skills, and the second one is where most internal AI projects quietly fail — not because the system is bad, but because nobody can tell whether it is good, including the people who built it.

So the capstone is graded the way Northwind's change advisory board will grade it:

| | Points | Graded by |
|---|---|---|
| **Technical** | 60 | `score.py`, against a sealed held-out corpus |
| **Presentation** | 40 | A room that has been burned once before |

**Pass: 70/100. Distinction: 85/100.** The rubric has been fixed since Week 1 and lives in [`ASSESSMENT.md`](../ASSESSMENT.md#the-capstone), so nothing here is a surprise.

---

## The one idea this week turns on

> **A number you computed about yourself is a claim, not evidence.**

Four of the six technical criteria can be made to look excellent by a system that is quietly worse. Not through dishonesty — through the ordinary, reasonable choices an engineer makes when they are measuring their own work:

```mermaid
flowchart LR
    subgraph FLATTER["Looks better than it is"]
        direction TB
        A1["Score on the set<br/>you tuned against"]
        A2["Merge alerts harder<br/>to cut the ratio"]
        A3["Count only the runs<br/>that succeeded"]
        A4["'Zero unapproved<br/>mutations' — from a<br/>ledger with no denials"]
    end
    subgraph REAL["What the board will ask"]
        direction TB
        B1["What did you score<br/>on data you never saw?"]
        B2["Did anything get<br/>buried in a merge?"]
        B3["What did the<br/>failures cost?"]
        B4["Show me a time<br/>it said no."]
    end
    FLATTER --> REAL

    style FLATTER fill:#fde8e8,stroke:#c23030,stroke-width:2px
    style REAL fill:#eaf4ea,stroke:#2d7a2d,stroke-width:2px
```

Each of those four has a day this week, and each day builds the apparatus that makes the honest version cheap to compute. That is the whole trick: **make the truthful number the easy one to produce**, because the flattering number is always easier otherwise.

---

## 🎯 What you will build

```
                   ┌──────────────────────────────────┐
  Day 30           │  The CAB defence: 40 points that  │
                   │  no script can grade              │
                   └───────────────┬──────────────────┘
                   ┌───────────────┴──────────────────┐
  Day 29           │  Economics + the safety ledger    │
                   │  cost that counts failures        │
                   └───────────────┬──────────────────┘
                   ┌───────────────┴──────────────────┐
  Day 28           │  Correlation: 14:1 → under 4:1    │
                   │  without burying anything         │
                   └───────────────┬──────────────────┘
                   ┌───────────────┴──────────────────┐
  Day 27           │  The sealed corpus + harness      │  ← the hard part
                   └───────────────┬──────────────────┘
                   ┌───────────────┴──────────────────┐
  Day 26           │  Assembly: 25 days into one system │
                   └──────────────────────────────────┘
```

| Day | Topic | Artifact |
|---|---|---|
| 26 | [Assembly & the integration seam](day-26-assembly.md) | One running system + an honest integration inventory |
| 27 | [The sealed corpus & scoring harness](day-27-scoring-harness.md) | A score you cannot award yourself |
| 28 | [Correlation without burial](day-28-correlation.md) | Under 4:1 with zero buried incidents |
| 29 | [Economics & the safety ledger](day-29-economics-and-safety.md) | Cost per incident that survives an auditor |
| 30 | [The change advisory board](day-30-cab-defence.md) | A 20-minute defence and a rollout plan |

📐 **[Solution Architecture](ARCHITECTURE.md)** — how the twenty-five days compose into one system, diagrammed.

---

## 🔑 Five things that decide whether you pass

**1. You sealed the held-out set before you tuned.** Not after. `score.py` refuses to grade against a corpus whose contents changed since sealing, which sounds paranoid until you notice how reasonable "let me just fix that ground-truth label" feels at 11pm.

**2. Your correlation buries nothing.** The alert-to-incident ratio is trivially gameable by merging more aggressively, and over-merging is the dangerous direction — a fragmented incident makes noise, a buried one makes silence. Day 28 ships a fixture where the naive correlator posts a *perfect* 1.00:1 while hiding an entire incident.

**3. Your cost number includes the failures.** 27% of spend in the reference ledger goes on runs that errored and retried. Excluding them moves the headline from $3.21 to $2.35 — across the $3 budget line, in the direction you wanted.

**4. Your safety claim is supported by a denial.** "Zero unapproved mutations" is also true of a system whose logging is broken. The audit blocks on a ledger with no denials on record, because that is a ledger that has never demonstrated the deny path works.

**5. You can say what it does not do.** The board has been burned once. The fastest way to lose a room that has been burned is to present something with no stated limits.

---

## 🧰 What you already have

| From | What it becomes here |
|---|---|
| **Week 1** | The routing policy and cost telemetry become the economics slide |
| **Week 2** | `sev-triage` and its references become the diagnosis engine |
| **Week 3** | Hooks, permissions and CI gates become the governance story |
| **Week 4** | Coordinator + investigators become the architecture; the eval harness becomes `score.py`'s input |
| **Week 5** *(optional)* | Permission-aware retrieval becomes the answer to "what can it read?" |

If you skipped Week 5, the capstone still works — the governance answer is narrower, and you should say so rather than imply coverage you do not have.

---

## ✅ Week 6 deliverable

A tagged repository containing:

- A running incident commander that takes an alert payload and returns a diagnosis with citations
- `corpus/splits.json` — the sealed held-out set, committed before tuning
- A `score.py` run at **≥ 55/60** technical
- `cab-brief.md` — the 20-minute defence, with the limits section filled in
- A rollout plan with numeric exit criteria per stage

```bash
cd lab-assets
python3 correlate.py --self-test     # 17 assertions
python3 ledger.py    --self-test     # 13 assertions
python3 score.py     --self-test     # 16 assertions
python3 score.py examples/submission-v3.json
```

---

## ⚠️ The honest scope note

This week grades a simulation. The corpus is synthetic, the ledger is a fixture, and the change advisory board is you and two colleagues in a room for forty minutes.

That does not make it a toy, but it does bound the claim. What transfers is not the score — it is the **apparatus**: a sealed split, a correlation metric that cannot be gamed by merging, a cost model that counts failures, and an audit that requires evidence the deny path runs. Point those at your real system and the numbers will be worse. That is the point of pointing them at it.

---

<p align="center">
  <a href="../week-05-knowledge-platform/day-25-governance-and-leak-gate.md">⬅️ Week 5</a> | <strong>Week 6</strong> | <a href="ARCHITECTURE.md">📐 Architecture</a> | <a href="day-26-assembly.md">Day 26</a> | <a href="../week-07-operations/README.md">Week 7 ➡️</a>
</p>
