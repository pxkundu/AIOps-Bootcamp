# Day 35 — The Renewal

> **Artifact:** A quarterly review that states the honest return first, and three kill criteria written while the answer is still hypothetical
> **Done when:** you have presented a number below 1.0x and asked for renewal anyway, on grounds a CFO can check.

---

## ① Why it matters

[`SCENARIO.md`](../SCENARIO.md) has said the same thing since Day 1 and it was easy to read past: **$4,000 a month, approved for one quarter.**

The quarter is over. This is the renewal conversation, and it is a different genre from [Day 30](../week-06-capstone/day-30-cab-defence.md)'s change advisory board. The CAB asked whether it was safe. This room asks whether it was worth it, and the honest answer is not the one on the slide.

The flattering number is **72x**. It is this quarter's benefit divided by the model bill for incident runs — $356, about four engineer-hours. Every exclusion that produces it is defensible in isolation, and the result is off by a factor of eighty-six.

The number that survives contact with a CFO is **0.81x**. The programme did not pay for itself in its first quarter.

> Today is about being the person who says that first. Not because candour is a virtue, but because next quarter you will need to be believed about something uncomfortable, and this is where that credit is earned.

---

## ② Concept brief

### The largest cost is not on the invoice

```mermaid
flowchart LR
    subgraph invoice["On the model invoice"]
        M1["incident runs<br/><b>$356</b>"]
        M2["evals + canaries<br/><b>$410</b>"]
    end
    subgraph hidden["Not on any invoice"]
        P1["platform maintenance<br/>208 h · <b>$19,760</b>"]
        P2["eval harness upkeep<br/>46 h · <b>$4,370</b>"]
        P3["agent on-call<br/>31 h · <b>$2,945</b>"]
        P4["the week-7 incident<br/>27 h · <b>$2,584</b>"]
    end

    style hidden fill:#fde8e8,stroke:#c23030,stroke-width:2px
    style invoice fill:#eaf4ea,stroke:#2d7a2d
```

Engineer time is **83x** the incident model spend. The budget conversation was about tokens; the quarter was about $29,659 of people, and nobody approved that line because nobody put it on a slide.

The single largest item is 0.4 FTE keeping skills, reference files and `STACK.md` true — which is to say, keeping [Day 32](day-32-drift.md)'s entity drift from happening again. That work is invisible, unglamorous, and the thing the renewal is actually a bet on.

### Scope is as easy to get wrong as arithmetic

Northwind also spent **$8,980** on interactive Claude Code usage across 180 engineers: code review, tests, docs. Same invoice, same budget line.

It is not this programme's cost. Charging it here while counting none of its benefit is the same error as the 72x, pointed the other way — and it is the one an honest person makes, because it feels conservative.

Say where it is accounted for instead. "Conservative" is not a synonym for "correct".

### Sort benefits by how hard they are to argue with

| | Claim | Value | Who could dispute it |
|---|---|---|---|
| **Measured** | diagnosis time, 164 incidents, 47 → 11 min | $9,247 | nobody — it is in the run log, against a baseline that predates the project |
| **Arguable** | postmortem time, 4h → 50min, counted only on the 31% written before | $15,310 | the denominator is a choice; state it |
| **Claimed** | repeat incidents 38% → 24% | $8,289 | the platform also matured and two runbooks landed |

Presenting these in descending size is the instinct. Presenting them in descending *defensibility* is what makes the third one survive, because by the time you reach it the room has watched you discount your own numbers twice.

### A quality improvement that costs money

Postmortem completion went from 31% to 88%. That is the metric [`SCENARIO.md`](../SCENARIO.md) set a target for and it was beaten.

It is also **not a saving**. The 50 postmortems that were being written anyway now take 50 minutes instead of 4 hours, and that is $15,310 of real recovered time. The other 93 are new work: 78 hours, $7,371, in the cost column.

```mermaid
flowchart TB
    B["164 incidents"]
    B --> W["50 would have been<br/>written anyway"]
    B --> N["93 would not"]
    W --> S["4h → 50min<br/><b>+$15,310 saved</b>"]
    N --> C["50min each, new work<br/><b>−$7,371 spent</b>"]

    style S fill:#eaf4ea,stroke:#2d7a2d
    style C fill:#fde8e8,stroke:#c23030
```

Both halves are true, and putting the second one in yourself is the fastest way to be believed about everything else in the deck.

### The decision is about next quarter, not this one

| | cost | benefit | ratio |
|---|---|---|---|
| This quarter | $30,425 | $25,475 | **0.84x** |
| Next, at 0.2 FTE maintenance | $16,441 | $25,475 | **1.55x** |

Most of this quarter's maintenance built things that now exist: canary routing, the dependency graph, the week-8 recovery, `search-service` in `STACK.md`. None of that recurs — and some of it had better not.

So the ask is not "it worked, give us more." It is: **the quarter lost money, here is why most of that is non-recurring, and renewal is a bet on one number.** Then you name the number and agree to report it monthly.

---

## ③ Guided lab (90 min)

### Step 1 — Build the flattering number yourself

```bash
cd lab-assets
python3 qbr.py --launch
```

```
  incident model spend      $      356    71.6x   the line the budget named
  + evals and canaries      $      766    33.3x   the cost of knowing it works
  + agent on-call           $    3,711     6.9x   someone carries this pager
  + the week-7 incident     $    6,295     4.0x   a cost of the system, not an accident
  + eval harness upkeep     $   10,665     2.4x   the harness does not maintain itself
  + platform maintenance    $   30,425     0.8x   0.4 FTE keeping it true
```

Note which line does the damage. Everything above platform maintenance still leaves a 2.4x quarter. The programme is not sunk by model spend, by the incident, or by the on-call rota — it is sunk by somebody spending two days a week keeping the reference material true, which is the one line that appeared in no proposal.

### Step 2 — Count the costs

```bash
python3 qbr.py --costs
```

Read the last block carefully — the $8,980 of interactive usage that is deliberately **not** charged here. Decide whether you agree. If you charge it, you must find and count its benefits, and nobody in this program measured them.

### Step 3 — Grade the benefits

```bash
python3 qbr.py --benefits
```

```
  MEASURED — from the run log, against a pre-existing baseline
    diagnosis time   164 incidents, 47 min -> 11 min
                           97 h   $    9,247

  ARGUABLE — real, but the denominator is a choice
    postmortems      4.0 h -> 0.83 h each, counted only on the
                     31% that were being written before
                          161 h   $   15,310

    The other 93 postmortems are now written and were
    not before. That is worth having and it is not a saving —
    it is 78 hours of new work, $7,371, and it
    belongs in the cost column.
```

### Step 4 — Get the verdict

```bash
python3 qbr.py --verdict
```

```
  net, strict               $    -5,868   0.81x
  net, full                 $    -4,950   0.84x

  Next quarter at steady-state maintenance (165 h)
  projected net             $     9,034   1.55x

  >>> RENEW, NARROWED
```

### Step 5 — Find the number the renewal turns on

Change one input and watch the recommendation flip:

```bash
python3 -c "
import json, pathlib
d = json.loads(pathlib.Path('fixtures/overheads.json').read_text())
d['engineer_time_hours']['platform_maintenance'] = 80
pathlib.Path('/tmp/oh.json').write_text(json.dumps(d))
"
python3 qbr.py --overheads /tmp/oh.json --verdict | head -12
```

`EXPAND`, at 1.34x, on a single changed number — and that number is a person's calendar, not a model's capability.

This is the most useful thing in the week. The thing determining whether your programme survives is not accuracy, cost per incident, or adoption. It is how many hours a week someone spends keeping the reference material true, and nothing in Weeks 1–6 measured it.

### Step 6 — Write the brief

Fill in [`lab-assets/qbr-brief.md`](lab-assets/qbr-brief.md). Section 0 is three sentences and you write it last:

1. the honest return
2. what it would be at steady state
3. the ask

If you cannot say the first clause out loud in a dry run, you are not ready — and someone will find it in week two of next quarter, when it is a discovery rather than a disclosure.

### Step 7 — Write the kill criteria

Section 6, and the hardest part of the day.

```
  1. A second unapproved production mutation traceable to a diagnosis.
  2. Steady-state maintenance above 0.4 FTE for two consecutive quarters.
  3. Weekly-active below 25% for a full quarter.
```

Write them while the answer is still hypothetical. In the quarter where one of them fires, every person in the room will have a reason why this particular case is different, and they will all be sincere.

**The criteria are not for the agent. They are for you.**

---

## ④ Enterprise hardening (45 min)

### Report the maintenance line monthly, not quarterly

It is the variable the renewal turns on, and a quarterly cadence means you discover the overrun eleven weeks after it starts. Put the hours in the same weekly review as the [Day 32](day-32-drift.md) canary board — the two are causally linked, because unmaintained reference material is what entity drift *is*.

### Attach every condition to a measurement that already exists

A condition requiring new instrumentation will be reported for two months and then quietly stop. All four of Northwind's conditions read off things that are already being collected: maintenance hours from timesheets, canary pass rate from the weekly board, weekly-active from the adoption funnel, AGENT-SEV-1 count from the incident process.

If a condition needs a new dashboard, either build it before the review or choose a different condition.

### Expect the baseline to be challenged

The 47-minute diagnosis baseline comes from `SCENARIO.md` and predates the project, which is precisely why it is usable — you did not choose it to make yourself look good. Say that explicitly. The first question from a sceptical finance partner is "compared to what?", and "a number that was on your VP's slide before I arrived" is the strongest available answer.

Never re-baseline mid-programme. If the baseline genuinely was wrong, report both numbers and let the room pick.

### Separate the capability result from the product result

Weeks 1–6 produced a capability that works: it diagnoses incidents in 94 seconds with resolving citations and has an auditable safety record. That is true and it is not the same claim as "engineers rely on it", which is 40% weekly-active and falling short of its own peak.

Conflating them is how a technically successful programme gets cancelled by a room that never understood which claim was being made. State both.

### Decide what you would do with less, not more

Every renewal deck ends with an expansion ask. The more useful exercise is to answer the question that is actually coming: *what would you cut if we halved this?*

Having an answer signals that you understand the cost structure, and it means the halving — if it happens — is designed by you rather than by someone reading a spreadsheet in February.

---

## ⑤ Artifact & checkpoint

```bash
git add lab-assets/qbr-brief.md
git commit -m "docs(ops): Q4 quarterly review — renew, narrowed"
```

### Done when

- [ ] `python3 qbr.py --self-test` passes 23/23
- [ ] You built the flattering number yourself and know which line does the damage
- [ ] Your cost table includes engineer time, and it is the largest entry
- [ ] Spend that belongs to another programme is excluded, and you said where it is counted
- [ ] Benefits are sorted by defensibility, not by size
- [ ] At least one quality improvement is shown as a cost
- [ ] The honest return appears in the first thirty seconds
- [ ] Four conditions, each a number read off an existing measurement
- [ ] Three kill criteria, written before they were needed
- [ ] You can answer "what would you cut if we halved this?"

### Checkpoint questions

1. How is 72x constructed, and which single exclusion does most of the work?
2. Why is excluding the $8,980 of interactive usage the correct call, and what makes it dangerous?
3. Why sort benefits by defensibility rather than by size?
4. Postmortem completion rose from 31% to 88%. Which part is a saving and which part is a cost?
5. The quarter returned 0.81x and the recommendation is renewal. What exactly is the bet?
6. Why must the 47-minute baseline not be revised mid-programme?
7. Why are the kill criteria written now rather than when one of them fires?

---

## 🎓 Week 7 complete — and the thing that actually decides

Six weeks built a system and proved things about it. This week ran it for ninety days, and the ranking came out wrong in an instructive way.

The capability held up. It diagnosed 164 incidents at $2.17 each with an auditable trail, and on the night it failed the failure was a *coverage* gap rather than a reasoning one — it could not see a service nobody had told it about.

Everything that actually threatened the programme sat outside the agent:

- a dashboard nobody owned, which had the answer a week early
- a corpus that was sealed, correct, and describing September
- twenty-three engineers who stopped showing up, which is not an incident and therefore has no record
- two days a week of somebody's calendar, which is the number the renewal turns on

Week 6 ended by saying that the part that looks like the product is rarely the part that decides whether it ships. Ninety days of production says something narrower and more useful: **the part that looks like the product is rarely the part that decides whether it stays.**

---

## 📚 Going deeper

- [`lab-assets/qbr-brief.md`](lab-assets/qbr-brief.md) — the presentation template
- [Day 34](day-34-adoption.md) — the adoption numbers this defends
- [Week 6 Day 29](../week-06-capstone/day-29-economics-and-safety.md) — the cost model this extends
- [Week 6 Day 30](../week-06-capstone/day-30-cab-defence.md) — the other audience, and why it needed a different deck
- [Week 1 Day 5](../week-01-foundations/day-05-telemetry-roi.md) — the dashboard that should have been reporting this all along

---

<p align="center">
  <a href="day-34-adoption.md">⬅️ Day 34</a> | <strong>Day 35</strong> | <a href="README.md">Week 7 ➡️</a>
</p>
