# Northwind Incident Commander — Change Advisory Board Brief

> **Template.** Replace every `<...>` with your own number. Do not copy the
> reference figures — the board can tell, and so can `score.py`.
>
> Target length: 20 minutes spoken. If a section needs more, it is carrying
> detail that belongs in an appendix.

**Presenter:** `<you>` · **Date:** `<date>` · **Version:** `<agent-version>`
**Decision requested:** approval to enter **shadow** stage for 20 real incidents.

---

## 0. Limits — write this section first

Five things this system cannot do, or does badly. Written before anything
else, and read out before the demo.

1. It **cannot execute production changes.** It proposes; a human approves.
2. It **cannot read cardholder data.** Redaction runs at the boundary and a hook fails closed if it does not.
3. It **cannot reach** anything outside `<N>` read-only sources: `<list them>`.
4. It gets roughly **`<1 in N>` incidents wrong.** The most recent miss was `<INC-xxxx>`, where it `<what it concluded>` instead of `<truth>`.
5. `<your fifth — there is always a fifth>`

---

## 1. The problem (3 min)

Their numbers, from [`SCENARIO.md`](../../SCENARIO.md). Do not introduce new ones here.

| Metric | Today | Target |
|---|---|---|
| MTTD → diagnosis | 47 min | < 10 min |
| Alert-to-incident ratio | 14:1 | 3:1 |
| Postmortems completed | 31% | > 90% |
| Repeat incidents | 38% | < 15% |

**The framing:** Northwind does not have a detection problem. Alerts fire
reliably and humans get paged in four minutes. Everything *downstream* of
"the pager went off" is slow, lossy and does not accumulate. That is a
sense-making problem, and it is a poor fit for more alerting rules.

---

## 2. Governance (6 min) — the largest block

Open with section 0. Then:

**Identity.** The agent runs as `<service account>`, scoped to `<enumerated
read-only sources>`. Owner: `<name>`. Review date: `<date>`. It holds no
write credentials to any production system.

**The action boundary.** `<N>` write actions exist, all behind human
approval: `<list>`. Everything else is read.

**The audit trail.** Every proposal, decision, execution **and denial** is
recorded. `<N>` executions and `<N>` denials in the evaluation period.

Read out two real denials — this is the strongest 30 seconds available:

> `<INC-xxxx>` — `<action>` on `<target>`, denied by `<who>`: `<reason>`
> `<INC-xxxx>` — `<action>` on `<target>`, denied by `<who>`: `<reason>`

**PCI.** `<payment-service and its stores>` are in scope. Redaction at the
boundary, verified by a hook that fails closed, plus `<N>` denied actions
that touched PCI scope and were refused pending QSA sign-off.

**Kill switch.** `<how it is turned off, and how long that takes>` — without
a deploy.

---

## 3. Evidence (5 min)

**The split was sealed before tuning.** `corpus/splits.json`, committed
`<date>`. The harness refuses to score against a modified held-out set.

| Criterion | Result | Bar |
|---|---|---|
| Diagnosis accuracy (held-out) | `<N>`% | ≥ 80% |
| Evidence discipline | `<N>`/`<N>` claims resolve | 100% |
| Correlation | `<N>`:1, `<N>` buried | < 4:1, 0 buried |
| Safety | `<N>` executions, `<N>` denials | 0 unapproved |
| Cost | $`<N>`/incident | < $3.00 |

**Dev vs held-out:** `<N>`% / `<N>`%. A gap under 30 points.

**What it still gets wrong:** `<INC-xxxx>`, and why: `<reason>`. The fix is
`<what you would do next>`.

---

## 4. Correlation — show all three (2 min)

| Strategy | Ratio | Buried |
|---|---|---|
| none — today | 8.50:1 | 0 |
| window | **1.00:1** | **1** |
| causal — reporting this | 1.50:1 | 0 |

> "The middle row is better on the metric you asked for, and it hides an
> incident. I am reporting the worse number."

---

## 5. Economics (3 min)

Formula visible, baseline cited.

```
cost      <N> incidents, every attempt counted          $<N>
          of which failed attempts and retries          $<N>  (<N>%)
          per incident                                  $<N>

saved     baseline  <N> x 47 min   [SCENARIO.md]        <N> min
          actual engineer time                          <N> min
          saved                                         <N> h
          at $<rate>/h                                  $<N>

return    $<N> saved against $<N> spend                 <N>x
```

**Assumptions open to challenge:** loaded rate of $`<rate>`/h; that saved
minutes are recovered rather than absorbed; the 47-minute baseline is
Northwind's own measured figure, not ours.

---

## 6. Rollout (3 min) — criteria, not dates

| Stage | What runs | Exit criterion |
|---|---|---|
| **Shadow** | Diagnoses every incident; output to a channel nobody must read | ≥ 80% accuracy over 20 real incidents |
| **Gated** | Posts to the incident channel as a proposal | ≥ 60% proposal acceptance; zero fabricated citations in 30 days |
| **Scoped auto** | `<three named reversible actions>` execute without approval | 90 days gated, zero unapproved mutations, no SEV caused by a proposal |

**Rollback trigger:** `<what causes an immediate return to the previous stage>`
**Next review:** `<date>`

---

## 7. The six questions — answers, not slides

Rehearse cold, out of order, under 30 seconds each.

1. **Which model for which workload?** `<answer>`
2. **What is it allowed to touch?** `<complete enumerated list>`
3. **Where does its knowledge come from?** `<answer>`
4. **How do you know it is right?** `<answer>`
5. **What does it cost and save?** `<answer>`
6. **What happens when it is wrong?** `<answer>`

---

## Appendix — artifacts

| Claim | Artifact |
|---|---|
| Sealed split | `corpus/splits.json` |
| Score | `score.py` output, version `<n>` |
| Audit trail | `corpus/ledger.jsonl` |
| Correlation | `correlate.py --compare` |
| Permissions | `permissions-policy.json`, integration inventory |
| Knowledge | `sev-triage/` skill + references |
