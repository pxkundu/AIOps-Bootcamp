# Day 28 — Correlation Without Burial

> **Artifact:** An alert-to-incident ratio under 4:1 with zero buried incidents
> **Done when:** you have watched a correlator post a perfect 1.00:1 ratio while hiding an entire incident.

---

## ① Why it matters

Northwind's alert-to-incident ratio is 14:1. It is on the VP's slide, it is the most legible number in [`SCENARIO.md`](../SCENARIO.md), and the capstone asks you to get it under 4:1.

It is also the most dangerous target in the rubric, because **the cheapest way to improve it is to merge more aggressively**, and aggressive merging is how you make an incident disappear.

This is the same asymmetry as Week 5's authorization work, wearing different clothes. There, an over-restrictive ACL generated a support ticket in an hour and an over-permissive one generated silence. Here, an incident split across four notifications generates an irritated comment in Slack, and an incident folded into someone else's notification generates nothing at all — until someone asks, the next morning, why the disk filled up and nobody was paged.

> Fragmentation is a noise problem. Burial is a safety problem. The ratio alone cannot tell them apart, and it moves in the *same* direction for both.

---

## ② Concept brief

### What the ratio actually measures

```
                 notifications a human receives
    ratio   =   ────────────────────────────────
                  incidents that really happened
```

With no correlation, every alert pages someone: 17 alerts for 2 incidents is 8.5:1. Perfect correlation gives one notification per incident: 1.0:1.

Now look at what that formula permits. Merge the 17 alerts into a single notification and you report **0.5:1** — a number better than perfect, achieved by telling the responder about one incident and not the other.

A ratio below 1.0 is therefore arithmetic proof of burial: you cannot send fewer notifications than there are incidents without hiding one. But the converse does not hold, and that is the trap. **A ratio of exactly 1.00:1 can also be burying an incident**, and that looks like the textbook ideal on a slide.

### The three metrics you need

| Metric | Question | Direction |
|---|---|---|
| **Ratio** | How much noise does a responder get? | Lower is better, until it isn't |
| **Buried** | Did any incident fail to get its own notification? | **Must be zero** |
| **Fragmented** | Did any incident get several notifications? | Lower is better, tolerable |

"Buried" needs a careful definition, because an incident might appear inside someone else's cluster *and* have a clean cluster of its own. The one that works:

> An incident is **buried** when no cluster is predominantly about it.

### Why time-window correlation fails

The obvious implementation chains alerts that arrive close together:

```python
if (cur["_t"] - prev["_t"]).total_seconds() <= window_s:
    current.append(cur["id"])
```

It is clean, fast, and encodes an assumption that is false: **that things happening at the same time are related.** During a busy evening at a company with five services, concurrent unrelated incidents are not an edge case. They are Tuesday.

The storm fixture makes this concrete. Two genuinely unrelated incidents overlap:

```mermaid
gantt
    title Two unrelated incidents, one 10-minute window
    dateFormat HH:mm:ss
    axisFormat %H:%M

    section INC-4533 (SEV-1)
    user-service cache collapse      :a1, 20:14:10, 60s
    gateway pool exhaustion          :a2, 20:15:05, 90s
    downstream 5xx cascade           :a3, 20:15:50, 110s
    health checks failing            :a4, 20:17:00, 165s
    late straggler                   :a5, 20:24:30, 30s

    section INC-4534 (SEV-2)
    replica-1 disk at 11%            :b1, 20:16:55, 45s
    WAL archive backlog              :b2, 20:17:40, 70s
    replication lag 212s             :b3, 20:18:50, 40s
```

The storage incident sits entirely inside the cascade's window. No amount of tuning the window separates them, because they are not separated in time — they are separated in *causality*, and time-window correlation has no access to that.

### What causal correlation adds

Link two alerts only when all three hold:

```mermaid
flowchart TB
    A["Two alerts"] --> T{"Within the<br/>time window?"}
    T -->|no| SEP(["separate"])
    T -->|yes| D{"Same service, or<br/>adjacent in the<br/>dependency graph?"}
    D -->|no| SEP
    D -->|yes| F{"Compatible<br/>metric families?"}
    F -->|no| SEP
    F -->|yes| LINK(["same incident"])

    style LINK fill:#eaf4ea,stroke:#2d7a2d,stroke-width:2px
    style SEP fill:#f4f4f4,stroke:#888
    style F fill:#fff4e5,stroke:#d9822b,stroke-width:2px
```

The third condition is the one doing the work here. A disk filling up is not downstream of a latency spike, so storage alerts do not join a latency cascade:

```python
FAMILY_GROUPS = {
    "cache": "cascade", "saturation": "cascade",
    "availability": "cascade", "latency": "cascade",
    "storage": "storage",
}
```

Five lines of domain knowledge, and they are what keeps INC-4534 visible.

---

## ③ Guided lab (90 min)

### Step 1 — See all three strategies at once

```bash
cd lab-assets
python3 correlate.py --compare
```

```
Alert storm: alert-storm.json   window=300s   target ratio <4.0:1

  none — every alert pages someone (today)
    17 alerts -> 17 notification(s) for 2 real incident(s)
    ratio          8.50:1
    buried         0
    fragmented     2  INC-4533, INC-4534 (+15 extra page(s))

  window — merge anything within the window
    17 alerts -> 2 notification(s) for 2 real incident(s)
    ratio          1.00:1
    buried         1  INC-4534
    fragmented     1  INC-4533 (+1 extra page(s))

  causal — time + dependency + metric family
    17 alerts -> 3 notification(s) for 2 real incident(s)
    ratio          1.50:1
    buried         0
    fragmented     1  INC-4533 (+1 extra page(s))
```

Sit with the middle row for a moment. **It has the best ratio in the table.** If the rubric said "get under 4:1" and nothing else, it wins — a 14:1 problem reduced to 1.00:1, which is the number you would put on the slide in bold.

And it is the only strategy that lost an incident.

### Step 2 — Find out what was lost

```bash
python3 correlate.py --strategy window --verbose
```

```
    cluster 1: 16 alerts  [INC-4533x13, INC-4534x3]  <-- OVER-MERGED
      a01 a02 a03 a04 a05 a06 a07 a08 a09 a10 a11 a12 a13 b01 b02 b03
    cluster 2:  1 alerts  [INC-4533x1]
      a14
```

Sixteen alerts in one notification. Thirteen of them describe a gateway falling over; three describe a database replica running out of disk. The responder opens the page titled *"api-gateway: 94% 5xx"*, works the cascade, resolves it, closes the notification.

`replica-1` still has eleven percent disk free and a stalled WAL archiver. Nobody was told.

### Step 3 — Watch the gate make the right call

```bash
python3 correlate.py --strategy window; echo "exit=$?"
```

```
CORRELATION GATE FAILED  (buried INC-4534)
exit=1
```

The gate fails a strategy whose headline metric beat the target by 4x. That is the behaviour you want, and it only exists because the gate measures something the headline cannot see.

### Step 4 — Earn the number instead

```bash
python3 correlate.py --strategy causal; echo "exit=$?"
```

```
CORRELATION GATE PASSED  (1.50:1, nothing buried)
exit=0
```

1.50:1 is a worse ratio than the window strategy's 1.00:1 and a strictly better outcome. Both incidents surfaced; the cost was one extra page for the INC-4533 straggler that arrived six minutes after the rest.

**That trade is the entire result.** When you present this on Day 30, present it in that order: here is the number, here is the worse number I could have reported, here is why I did not.

### Step 5 — Probe where it breaks

Correlation quality depends on a window you chose. Test the sensitivity:

```bash
for w in 60 120 300 600 900; do
  printf "window=%4ss  " $w
  python3 correlate.py --strategy causal --window $w --json \
    | python3 -c "import json,sys; d=json.load(sys.stdin); print(f\"ratio {d['ratio']:.2f}:1  buried {len(d['buried'])}  clusters {d['clusters']}\")"
done
```

Note where burial starts, and set your production window with real margin below it. A parameter tuned to sit exactly on the edge of correct is a parameter someone will nudge for latency in six months, which is the Week 5 lesson about fetch width arriving in a new costume.

### Step 6 — Write the metric into your own system

Three requirements for the correlation metric you ship:

1. It reports **buried alongside ratio**, always, on the same line. A metric that can be quoted without its safety counterpart will be.
2. The gate **fails on burial regardless of ratio**.
3. Ground truth for burial comes from incident review, not from the correlator. Deriving "what should have been separate" from the thing that merged them is the self-referential trap from Week 5.

---

## ④ Enterprise hardening (45 min)

### Measure burial in production, where you have no labels

The fixture has ground truth. Production does not. Three proxies that work:

- **Post-hoc review.** When an incident is found late, check whether its alerts were inside a cluster for something else. This is the only direct measurement, and it is retrospective.
- **Cluster heterogeneity.** A cluster spanning unrelated metric families or disconnected services is a burial candidate. Alert on it.
- **Reopen rate.** A resolved notification whose underlying alerts keep firing often means two incidents went in and one came out.

### Never collapse severity across a merge

If a SEV-2 is merged into a SEV-1's notification, the SEV-2 inherits a response plan written for something else and is marked resolved when the SEV-1 is. Keep per-incident severity inside the cluster, and surface the set.

### Make the ratio un-gameable by construction

The strongest version of today's lesson is organisational rather than technical: **do not put the ratio on a dashboard by itself.** A number on a wall gets optimised, and this one has a cheap, dangerous optimisation. Ship it as a pair — `ratio 1.50:1 · 0 buried` — in every report, every slide, every alert.

### Keep a known-concurrent fixture in CI

The storm fixture earns its place because it contains two overlapping incidents. Most hand-built alert fixtures contain one, which means they cannot detect over-merging at all — every merge is correct when there is only one right answer.

Add a second concurrent incident to your real fixtures. If your correlator has never been shown two things happening at once, you do not know how it behaves on the night that matters.

---

## ⑤ Artifact & checkpoint

```bash
git add lab-assets/correlate.py lab-assets/corpus/alert-storm.json
git commit -m "feat(capstone): causal correlation with burial detection"
```

### Done when

- [ ] `python3 correlate.py --self-test` passes 17/17
- [ ] You ran `--compare` and can explain why the best ratio is the worst strategy
- [ ] Your correlator reports buried and fragmented next to the ratio
- [ ] The gate fails on burial **regardless** of ratio
- [ ] You probed window sensitivity and know where burial begins
- [ ] Your production window sits well clear of that edge
- [ ] Your real fixtures contain at least one pair of concurrent incidents
- [ ] Severity is preserved per incident across a merge

### Checkpoint questions

1. Why is a ratio below 1.00:1 proof of burial, and why does 1.00:1 prove nothing?
2. Why can no choice of time window separate INC-4533 from INC-4534?
3. Which of the three conditions in causal linking is load-bearing for this fixture, and why?
4. How would you detect burial in production, with no ground-truth labels?
5. Why is 1.50:1 with zero buried a better answer than 1.00:1 with one buried, and how do you say that to a VP looking at a slide?
6. What does a fixture containing only one incident fail to test?

---

## 📚 Going deeper

- [Week 4 Day 17](../week-04-agents/day-17-multi-agent.md) — INC-4502, where the alerting service is not the causal one
- [Week 5 Day 25](../week-05-knowledge-platform/day-25-governance-and-leak-gate.md) — the self-referential test trap, same shape
- [`SCENARIO.md`](../SCENARIO.md) — where 14:1 comes from

---

<p align="center">
  <a href="day-27-scoring-harness.md">⬅️ Day 27</a> | <strong>Day 28</strong> | <a href="day-29-economics-and-safety.md">Day 29 ➡️</a>
</p>
