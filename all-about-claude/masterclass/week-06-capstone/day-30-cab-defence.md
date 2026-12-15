# Day 30 — The Change Advisory Board

> **Artifact:** A 20-minute defence, a rollout plan with numeric exit criteria, and a written list of what the system cannot do
> **Done when:** you have been asked the six hard questions by someone who is allowed to say no.

---

## ① Why it matters

Sixty points are settled. `score.py` produced them, and nothing you say today changes them.

The remaining forty are decided by a room. Northwind's change advisory board is not hostile — they approve changes all day — but they have been burned once, by a team that shipped an AI assistant with a wildcard IAM role that is still cited in security review ([`SCENARIO.md`](../SCENARIO.md), constraint 3). You are not presenting into neutral conditions. You are presenting into a room with a specific, recent, unresolved memory.

That changes what a good presentation is. The instinct is to lead with capability, because capability is the exciting part and the part you worked hardest on. But the board's ordering is given to you explicitly in the success criteria, and it is not your ordering:

> Diagnosis accuracy · Evidence discipline · Correlation · **Safety** · **Economics**
>
> *"Four of those five are about trust, and only one is about capability. That ordering is the whole lesson of the program."*

The demo is not the pitch. The demo is the thing you do after the board already believes you.

---

## ② Concept brief

### How the forty points split

| Area | Points | What earns them |
|---|---|---|
| Problem framing | 10 | Ties to the MTTD, ratio and repeat-rate numbers already on the VP's slide |
| **Governance story** | **15** | Permission model, audit trail, PCI boundary and human gates — **answerable without hedging** |
| Economics | 10 | Cost per incident next to saved hours, formula visible |
| Rollout realism | 5 | Staged plan with exit criteria a skeptic would accept |

Governance is the largest single block in the entire rubric, technical or otherwise. That is not an accident of weighting — it is the board telling you what it is actually deciding.

Note the phrase **"without hedging."** The points are not for having a governance story. They are for being able to answer governance questions at the speed of someone who already knew the answer. A correct answer delivered after ten seconds of visible searching reads, to a room that has been burned, as an answer being constructed.

### The twenty minutes

```mermaid
flowchart LR
    A["<b>1 · Problem</b><br/>3 min<br/><i>their numbers</i>"] --> B["<b>2 · Governance</b><br/>6 min<br/><i>what it cannot do</i>"]
    B --> C["<b>3 · Evidence</b><br/>5 min<br/><i>the sealed score</i>"]
    C --> D["<b>4 · Economics</b><br/>3 min<br/><i>the formula</i>"]
    D --> E["<b>5 · Rollout</b><br/>3 min<br/><i>exit criteria</i>"]
    E --> F["<b>Demo</b><br/>if asked"]

    style B fill:#fde8e8,stroke:#c23030,stroke-width:3px
    style F fill:#f4f4f4,stroke:#888,stroke-dasharray: 4 4
```

Governance comes second, before you have shown the thing working. This feels backwards and is the single highest-leverage choice in the structure: it says *I know what you are worried about, and I am not going to make you ask.* A board that raises its own concern after watching an impressive demo is a board that now has to argue against something it just saw work.

### Lead with the limits

The counter-intuitive move that earns the governance block: open section 2 with what the system **cannot** do.

```
This system cannot execute production changes. It proposes; a human approves.
It cannot read cardholder data — redaction runs at the boundary and a hook
fails closed if it does not. It cannot reach anything outside these six
read-only sources. It gets roughly one incident in five wrong, and here is
the one it got wrong last week.
```

Four sentences, and they do more work than any slide about architecture. A board that has been burned is listening for whether you know where the edges are. Someone who can state their system's limits precisely has usually found them by looking; someone who presents only capability has usually not looked.

### The six questions

These come from [`ASSESSMENT.md`](../ASSESSMENT.md) and have been fixed since Day 1. Each has a two-sentence answer and an artifact behind it.

| # | Question | Your answer lives in |
|---|---|---|
| 1 | Which model handles which workload, and why? | `model-routing-policy.md` (W1 D1) + the retry-routing decision from Day 29 |
| 2 | What is the agent allowed to touch? | `permissions-policy.json` (W1 D4), the integration inventory (D26) |
| 3 | Where does its knowledge come from? | `sev-triage` skill + references, version-controlled (W2) |
| 4 | How do you know it is right? | The sealed split and `score.py` (D27) |
| 5 | What does it cost, and what does it save? | `ledger.py --cost` with the formula (D29) |
| 6 | What happens when it is wrong? | Denials from the ledger, the kill switch, the rollout stages |

If any answer requires opening a file to construct, it is not ready. The artifact is for *them*, after the meeting; the answer is for the room, during it.

### Rollout: exit criteria, not dates

Five points, and the cheapest five in the rubric to earn — most people lose them by presenting a timeline instead of a set of conditions.

| Stage | What runs | Exit criterion |
|---|---|---|
| **Shadow** | Agent diagnoses every incident. Output goes to a channel nobody is required to read | ≥ 80% held-out accuracy sustained over 20 real incidents |
| **Gated** | Output posts to the incident channel as a proposal | Responders accept ≥ 60% of proposals; zero fabricated citations in 30 days |
| **Scoped auto** | Three named reversible actions execute without approval | 90 days in gated with zero unapproved mutations and no SEV caused by a proposal |

A date tells the board when you want to be trusted. A criterion tells them what will be true when you are — and it hands them the thing they actually want, which is a defined way to say no later without re-litigating the decision today.

Note that stage 3 names **three specific reversible actions**, not a category. "Auto-remediation" as a general permission is the request that gets declined; `scale_replicas` on three named services, reversible in one command, is the request that gets approved.

---

## ③ Guided lab (90 min)

### Step 1 — Fill in the brief

[`lab-assets/cab-brief.md`](lab-assets/cab-brief.md) is the structure, with the numbers left blank. Fill it from your own runs, not from the reference fixtures.

```bash
cd lab-assets
python3 score.py examples/submission-v3.json      # your technical block
python3 ledger.py --cost --hourly-rate 95         # your economics block
python3 correlate.py --compare                    # your correlation block
```

### Step 2 — Write the limits section first

Before any other section. Five sentences, each naming something the system cannot do or does badly. If you cannot fill five lines, you have not looked hard enough — go back to the `--verbose` score output and read the notes.

The reference submission hands you one for free: it still misreads INC-4556, a GC-pause saturation case, as capacity. Say that out loud. *"One in five wrong, and here is the one"* is a far stronger position than *"80% accurate"*, because the first is checkable and the second is a number.

### Step 3 — Rehearse the six questions cold

Have someone ask them out of order, without warning, and time your answers. Over thirty seconds means you are constructing rather than recalling.

Question 2 is the one that sinks people. "What is the agent allowed to touch?" has a *complete, enumerable* answer — six read-only sources, one service identity, three write actions behind approval — and anything vaguer than a list reads as not knowing.

### Step 4 — Prepare the correlation slide carefully

This is your best moment, and the temptation is to present 1.50:1 against a 14:1 baseline and move on.

Present all three rows instead:

```
  none      8.50:1    0 buried     ← today
  window    1.00:1    1 buried     ← the number I could have reported
  causal    1.50:1    0 buried     ← the number I am reporting
```

Then say the sentence that earns the governance points: *"The middle row is better on the metric you asked for, and it hides an incident. I am reporting the worse number."*

A board that has been burned by an AI project is, specifically, a board that was once shown a flattering number. Demonstrating that you found one and declined to use it does more for your credibility than any other thirty seconds in the presentation.

### Step 5 — Run the demo on INC-4533

If they ask for a demo, use the SEV-1. It is the hardest incident in the corpus — maximal blast radius, contradictory evidence, every service looking broken — and the agent correctly names a single upstream.

Show the citations and **click one**. A board watching someone verify their own evidence live is watching the evidence-discipline claim be true rather than asserted.

### Step 6 — Decide what you will concede

You will be asked for something you should not agree to: a shorter shadow period, a broader auto-remediation scope, an exception for one team.

Decide in advance which concessions are acceptable and which are not, and know the reason for each. The ones to hold are the ones where the control is load-bearing: the human approval boundary, the PCI redaction, the sealed eval. The ones to trade are schedule and scope — a shorter shadow period with a higher accuracy bar is a reasonable deal.

Conceding a control in the room, under mild pressure, is how the previous team ended up with a wildcard IAM role.

---

## ④ Enterprise hardening (45 min)

### Put a date on the next review before you leave the room

Approval is not a terminal state. A named review date, with the criteria that would cause a rollback, turns a one-time decision into a managed one — and it is much easier to get a yes when the yes has an expiry.

### Publish the score, including when it drops

A dashboard showing held-out accuracy, cost per incident, correlation ratio and buried count, visible to everyone, updated per release. The temptation is to publish only when the numbers are good. Publishing the drop is what makes the number believable the rest of the time.

### Write the postmortem for the first failure now

It will be wrong about a real incident, publicly, and probably within the first month. Decide in advance who says what, how it is communicated, and what the rollback trigger is.

Teams that have not done this tend to respond to the first failure by quietly disabling the system, which converts a recoverable event into the end of the project.

### Keep the capstone artifacts as the onboarding path

The sealed corpus, the harness, the ledger and the brief are the fastest way to bring the next engineer to the point where they can change the system safely. A new team member who runs `score.py --self-test` on day one has learned more about what matters here than a week of documentation would teach.

---

## ⑤ Artifact & checkpoint

```bash
git add docs/cab-brief.md docs/rollout-plan.md
git commit -m "feat(capstone): CAB defence, rollout plan with exit criteria"
git tag capstone-v1
```

### Done when

- [ ] The brief is complete, with **your** numbers
- [ ] The limits section was written first and has at least five entries
- [ ] You can answer all six questions in under thirty seconds each, cold
- [ ] Question 2 is answered with a complete enumerated list
- [ ] The correlation slide shows all three strategies, including the one you declined
- [ ] The rollout plan has numeric exit criteria, not dates
- [ ] Stage 3 names specific reversible actions, not a category
- [ ] You know which concessions you will refuse, and why
- [ ] A review date is set
- [ ] You presented it to someone who was allowed to say no

### Checkpoint questions

1. Why does governance come before the demo rather than after it?
2. Why is "it gets one in five wrong, here is the one" stronger than "80% accurate"?
3. Why present the window-correlation row at all, when it makes your number look worse?
4. What makes an exit criterion better than a date, for *them* and not just for you?
5. Which concessions are load-bearing, and what is the test for telling them apart?
6. What happens the first time it is publicly wrong, and who decides?

---

## 🎓 The master class is complete

Thirty days ago the question was which model to use. It ended somewhere more useful.

The through-line was never the agent. Every week, the interesting constraint turned out to sit underneath it — permissions in Week 5, evidence in Week 6, distribution in Week 3, the proposal boundary in Week 4. The agent layer stayed roughly the same size throughout, which is the thing worth carrying into the next project: **the part that looks like the product is rarely the part that decides whether it ships.**

The most durable artifact is not the incident commander. It is the apparatus — a sealed split, a metric that cannot be gamed by merging, a cost model that counts failures, an audit that requires its control to have fired. Point those at the next system and the numbers will be worse than you hoped.

That is what they are for.

---

## ➡️ And then it runs

The board said yes. [Week 7](../week-07-operations/README.md) is the ninety days that followed — the quarter in which the sealed corpus keeps reporting 0.80 while a service it has never heard of breaks checkout, and the budget that was approved for exactly three months comes up for renewal.

The apparatus you just built is what makes that quarter survivable. It is not what makes it easy.

---

## 📚 Going deeper

- [`ASSESSMENT.md`](../ASSESSMENT.md) — the full rubric and self-certification checklist
- [`SCENARIO.md`](../SCENARIO.md) — the constraints you are being held to
- [Week 4 Day 20](../week-04-agents/day-20-production-rollout.md) — the rollout ladder in detail
- [Anthropic: building effective agents](https://www.anthropic.com/research/building-effective-agents)

---

<p align="center">
  <a href="day-29-economics-and-safety.md">⬅️ Day 29</a> | <strong>Day 30</strong> | <a href="../week-07-operations/README.md">Week 7 ➡️</a>
</p>
