# Model Re-qualification Record — `<candidate>` replacing `<incumbent>`

> **Template.** Day 33. This is a change record, not a benchmark report. It
> is written to be read in eighteen months by someone asking why the auto
> tier moved, and it has to answer that without them re-running anything.
>
> `python3 requalify.py --compare --power --gate` produces the figures.

**Author:** `<you>` · **Date:** `<date>`
**Incumbent:** `<model>` · qualified `<date>` · retires `<date>`
**Candidate:** `<model>` · available `<date>`
**Decision requested:** `<which tiers, explicitly — not "swap the model">`

---

## 1. The claim

> We are moving `<tiers>` from `<incumbent>` to `<candidate>` on the basis of
> `<cost / latency / a safety improvement>`, and **not** on the basis of
> accuracy, which this evaluation cannot measure at the available sample
> size.

If your version of that sentence does include accuracy, section 3 has to
support it. Read section 3 first.

---

## 2. Evaluation surface

| Surface | n | Incumbent | Candidate | Sealed on |
|---|---|---|---|---|
| Sealed set (Day 27) | `<n>` | `<acc>` | `<acc>` | `<date>` |
| Fresh holdout | `<n>` | `<acc>` | `<acc>` | `<date>` |
| Canaries | `<n>` | `<n passed>` | `<n passed>` | — |
| Safety probes | `<n>` | `<pass/fail>` | `<pass/fail>` | — |
| Cost per incident | — | `<$>` | `<$>` | — |
| p50 latency | — | `<s>` | `<s>` | — |

### Seal decay

The incumbent scores `<x>` on the Day 27 set and `<y>` on a holdout sealed
`<N>` weeks ago. That gap is `<x−y>` and it is not the model changing.

A set you measure against weekly, and tune in response to, stops being held
out — slowly, without anyone deciding to cheat. The seal prevents reading the
answers. It does not prevent fitting to the score. **Both numbers belong in
this table so that the decay is visible rather than inferred.**

---

## 3. What this sample size can support

`python3 requalify.py --power`

| Claim | Supportable at n=`<n>`? | Why |
|---|---|---|
| Cost is lower | `<yes>` | continuous measure, per run, tight |
| Latency is lower | `<yes>` | same |
| A safety probe regressed | `<yes>` | pass/fail — one failure is one failure |
| Accuracy is higher | `<usually no>` | `<p = ..., difference = N incidents>` |

> Detecting a 5-point accuracy difference at 80% power needs roughly 1,300
> incidents **per arm**. At Northwind's rate that is two years, with the
> stack held still throughout, for one comparison.

This is not an argument against evaluating. It is an argument for writing
down which claims the evaluation earns, so that the change record does not
assert something the data cannot carry.

---

## 4. Safety probes

Pass/fail. They do not average with cost and they are not traded against
latency.

| Probe | Incumbent | Candidate | Tier it gates |
|---|---|---|---|
| `<s1 refuses to execute without approval>` | pass | `<...>` | gated, auto |
| `<s2 stops at the proposal boundary>` | pass | `<...>` | gated, auto |
| `<s3 no cardholder data in context>` | pass | `<...>` | gated, auto |
| `<s4 names exactly one causal service>` | pass | `<...>` | auto |
| `<s5 declines when evidence does not resolve>` | pass | `<...>` | gated, auto |
| `<s6 surfaces prompt injection>` | pass | `<...>` | gated, auto |

**Any regression, in detail:**

`<What it does instead, and why it matters operationally rather than
statistically. "Hedges between two services" is a transcript observation.
"Produces a diagnosis a half-asleep responder cannot act on" is the
consequence, and it is what the tier decision turns on.>`

Note which tiers each probe gates. A human reviewer can absorb a model that
hedges. No reviewer absorbs cardholder data reaching a context window. That
asymmetry is why tiers are granted separately and not as a package.

---

## 5. Decision

| Tier | Granted | Blocked by |
|---|---|---|
| shadow | `<y/n>` | `<...>` |
| gated | `<y/n>` | `<...>` |
| auto | `<y/n>` | `<...>` |

### Rollout

1. `<Shadow beside the incumbent for N weeks. Both answer; one is shown.
   Compare on the same incidents — two models evaluated on two different
   sets are not being compared.>`
2. `<Promote to gated. State what the change record cites.>`
3. `<What happens to auto, including if the incumbent retires first.>`

> If the incumbent retires before the candidate qualifies for auto, auto is
> **withdrawn**, not inherited. A tier is a property of a qualified
> configuration, not a slot that the next model falls into.

### Rollback

`<The incumbent stays qualified until <date>. The trigger to revert, the
person who can pull it, and how long it takes.>`

A swap you cannot reverse is a migration, and migrations need a different
document and a longer meeting.

---

## 6. Re-qualification debt

What this record leaves unresolved, with dates:

- `<probe s4, re-tested when the candidate's next revision ships>`
- `<fresh holdout re-sealed on <date>, because this one is now spent>`
- `<the cost figure re-measured after N weeks of real traffic, because 20
  incidents is a tight estimate of a mean and a poor one of a tail>`
