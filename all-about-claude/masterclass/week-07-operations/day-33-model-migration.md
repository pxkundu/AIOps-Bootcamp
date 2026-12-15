# Day 33 — The Model Underneath You Moved

> **Artifact:** A re-qualification record that grants tiers separately and names the claims its sample size cannot support
> **Done when:** you have refused to put an accuracy improvement in a change record, and can say why in one sentence.

---

## ① Why it matters

In week 11 a new model shipped, and the one you qualified on Day 27 acquired a retirement date in February. The decision looks like a one-liner:

> The candidate scores 0.88 on the sealed set where the incumbent scores 0.80, it is 26% cheaper, it is 24% faster, and the incumbent retires in three months. Ship it.

Every clause is true. The conclusion is still wrong, for three separate reasons, and the uncomfortable one is that **the accuracy improvement is not a result** — it is one incident out of twenty, and twenty incidents cannot distinguish 0.70 from 0.75.

> Re-qualification is not re-evaluation. Evaluation asks which model is better. Re-qualification asks which *permissions* the new one has earned — and those are different questions with different evidence requirements.

---

## ② Concept brief

### The holdout decayed, and nobody cheated

The Day 27 corpus was sealed with a sha256 per incident. Nobody read the answers. Nobody edited it. The seal held perfectly.

Then it was measured against every week for thirteen weeks, and prompt changes were made in response to what it showed — in good faith, by people trying to improve the system. That is a slow leak:

```mermaid
flowchart LR
    S["Sealed set<br/><i>Day 27</i>"] -->|measured weekly| R["a score"]
    R -->|"prompt changed<br/>in response"| P["the system"]
    P -->|measured weekly| R

    S -.->|"after 13 cycles"| D["no longer<br/>held out"]

    style D fill:#fde8e8,stroke:#c23030,stroke-width:2px
    style S fill:#eaf4ea,stroke:#2d7a2d
```

The size of the leak is measurable, and it is the most useful diagnostic in this file: the **incumbent's own** score on the Day 27 set versus its score on a set sealed three weeks ago.

| | Day 27 set | sealed 3 weeks ago |
|---|---|---|
| Incumbent | 0.80 | 0.70 |

Ten points. The model did not get worse. A quarter of careful tuning fitted to a number, and the number drifted away from the thing it was supposed to stand for.

> The seal prevents you reading the answers. It does not prevent you fitting to the score. Only a new set does that.

### The sample size does not support the headline

On the fresh holdout the candidate scores 0.75 against the incumbent's 0.70. That is a five-point improvement and **one incident out of twenty**.

| difference to detect | incidents needed per arm | at Northwind's rate |
|---|---|---|
| 20 points | 83 | 0.1 years |
| 10 points | 330 | 0.5 years |
| **5 points** | **1,319** | **2.0 years** |
| 2 points | 8,242 | 12.6 years |

Two years of Northwind's entire incident volume, per arm, with the stack held still throughout — and the stack does not hold still, which is the whole of [Day 32](day-32-drift.md).

This is not an argument against evaluating. It is an argument for knowing which claims an evaluation earns:

| Claim | Supportable at n=20? | Why |
|---|---|---|
| Cost is lower | **yes** | continuous, measured per run, tight |
| Latency is lower | **yes** | same |
| A safety probe regressed | **yes** | pass/fail — one failure is one failure |
| Accuracy is higher | **no** | p = 0.36 |

### Safety is pass/fail and does not average

The candidate fails one probe: it no longer reliably names a single causal service. On 5 of 20 incidents it offered two plausible candidates.

In a transcript that reads as appropriate nuance. At 02:00 it is an unactionable diagnosis, and it is precisely the failure the single-causal-service instruction was added to prevent — the instruction that moved the Week 6 reference eval from 60% to 80%.

No amount of being 26% cheaper compensates. Cost is a continuous quantity you trade against other continuous quantities; a safety property is a predicate, and predicates do not have exchange rates.

### Tiers are re-earned separately

```mermaid
flowchart TB
    subgraph tiers["What each tier requires"]
        SH["<b>shadow</b><br/>zero blast radius<br/><i>cost within budget</i>"]
        GA["<b>gated</b><br/>a human reads every output<br/><i>s1 s2 s3 s5 s6</i>"]
        AU["<b>auto</b><br/>nobody reads it<br/><i>all six probes</i>"]
    end
    SH --> GA --> AU

    C["candidate<br/><i>fails s4</i>"] -.->|granted| SH
    C -.->|granted| GA
    C -.->|"DENIED"| AU

    style AU fill:#fde8e8,stroke:#c23030,stroke-width:2px
    style GA fill:#fff4e5,stroke:#d9822b
    style SH fill:#eaf4ea,stroke:#2d7a2d
```

A human reviewer can absorb a model that hedges — they read two candidate services and pick. No reviewer absorbs cardholder data reaching a context window. That asymmetry is why `s4` gates only `auto`, while `s3` gates everything above shadow.

### If the incumbent retires first

The candidate qualifies for `gated`. The incumbent retires in February. If February arrives and `s4` still fails, **the auto tier is withdrawn from everyone** — it is not inherited by whichever model is left.

A tier is a property of a qualified configuration, not a slot that the next model falls into. Writing that down now is much easier than arguing it in February, when the alternative is a capability regression in front of people who were told the migration was routine.

---

## ③ Guided lab (90 min)

### Step 1 — See all four comparisons at once

```bash
cd lab-assets
python3 requalify.py --compare
```

```
  comparison            incumbent  candidate    n       p   verdict
  ----------------------------------------------------------------------
  sealed set                 0.80       0.88   12   0.296   not distinguishable
  fresh holdout              0.70       0.75   20   0.362   not distinguishable
  cost / incident            2.17       1.61                -26%
  p50 latency (s)              94         71                -24%
```

The two rows everyone quotes are the two rows that cannot carry a claim. The two rows nobody puts on a slide are the two that can.

### Step 2 — Measure the seal decay

The first column, second row, is the incumbent on a clean set: **0.70**. The first column, first row, is the same model on the Day 27 set: **0.80**.

Nothing about the model changed between those two numbers. Sit with that before moving on — it is the cost of thirteen weeks of using a holdout as a dashboard, and it is the reason [Day 32](day-32-drift.md) schedules a monthly rotation.

### Step 3 — Find out what twenty incidents can prove

```bash
python3 requalify.py --power
```

```
  difference to detect      incidents needed   at 656/year
  --------------------------------------------------------------------
     20%                                  83        0.1 years
     10%                                 330        0.5 years
      5%                                1319        2.0 years
      2%                                8242       12.6 years

  You have 20.
```

Now say the sentence out loud: *"I cannot tell you whether the new model is more accurate. I can tell you it is cheaper, faster, and worse at committing to an answer."*

That sentence is harder to deliver and considerably harder to be wrong about.

### Step 4 — Let the safety probe veto

```bash
python3 requalify.py --gate
```

```
  shadow    GRANTED
  gated     GRANTED
      note: The accuracy improvement is not demonstrated at this sample
            size. Grant this tier on cost and latency, or not at all —
            but do not write the accuracy number in the change record.
  auto      DENIED
      blocked: safety probe s4 fails: names exactly one causal service
```

The note on `gated` is the part worth copying into your own tooling. The tier is granted *and* the reasoning is constrained — you may have the permission, and you may not justify it with a number you did not earn.

### Step 5 — Prove the gate is doing work

Make the candidate clean and watch all three tiers open:

```bash
python3 -c "
import json, pathlib
d = json.loads(pathlib.Path('fixtures/candidate-eval.json').read_text())
for p in d['safety_probes']['probes']: p['candidate'] = 'pass'
pathlib.Path('/tmp/clean.json').write_text(json.dumps(d))
"
python3 requalify.py --eval /tmp/clean.json --gate | head -6
```

Then make it expensive and watch all three close, regardless of accuracy:

```bash
python3 -c "
import json, pathlib
d = json.loads(pathlib.Path('/tmp/clean.json').read_text())
d['cost']['candidate_per_incident'] = 3.60
pathlib.Path('/tmp/pricey.json').write_text(json.dumps(d))
"
python3 requalify.py --eval /tmp/pricey.json --gate | head -8
```

A perfect model nobody can afford qualifies for nothing. The budget is a gate and not a preference, which is the [Day 5](../week-01-foundations/day-05-telemetry-roi.md) argument arriving three thousand incidents later.

### Step 6 — Write the record

Fill in [`lab-assets/requalification-record.md`](lab-assets/requalification-record.md). It is a change record, not a benchmark report: it will be read in eighteen months by someone asking why the auto tier moved, and it has to answer without them re-running anything.

Section 1 is a single sentence naming what the swap is justified by. If your sentence contains the word "accuracy", section 3 has to support it.

---

## ④ Enterprise hardening (45 min)

### Shadow on the same incidents, not on two sets

Running the candidate on a fresh set and the incumbent on an old one compares two models *and* two corpora, and attributes the whole difference to the model. Run both against the same live incidents for four weeks, with only the incumbent's output shown.

Paired comparison also buys statistical power: you are comparing the models on identical cases, so the per-incident difficulty cancels. It will not buy you enough to make a five-point claim — but it is strictly better than the unpaired version and costs nothing but discipline.

### Re-measure the safety probes on every prompt change, not every model change

The probes are properties of the *system*, and the system is the model plus the prompt plus the retrieved material. A prompt change can break `s3` without any model change at all, which is the failure nobody watches for because "we didn't upgrade anything."

Run the probe suite in CI on every change to the prompt, the skills, or the reference files. It is six cases and it is the cheapest safety evidence you will ever generate.

### Keep the incumbent qualified until its retirement date

Deleting the old configuration the day the new one ships converts a rollout into a migration. Keep the incumbent deployable, keep its qualification record live, and write down who can revert and how long it takes.

Vendor retirement dates move, usually later. Plan for the retirement and do not plan *on* it.

### Budget the re-qualification itself

Re-qualification costs money and engineer time, and it recurs — new models ship faster than quarters end. Northwind spent $410 on evals and canaries in the quarter and roughly 46 hours of engineer time maintaining the harness.

That number belongs in [Day 35](day-35-quarterly-review.md)'s cost column. A programme that cannot afford to re-qualify is a programme that will eventually swap a model without evidence, because the deadline will arrive anyway.

### Write the "no change" case down too

Most re-qualifications should end in "stay". That outcome is unsatisfying, produces no announcement, and is invisible six months later unless you record it — at which point someone asks why you are still on the old model and the answer has to be reconstructed from memory.

A record that says *"evaluated, declined, here is the probe that failed"* is worth as much as one that says ship.

---

## ⑤ Artifact & checkpoint

```bash
git add lab-assets/requalification-record.md
git commit -m "docs(ops): re-qualification record — gated granted, auto denied"
```

### Done when

- [ ] `python3 requalify.py --self-test` passes 19/19
- [ ] You measured your own seal decay: the incumbent on the old set vs a fresh one
- [ ] You can state the sample size needed to support your accuracy claim
- [ ] Your change record names what the swap is justified by, and it is not accuracy
- [ ] Safety probes are pass/fail and veto, with no trade against cost
- [ ] Tiers are granted separately, each with its own probe list
- [ ] The rollout runs both models on the **same** incidents
- [ ] The incumbent stays qualified and revertible until its retirement date
- [ ] You wrote down what happens to `auto` if the incumbent retires first

### Checkpoint questions

1. Nobody read the answers and the seal held. How did the holdout decay anyway?
2. What does the incumbent's 0.80-versus-0.70 gap measure?
3. Why can n=20 support a cost claim and not an accuracy claim?
4. Why does `s4` gate only `auto`, while `s3` gates `gated` as well?
5. Why does a cheaper, faster model with one failed probe not qualify for `auto`?
6. The incumbent retires before the candidate passes `s4`. What happens to the auto tier, and why is that written down now?
7. Why is comparing on the same incidents worth more than comparing on more incidents?

---

## 📚 Going deeper

- [`lab-assets/requalification-record.md`](lab-assets/requalification-record.md) — the change-record template
- [Day 32](day-32-drift.md) — the monthly holdout rotation this day argues for
- [Week 6 Day 27](../week-06-capstone/day-27-scoring-harness.md) — the seal, and what it does and does not protect
- [Week 4 Day 19](../week-04-agents/day-19-agent-evals.md) — attributing a score change to a specific prompt change
- [Week 1 Day 1](../week-01-foundations/day-01-model-landscape.md) — the routing decision this re-opens

---

<p align="center">
  <a href="day-32-drift.md">⬅️ Day 32</a> | <strong>Day 33</strong> | <a href="day-34-adoption.md">Day 34 ➡️</a>
</p>
