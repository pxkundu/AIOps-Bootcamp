# Quarterly Business Review — Northwind Incident Commander

> **Template.** Day 35. The budget was approved for one quarter. This is the
> renewal conversation, and the audience is different from Day 30's change
> advisory board: the CAB asked whether it was safe, and this room asks
> whether it was worth it.
>
> Target length: 25 minutes, of which the first five are bad news. Figures
> come from `python3 qbr.py --costs --benefits --verdict` and
> `python3 adoption.py`.

**Presenter:** `<you>` · **Quarter:** `<...>` · **Ask:** `<renew / expand / stop>`

---

## 0. The headline, including the part you would rather skip

> `<Three sentences. The first states the honest return. The second states
> what it would be at steady state. The third states the ask.>`

Reference shape:

> On strictly measured benefits the quarter returned 0.81x — it did not pay
> for itself, and the gap is about `<$N>`. Most of that gap is one-time
> platform work that now exists, and at steady-state maintenance the same
> benefits return 1.55x. I am asking to renew at the current budget with
> four conditions and three written kill criteria.

If you cannot say the first clause out loud, you are not ready to present,
and someone in the room will find it in week two of next quarter.

---

## 1. What it cost

`python3 qbr.py --costs`

| | |
|---|---|
| Incident model spend | `<$>` |
| Evals and canaries | `<$>` |
| Engineer time (`<N>` h at `<$>`/h) | `<$>` |
| **Total, this programme** | **`<$>`** |

### The line nobody forecast

`<Platform maintenance was N hours — 0.M FTE keeping skills, reference files
and STACK.md true. State it as a multiple of the model spend. At Northwind it
is 55x.>`

The budget conversation was about tokens. The quarter was about people. That
is not a surprise anyone should be defensive about — it is the normal shape
of this kind of system, and the proposals that omit it are the ones to worry
about.

### What is on the invoice and not in this total

`<Interactive usage: $N of Claude Code across all engineers, on the same
budget line, with benefits nobody in this programme measured. Charging it
here while counting none of its return is the same error as section 4,
pointed the other way. Say where it is accounted for instead.>`

---

## 2. What it returned

`python3 qbr.py --benefits`

Sorted by how hard it is to argue with, not by size.

| Tier | Claim | Value | Who could dispute it |
|---|---|---|---|
| **Measured** | `<diagnosis time, N incidents, X→Y min>` | `<$>` | nobody — it is in the run log against a pre-existing baseline |
| **Arguable** | `<postmortem time, counted only on the N% written before>` | `<$>` | the denominator is a choice; state it |
| **Claimed** | `<repeat incidents down N points>` | `<$>` | the platform also matured; two runbooks also landed |

### The cost that looks like a benefit

`<Postmortem completion went from 31% to 88%. The extra N postmortems are
worth having and they are not a saving — they are N hours of new work, $N,
and they belong in the cost column.>`

Put this in yourself. It is the single fastest way to be believed about
everything else in the table, and someone will find it anyway.

---

## 3. Who actually used it

`python3 adoption.py --funnel --curve --teams`

| Stage | N | % |
|---|---|---|
| Engineers | `<180>` | 100% |
| Installed | `<...>` | `<...>` |
| Active in the final week | `<...>` | `<...>` |
| Invocations accepted | `<...>` | `<...>` |

**The trust curve.** `<Peak week N at X%. Trough the week after the failure
at Y%. Final Z%. State how much of the drop came back and how much of the
peak did not.>`

**The team that left.** `<Name them. Say whether you have spoken to them and
what they said. If you have not spoken to them, say that instead — it is a
better answer than a plan to.>`

**The teams that never started.** `<Separate structural caution from
indifference. Security and payments sit on the PCI boundary, where being
wrong is not symmetric with being fast. A usage mandate there buys a number
rather than a user.>`

---

## 4. The number I am not going to use

`python3 qbr.py --launch`

`<Show the ladder. Benefit divided by incident model spend is 72x. Each real
cost added drops it. The bottom row is the truth.>`

Three reasons to present this yourself rather than wait:

1. Somebody in the room has seen the 72x version of this slide from another
   team, and the comparison is coming either way.
2. It is the clearest available demonstration that the other numbers in this
   deck were constructed carefully.
3. Next quarter you will need to be believed about something uncomfortable,
   and this is where that credit is earned.

---

## 5. Reliability

| | |
|---|---|
| AGENT-SEV-1 incidents | `<N>` — `<INC-xxxx>` |
| Unapproved production mutations | `<N>` |
| Compliance filings | `<N>` |
| Current tier | `<...>`, demoted from `<...>` in week `<N>` |
| Canary pass rate, final week | `<N/8>` |

**One paragraph on the failure.** `<What happened, what it cost, what is
different now. Link the postmortem. Do not characterise it as a learning
opportunity; describe the control that now exists and would have caught it
a week earlier.>`

---

## 6. The ask

`python3 qbr.py --verdict`

**`<RENEW / EXPAND / STOP>`** at `<$N>`/month for `<N>` months.

### Conditions — each a number with a date

| # | Condition | Measured | Reported |
|---|---|---|---|
| 1 | `<maintenance under N hours>` | `<how>` | monthly |
| 2 | `<canary pass rate to a named owner>` | `<how>` | weekly |
| 3 | `<weekly-active above the week-N peak>` | `<how>` | monthly |
| 4 | `<no AGENT-SEV-1>` | `<how>` | on occurrence |

### Kill criteria — written now, because they are unwritable later

1. `<...>`
2. `<...>`
3. `<...>`

> Write these while the answer is still hypothetical. In the quarter where
> one of them fires, every person in this room will have a reason why this
> particular case is different, and they will all be sincere. The criteria
> are not for the agent. They are for you.

---

## 7. What I would do with more

`<One paragraph, concrete, and smaller than they expect. The instinct at a
renewal is to ask for the expansion that justifies the quarter. The better
move is to name the one thing that would most reduce the maintenance line,
because that is the number the renewal is actually a bet on.>`
