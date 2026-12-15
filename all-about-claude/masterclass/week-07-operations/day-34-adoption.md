# Day 34 — Installed Is Not Used

> **Artifact:** An adoption report that separates installed from used from trusted, and three interviews with people who stopped
> **Done when:** you can name the team that left, say why, and show that the company average could never have told you.

---

## ① Why it matters

The number that reaches the VP's slide is **94%** — the share of Northwind's 180 engineers with the plugin installed. It is true, it is the result of [Day 14](../week-03-plugins-mcp/day-14-private-marketplace.md)'s one-command install plus a line in the onboarding checklist, and it is the least informative true number available.

Three other numbers describe the same quarter:

| | | |
|---|---|---|
| **94%** | installed | a decision someone made once |
| **40%** | active in the final week | a decision they make every week |
| **92%** | of invocations accepted | a decision they make every time |

Each stage loses more than half of the previous one. The losses have different causes and different fixes, and **only the third has anything to do with whether the agent is any good.**

> Capability and adoption are independent variables, and five weeks of this program were spent on the first one. Today is the first time the second is measured.

---

## ② Concept brief

### The funnel, and where the ROI claim actually sits

```mermaid
flowchart TB
    E["180 engineers<br/><i>the budget's denominator</i>"]
    I["169 installed · 94%<br/><i>onboarding did this</i>"]
    A["72 active this week · 40%<br/><i>a weekly decision</i>"]
    C["179 of 194 invocations accepted · 92%<br/><i>the only quality signal</i>"]

    E --> I --> A --> C

    style I fill:#eaf4ea,stroke:#2d7a2d
    style A fill:#fff4e5,stroke:#d9822b
    style C fill:#e8f0fe,stroke:#2b5fd9,stroke-width:2px
```

[Day 35](day-35-quarterly-review.md)'s return calculation multiplies a per-incident saving by incidents handled. That rests on the bottom box. The top box is what gets reported.

### Trust is asymmetric

Weekly-active engineers peaked at 95 in week 5. The week after INC-5082 it was 46. By week 13 it had recovered to 72.

```mermaid
flowchart LR
    P["week 5<br/><b>95</b> active"] -->|"one incident"| T["week 8<br/><b>46</b> active"]
    T -->|"six weeks of work"| R["week 13<br/><b>72</b> active"]
    P -.->|"23 engineers<br/>never came back"| R

    style T fill:#fde8e8,stroke:#c23030,stroke-width:2px
    style P fill:#eaf4ea,stroke:#2d7a2d
```

Half the drop came back. The peak did not. **Twenty-three engineers who used it weekly before week 7 were not using it weekly at the end of the quarter** — and nothing in INC-5082's blast radius counts them, because losing a user is not an incident.

One week down, six weeks back, and not all the way. That ratio is the real cost of the week-7 failure and it is invisible to every system that measures incidents.

### The average is real and uninformative

The company figure is 40%. Half the teams sit within five points of it and tell you nothing. Everything worth acting on is in the two tails:

| | |
|---|---|
| `sre` | 61% — highest, and the team closest to the pager |
| `tooling` | 54% |
| …nine teams between 29% and 50% | the uninformative middle |
| `security` | 11% now, peaked at 22% — never adopted |
| `platform` | **0%** — adopted heavily, then left |

### Two kinds of non-adoption, and only one is a problem

```mermaid
flowchart TB
    Q{"Did they use it<br/>and stop?"}
    Q -->|yes| W["<b>Walkout</b><br/>a decision, reversible<br/><i>go and ask</i>"]
    Q -->|no| N["<b>Never started</b><br/>often structural<br/><i>check why before fixing</i>"]

    W --> WD["platform: 8 -> 0<br/>they filed SEC-2291"]
    N --> ND["security: 11%<br/>PCI boundary, asymmetric risk"]

    style W fill:#fde8e8,stroke:#c23030,stroke-width:2px
    style N fill:#fff4e5,stroke:#d9822b
```

**The platform team is the uncomfortable one.** They were among the heaviest users, they are the team that filed the compliance incident after INC-5082, and they are therefore the best-informed users in the company. They left and did not come back.

**The security team never got going**, peaking at 22% and ending at 11%. That is not obviously a problem to fix. They sit on the PCI boundary from [Day 4](../week-01-foundations/day-04-security-sandboxing.md), where the cost of being wrong is not symmetric with the benefit of being fast. A usage mandate there converts a considered professional position into a compliance exposure, and buys a number rather than a user.

> The refusers are the most information-dense people in your telemetry, and the only way to extract it is to ask them.

---

## ③ Guided lab (90 min)

### Step 1 — Build the funnel

```bash
cd lab-assets
python3 adoption.py --funnel
```

```
  engineers                180     100%
  installed                169      94%     -6%
  active this week          72      40%    -57%
  invocations accepted     179      92%   +149%
```

The last row's percentage is of invocations, not of engineers — acceptance is a different denominator and worth keeping visibly separate. The first number is the one that gets reported and the last is the one the return rests on.

### Step 2 — Look at the trust curve

```bash
python3 adoption.py --curve
```

```
  w5    95   53%  ############################################  <- peak
  w6    92   51%  ###########################################
  w7    85   47%  #######################################  <- INC-5082
  w8    46   26%  #####################  <- trough
  w9    53   29%  #########################
  ...
  w13   72   40%  #################################
```

Note where the fall happens. Week 7 is barely affected — the incident was on a Wednesday evening and most people heard about it the next day. Week 8 is where the decision shows up, and it is a decision, taken by about fifty people independently in the same few days.

### Step 3 — Break the average apart

```bash
python3 adoption.py --teams
```

```
  team         size    peak     now   retained
  --------------------------------------------------
  sre            12     75%     61%        85%
  tooling        13     69%     54%        84%
  ...
  security        9     22%     11%        60%
  platform       15     60%      0%         0%

  Company mean 40%; range 0% to 61%.
```

`security` retained 60% of a number that was always small. `platform` retained 0% of a large one. A single adoption percentage can describe both, and does.

### Step 4 — Separate the walkout from the structural

The tool classifies them differently, on purpose:

```
  Walked out — used it, then stopped:
    platform      8 -> 0 weekly-active engineers

    This is a decision, not a drop-off, and decisions can be asked about.

  Never adopted:
    security     peaked at 22%

    Not automatically a problem.
```

The fix for a walkout is a conversation. The fix for structural caution is usually nothing, or a much narrower tool. Applying the first fix to the second group is how you end up with a mandate.

### Step 5 — Interview the people who left

Three conversations, thirty minutes each, with engineers from the platform team. This is the actual lab work today, and it does not have a command.

Ask these, in this order:

1. **When did you last use it?** (A date, not a feeling.)
2. **What were you doing the last time it was useful?**
3. **What happened the time it was not?** — let them tell the INC-5082 story unprompted, and note whether their version matches yours
4. **What would have to be true for you to try it again?** — the answer is usually specific and small, and often something you have already built but not told them about
5. **What are you doing instead, and how long does it take?**

Do not ask whether they would use it if it were more accurate. Everyone says yes and it predicts nothing.

Write down what they said verbatim before you interpret it. The third question is the one that produces the surprise, and the surprise is the point.

### Step 6 — Decide what to do with the middle

Nine teams sit between 29% and 50% and are invisible in both tails. The temptation is a broad enablement push aimed at the average.

The better move is to pick the one team closest to `sre` in workload and find out what `sre` does differently. Adoption at 61% in a company averaging 40% is a working pattern that already exists inside your own organisation, documented by nobody.

---

## ④ Enterprise hardening (45 min)

### Report the funnel, never the top of it

Publish all four numbers together or none of them, the same way [Day 28](../week-06-capstone/day-28-correlation.md) insists that the alert-to-incident ratio never appears without its burial count. A number that can be quoted without its qualifier will be, and "94% adoption" is a load-bearing misconception that takes a quarter to correct.

### Instrument acceptance, not just invocation

Invocation counts rise when a small number of heavy users get heavier, which looks identical on a chart to broad adoption and means something very different. Track **distinct weekly engineers** as the primary series and invocations as the secondary.

Then track acceptance separately. An invocation that is overridden is still an invocation, and a system with rising usage and falling acceptance is in worse shape than one with both flat.

### Make the override a contribution path

Every override is a human telling you something the agent does not know, and in most deployments it is discarded. Capture the reason, route it to the owner of the relevant skill, and close the loop visibly — the engineer who sees their correction land in a reference file overrides more carefully next time, and tells people.

This is the [Week 2](../week-02-skills/day-10-skill-evals.md) lessons pipeline and the [Week 4](../week-04-agents/day-18-memory.md) memory-graduation question wearing an adoption hat. The governance from those days still applies: a correction is a proposal, not a fact, and it graduates by the same route as any other memory.

### Do not mandate

A usage mandate produces usage. It does not produce reliance, it destroys the adoption signal permanently — you can no longer distinguish a useful tool from a required one — and it converts your most informed critics into silent compliers.

If you need the number for a renewal conversation, say the real number and explain it. [Day 35](day-35-quarterly-review.md) is built on the assumption that you did.

### Watch adoption and drift together

An override rate falling while weekly-active engineers fall is not an improvement, and the [Day 32](day-32-drift.md) monitor cannot see it alone. The honest reading is that the people most likely to disagree have stopped showing up, which improves every quality metric you have.

Put the two series on the same dashboard. It is the single most useful chart in this week and it costs nothing to build.

---

## ⑤ Artifact & checkpoint

```bash
python3 adoption.py --funnel --curve --teams > adoption-q4.txt
git add adoption-q4.txt
git commit -m "docs(ops): Q4 adoption — funnel, trust curve, cohorts"
```

### Done when

- [ ] `python3 adoption.py --self-test` passes 19/19
- [ ] Your report shows installed, active and accepted — never installed alone
- [ ] You can state how much of the post-incident drop came back, and how much of the peak did not
- [ ] Walkouts and never-adopters are classified separately
- [ ] You have interviewed at least three people who stopped, and written their words down
- [ ] You know what the highest-adopting team does differently
- [ ] Overrides are captured with a reason and routed to a skill owner
- [ ] Adoption and drift appear on the same dashboard
- [ ] Nobody has been told they must use it

### Checkpoint questions

1. Why is 94% installed compatible with a failing programme?
2. Which number does [Day 35](day-35-quarterly-review.md)'s return calculation actually rest on?
3. Why is the trough in week 8 rather than week 7?
4. Half the drop came back and none of the peak. What does that cost, and where is it recorded?
5. Why are `platform` at 0% and `security` at 11% different findings?
6. Why is "would you use it if it were more accurate?" a useless interview question?
7. Override rate falls and weekly-active falls. What is the honest interpretation?

---

## 📚 Going deeper

- [Day 32](day-32-drift.md) — the proxy that goes quiet when users leave
- [Day 35](day-35-quarterly-review.md) — where these numbers are defended
- [Week 3 Day 14](../week-03-plugins-mcp/day-14-private-marketplace.md) — the install that produced the 94%
- [Week 2 Day 10](../week-02-skills/day-10-skill-evals.md) — turning corrections into skill improvements
- [Week 4 Day 18](../week-04-agents/day-18-memory.md) — how a correction graduates into memory

---

<p align="center">
  <a href="day-33-model-migration.md">⬅️ Day 33</a> | <strong>Day 34</strong> | <a href="day-35-quarterly-review.md">Day 35 ➡️</a>
</p>
