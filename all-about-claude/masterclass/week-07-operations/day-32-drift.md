# Day 32 — Drift: The Number That Never Moved

> **Artifact:** A drift watch with your own baselines, thresholds and a named owner
> **Done when:** you have watched a sealed corpus report the same score through a quarter in which the system broke.

---

## ① Why it matters

Day 27 sealed a held-out corpus so that nobody could award themselves a score. It worked. The seal held for thirteen weeks and the number it produced was 0.80 in every single one of them — including week 6, when `search-service` shipped; week 7, when INC-5082 put the wrong team on a vendor bridge; and week 8, when weekly-active engineers halved.

The corpus was not broken. It answered a question about September, accurately, in December.

> A sealed set measures a world that stopped existing on the day you sealed it. The seal is what makes the score trustworthy and it is also what makes the score stop tracking reality.

The second problem underneath it is harder: **in production you have no labels.** Nobody tells you a diagnosis was wrong. And the incidents you get wrong are, by construction, the ones where nobody has the knowledge to correct you — which is why the eight `search-service` incidents produced overrides and shrugs rather than a bug report.

---

## ② Concept brief

### Four kinds of drift, and they arrive separately

| Drift | What moved | Northwind's instance |
|---|---|---|
| **Entity** | a thing exists that the agent was never told about | `search-service`, week 6 |
| **Artifact** | citations stop resolving to what they used to | Grafana migration, week 9 |
| **Model** | the vendor updates the model under you | week 11, which is [Day 33](day-33-model-migration.md) |
| **Behaviour** | accumulated memory changes how it reasons | gradual, and the hardest to see |

They have different causes, different owners, and — the operationally important part — **different timing**. A single "is it drifting?" alarm would have merged the week-6 blind spot with the week-9 broken links and produced one confusing investigation instead of two tractable ones.

### Proxies, because you have no labels

You cannot measure accuracy in production. You can measure four things that move when accuracy moves:

```mermaid
flowchart LR
    subgraph obs["What you can see"]
        OV["override rate<br/><i>a human disagreed</i>"]
        EV["evidence resolution<br/><i>citations still real</i>"]
        TT["time to first action<br/><i>how long to believe it</i>"]
        ES["escalation rate<br/><i>it did not settle the question</i>"]
    end
    subgraph hidden["What you cannot"]
        ACC(["accuracy"])
    end
    ACC -.->|moves| OV
    ACC -.->|moves| TT
    ACC -.->|moves| ES
    AR["artifact drift"] -.->|moves| EV

    style ACC fill:#1a1a2e,color:#fff
    style obs fill:#eaf4ea,stroke:#2d7a2d
```

Each needs two things written down **before** the first alert, or the first false positive ends the practice:

- which direction counts as bad — a falling override rate is movement, not drift
- how much movement is noise, and why you chose that number

### Canaries: the only free labelled signal

A canary is a past incident with a known answer, replayed against the live system every week. It is the one place where you get ground truth without waiting for someone to notice a mistake.

Northwind ran eight. Two of them (`c7`, `c8`) route through the path `search-service` would later break.

| Week | 1–5 | **6** | **7** | 8 | **9** | 10 | 11 | 12 | 13 |
|---|---|---|---|---|---|---|---|---|---|
| Sealed set | 0.80 | 0.80 | 0.80 | 0.80 | 0.80 | 0.80 | 0.80 | 0.80 | 0.80 |
| Canaries | 8/8 | **7/8** | **6/8** | 6/8 | **5/8** | 5/8 | 6/8 | 7/8 | 8/8 |
| | | `c7` | `c8` | | `c3` | | | | |
| | | *search path* | *INC-5082* | | *panel moved* | | | | |

The canary suite reported the blind spot in week 6. INC-5082 happened in week 7. **The detection worked and the routing did not**, and those are different bugs with different owners — which is why [Day 31](day-31-first-failure.md) scores them as a separate factor.

### New entities are a cause, not a symptom

The cheapest check in this entire week is: *which services appear in production incidents that are absent from the reference material?*

It would have named `search-service` in week 6. It requires no labels, no model, and no statistics — just a set difference against `STACK.md`.

And a new service does not arrive silently. It comes with a pull request, a launch review, an announcement in Slack and an entry in the service catalogue. Every one of those is a place this check could have been a gate instead of a weekly report.

---

## ③ Guided lab (90 min)

### Step 1 — Watch a frozen number next to a breaking system

```bash
cd lab-assets
python3 drift.py --canaries
```

```
   wk   sealed set   canaries   failing
  --------------------------------------------------------
    5         0.80       8/8   -
    6         0.80       7/8   c7
    7         0.80       6/8   c7,c8
    8         0.80       6/8   c7,c8
    9         0.80       5/8   c7,c8,c3
   10         0.80       5/8   c7,c8,c3

  The sealed set reported the same number every week of the quarter.
  That is not stability. It is a frozen corpus describing a frozen world.

  First canary failure: week 6 (c7)
    c7: search timeout surfacing as checkout latency
```

The left column is the number that went in the monthly report. The right column is the number that knew.

### Step 2 — Find the drift the sealed set cannot see

```bash
python3 drift.py --proxies --baseline 1-4 --recent 6-8
```

```
  proxy                     baseline      recent
  --------------------------------------------------
  override rate                 8.1%       20.6%  DRIFT
  evidence resolution         100.0%      100.0%
  time to first action       6.1 min     8.5 min  DRIFT
  escalation rate               0.0%       12.9%  DRIFT
```

Override rate roughly tripled. Nobody filed a bug, because each individual override felt like a one-off to the person doing it. Aggregation is the whole technique.

### Step 3 — Confirm the drifts are independent

```bash
python3 drift.py --proxies --baseline 1-4 --recent 9-11
```

Now `evidence resolution` is flagged and the picture has changed shape. Run the earlier window again and note that evidence resolution was at 100% in weeks 6–8 — the blind spot and the broken links are two unrelated failures that happen to be in the same quarter.

```bash
python3 drift.py --proxies --baseline 1-4 --recent 11-13; echo "exit=$?"
```

Exit code 0. By the end of the quarter the proxies are back inside tolerance — which is a recovery claim you can make because you wrote the tolerances down in week 1, and not one you can make by looking at a chart.

### Step 4 — Run the cheapest check in the week

```bash
python3 drift.py --report | tail -8
```

```
Entities absent from the baseline window

  search-service            12 incidents

  The agent has no reference material, no dependency edge and no
  corpus entry for these. Every diagnosis involving them is a guess.
```

Twelve incidents. Eight of them ended in an override or a wrong action. This is a `set()` difference and it would have been worth more than the entire eval harness that quarter.

### Step 5 — Check that direction is handled

```bash
python3 drift.py --proxies --baseline 8 --recent 13
```

Override rate falls from 25% to 7.7%. It is reported as movement and **not** flagged as drift, because the tolerance has a direction attached. A monitor that alerts on "changed" rather than "got worse" trains people to ignore it within a month.

### Step 6 — Write your own drift watch

Open [`lab-assets/drift-watch.md`](lab-assets/drift-watch.md) and fill in your baselines from your own first four weeks. Borrowed thresholds are worse than no thresholds, because they generate alerts nobody believes.

Three things the template insists on:

1. **One named owner,** not a team. The week-7 failure happened behind a dashboard that was technically everyone's.
2. **Automatic demotions.** A rule that needs a meeting to fire will not fire in the week everyone is busy, which is reliably the week it matters.
3. **A standing agenda item:** *what changed in production this week that the agent has not been told about?* It is the only item that cannot be automated, because the answer lives in people's heads for about a week before it reaches any system you could query.

---

## ④ Enterprise hardening (45 min)

### Gate on new entities instead of reporting them

Move the Step 4 check left. When a service is added to the catalogue, fail a CI job if it has no entry in `STACK.md` and no node in the dependency graph. The agent does not need to be *good* at the new service on day one — it needs to know the service exists so it can say "I have no coverage here" instead of confidently naming the loudest neighbour.

That one sentence in the output is worth more than a better model.

### Rotate the holdout on a schedule

The Day 27 corpus stops being a holdout the moment you tune against it, which you have been doing weekly, in good faith, for thirteen weeks. [Day 33](day-33-model-migration.md) measures the damage: the incumbent scores 0.80 on the sealed set and 0.70 on a set sealed three weeks ago.

Seal twenty recent incidents monthly. Record the date and the hash. **A holdout whose sealing date you cannot state is not a holdout.**

### Keep the canary suite deliberately uneven

Eight canaries is enough if they cover different failure *shapes* — not eight variations on a bad deploy. Northwind's set includes one incident where nothing changed, one where the alerting service is not the causal service, one that cites a dashboard panel, and two that traverse a service boundary. The one that cites a panel (`c3`) is the only reason the Grafana migration was caught at all.

Add a canary for every AGENT-SEV-1 and SEV-2. That is the restoration criterion from Day 31, and it is how the suite stays uneven in the useful direction.

### Alert on the proxy, investigate with the canary

The proxies tell you *something* moved. The canaries tell you *what*. Routing them to the same alert and the same response produces an on-call engineer at 02:00 reading a chart of override rates, which is not actionable at 02:00 or arguably at any time.

Proxies belong in a weekly review. Canaries belong in a page.

### Watch the proxy that goes quiet

The failure mode of this whole apparatus is not a false alarm — it is silence. If the override rate goes to zero, the honest readings are "it became excellent" and "people stopped reading it", and the second is far more common.

Cross-check against the adoption numbers from [Day 34](day-34-adoption.md). An override rate falling while weekly-active engineers fall is not an improvement, and the drift monitor alone cannot tell you that.

---

## ⑤ Artifact & checkpoint

```bash
git add lab-assets/drift-watch.md
git commit -m "feat(ops): weekly drift watch with baselines and escalation"
```

### Done when

- [ ] `python3 drift.py --self-test` passes 13/13
- [ ] You have watched 0.80 repeat thirteen times next to a failing canary suite
- [ ] Your four proxy baselines come from your own first weeks, not this repo
- [ ] Each tolerance has a direction and a written reason
- [ ] A new-entity check runs against your service catalogue
- [ ] The canary dashboard has exactly one named owner
- [ ] Escalations demote automatically, without a meeting
- [ ] A monthly holdout rotation is scheduled, with the date and hash recorded
- [ ] You can state the difference between a proxy alert and a canary page

### Checkpoint questions

1. Why did the sealed set report 0.80 during a quarter containing an AGENT-SEV-1?
2. Why can you not measure accuracy in production, and which failures are the hardest to learn about?
3. The canaries fired in week 6 and the incident was in week 7. Which two bugs does that gap represent?
4. Why does each tolerance need a direction?
5. Why were the week-6 and week-9 drifts better treated as two findings than one?
6. A holdout you measure against weekly — what happens to it, and how fast?
7. Override rate falls to zero. Give two explanations and the measurement that separates them.

---

## 📚 Going deeper

- [`lab-assets/drift-watch.md`](lab-assets/drift-watch.md) — the weekly operating procedure
- [Day 31](day-31-first-failure.md) — the incident this canary predicted
- [Day 34](day-34-adoption.md) — why a quiet proxy may mean a departed user
- [Week 6 Day 27](../week-06-capstone/day-27-scoring-harness.md) — where the seal came from
- [Week 4 Day 19](../week-04-agents/day-19-agent-evals.md) — scoring against ground truth, when you have it

---

<p align="center">
  <a href="day-31-first-failure.md">⬅️ Day 31</a> | <strong>Day 32</strong> | <a href="day-33-model-migration.md">Day 33 ➡️</a>
</p>
