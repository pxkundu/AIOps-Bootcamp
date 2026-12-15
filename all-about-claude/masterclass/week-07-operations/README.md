# Week 7 — Day Two: The First Ninety Days in Production

> *Six weeks built a system and proved things about it. This week finds out what those proofs were worth once the fixtures started moving.*

> **Interactive week page:** **[Open Week 7 in your browser →](https://pxkundu.github.io/AIOps-Bootcamp/all-about-claude/masterclass/week-07-operations/)** — day-by-day index, lab-asset tour and a progress tracker.
> No server needed offline either: open [`index.html`](index.html) from this folder.

---

## What changes this week

[Week 6](../week-06-capstone/README.md) closed with a scope note that was easy to skim past:

> *This week grades a simulation. The corpus is synthetic, the ledger is a fixture, and the change advisory board is you and two colleagues in a room for forty minutes.*

The board said yes. This week is the ninety days that followed, and every one of those fixtures becomes a thing that moves on its own:

| Week 6 | Week 7 |
|---|---|
| A sealed corpus | A sealed corpus describing a world that no longer exists |
| A ledger you wrote | A ledger with an unapproved mutation in it |
| A CAB of three colleagues | 180 engineers, 23 of whom quietly stop showing up |
| A model you qualified | A model with a retirement date |
| A score you earned | A budget approved for **one quarter** — and the quarter is over |

Nothing here is about making the agent better. Every day is about a system that was correct on the day it shipped and is now, by degrees, wrong.

---

## The one idea this week turns on

> **Everything that threatened the programme sat outside the agent.**

The capability held. It diagnosed 164 incidents at $2.17 each with an auditable safety trail, and when it failed in week 7 the cause was a *coverage* gap — a service nobody had told it about — rather than a reasoning failure.

What nearly ended it:

```mermaid
flowchart LR
    subgraph IN["Inside the agent — fine"]
        direction TB
        A1["94s to a diagnosis"]
        A2["citations that resolve"]
        A3["$2.17 per incident"]
        A4["zero PCI leaks"]
    end
    subgraph OUT["Outside it — nearly fatal"]
        direction TB
        B1["a canary dashboard<br/>with no owner"]
        B2["a holdout that was<br/>true in September"]
        B3["23 engineers who<br/>stopped, silently"]
        B4["two days a week of<br/>somebody's calendar"]
    end
    IN --> OUT

    style IN fill:#eaf4ea,stroke:#2d7a2d,stroke-width:2px
    style OUT fill:#fde8e8,stroke:#c23030,stroke-width:2px
```

Each of those four has a day. None of them is fixed by a better model, and three of them are invisible to every metric Weeks 1–6 built.

---

## 🎯 What you will build

```
                   ┌──────────────────────────────────┐
  Day 35           │  The renewal: 0.81x, said out     │
                   │  loud, plus three kill criteria   │
                   └───────────────┬──────────────────┘
                   ┌───────────────┴──────────────────┐
  Day 34           │  Installed 94% · used 40%        │
                   │  trusted — a third number        │
                   └───────────────┬──────────────────┘
                   ┌───────────────┴──────────────────┐
  Day 33           │  The model moved. Re-qualify      │
                   │  tier by tier, not all at once    │
                   └───────────────┬──────────────────┘
                   ┌───────────────┴──────────────────┐
  Day 32           │  Drift, with no labels            │  ← the hard part
                   │  and a canary that knew first     │
                   └───────────────┬──────────────────┘
                   ┌───────────────┴──────────────────┐
  Day 31           │  INC-5082: confident, cited,      │
                   │  wrong, and acted on              │
                   └──────────────────────────────────┘
```

| Day | Title | Artifact |
|---|---|---|
| **31** | [The Night It Was Wrong](day-31-first-failure.md) | An agent postmortem and a written tier demotion |
| **32** | [Drift: The Number That Never Moved](day-32-drift.md) | A drift watch with your own baselines and an owner |
| **33** | [The Model Underneath You Moved](day-33-model-migration.md) | A re-qualification record that grants tiers separately |
| **34** | [Installed Is Not Used](day-34-adoption.md) | An adoption report, and three interviews with people who left |
| **35** | [The Renewal](day-35-quarterly-review.md) | A quarterly review that states the honest return first |

---

## The quarter, as a timeline

Thirteen weeks, 164 incidents, one thing going wrong and everything else a consequence of it.

| Week | What happens | Which day works it |
|---|---|---|
| 1–5 | Honeymoon. Override rate 8%, canaries 8/8, weekly-active climbs to 53% | — |
| **6** | `search-service` ships. Canary `c7` goes red. Nobody looks | [32](day-32-drift.md) |
| **7** | **INC-5082** — a confident, fully-cited, wrong diagnosis is acted on inside a PCI change freeze | [31](day-31-first-failure.md) |
| **8** | Demoted to shadow. Weekly-active halves to 26%. The platform team leaves | [31](day-31-first-failure.md), [34](day-34-adoption.md) |
| 9–10 | A Grafana migration breaks citation links — a second, unrelated drift | [32](day-32-drift.md) |
| **11** | A new model ships; the incumbent gets a retirement date | [33](day-33-model-migration.md) |
| 12–13 | Recovery to 40% active: most of the drop, none of the peak | [34](day-34-adoption.md) |
| **End** | The budget was approved for one quarter | [35](day-35-quarterly-review.md) |

The whole week turns on one fact: **the sealed corpus from Day 27 reported 0.80 accuracy in every single one of those thirteen weeks.**

---

## 🧪 Lab assets

Five stdlib-only tools over one quarter of synthetic telemetry. No dependencies, no network, no API keys. [Full tour →](lab-assets/README.md)

```bash
cd lab-assets
python3 incident.py  --self-test     # 18 assertions
python3 drift.py     --self-test     # 13 assertions
python3 requalify.py --self-test     # 19 assertions
python3 adoption.py  --self-test     # 19 assertions
python3 qbr.py       --self-test     # 23 assertions
```

| Tool | Answers |
|---|---|
| `incident.py` | How wrong was it, and where should it run tonight? |
| `drift.py` | Is it still as good as it was? |
| `requalify.py` | Can the new model have the auto tier? |
| `adoption.py` | Is anyone actually using it? |
| `qbr.py` | Was it worth it, and should it continue? |

### Five minutes, if you only have five

```bash
python3 drift.py --canaries        # 0.80, thirteen times, next to a failing suite
python3 qbr.py --launch            # 72x and 0.8x from the same quarter
```

---

## 📐 Architecture

[`ARCHITECTURE.md`](ARCHITECTURE.md) — how the Day-2 loop composes, where each control sits, and the four decay paths that run underneath a system nobody is changing.

---

## ✅ What you walk out with

- An **agent postmortem** that distinguishes the severity of the outage from the severity of the error
- A **demotion** you wrote yourself, with restoration criteria someone else can check
- A **drift watch** with baselines from your own data, directions on every tolerance, and one named owner
- A **re-qualification record** that grants tiers separately and refuses to claim what its sample size cannot support
- An **adoption report** separating installed from used from trusted, plus interviews with the people who stopped
- A **quarterly review** that leads with a number below 1.0x and asks for renewal anyway

---

## ⚠️ The honest scope note

This week runs on a synthetic quarter. The telemetry is generated, the engineers are integers in a JSONL file, and nobody's budget was actually at risk.

What transfers is not the quarter — it is the **set of questions**, and the fact that four of them have no owner in most deployments: who reads the canary board, when does the holdout get rotated, who notices a team that stopped, and how many hours a week is somebody spending to keep the reference material true.

Point those at your own system and the answers will be worse than you expect. The last one usually is.

---

<p align="center">
  <a href="../week-06-capstone/day-30-cab-defence.md">⬅️ Week 6</a> | <strong>Week 7</strong> | <a href="ARCHITECTURE.md">📐 Architecture</a> | <a href="day-31-first-failure.md">Day 31 ➡️</a>
</p>
