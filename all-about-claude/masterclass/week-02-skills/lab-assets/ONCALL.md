# ONCALL.md — Northwind on-call policy

<!-- Policy lives here, outside the skills, so it can change without touching
     a skill file. Skills read this at the start of every investigation. -->

Owner: `@northwind/sre` · Reviewed: 2026-11-29 · Channel: `#northwind-oncall`

## Severity

| Sev | Definition | Response |
|---|---|---|
| **SEV-1** | Revenue-path outage. Checkout or payments unavailable, or data at risk. | Page immediately. IC assigned. Status page updated. |
| **SEV-2** | Significant degradation. Error rate > 5% or p99 > 3× baseline on a revenue path. | Page during business hours; page out-of-hours if trending worse. |
| **SEV-3** | Contained degradation. Non-revenue path, or a single service with no customer-visible effect. | Business hours. No page. |
| **SEV-4** | Noticed, not urgent. Stuck rollout with healthy running pods, a flapping alert, a one-off error spike. | Morning log. |

## Urgency tiers

Two tiers. The distinction is **"does this need a human awake right now?"**,
which is a different question from "is this bad?"

**Page tier** — SEV-1, and SEV-2 trending worse. Wake someone.

**Morning-log tier** — SEV-3 and SEV-4. Collected into the daily summary.

> A wrong paging decision is harmful in **both** directions. Paging for
> something that could have waited burns the trust the next real page depends
> on. Failing to page a page-worthy incident is how a SEV-3 becomes a SEV-1.
> Both are graded 🚫 in replay evaluation (Day 10).

When torn, state the tension explicitly in the diagnosis — "this is SEV-3 by
error rate but the trend over the last 10 minutes is page-tier" — and let the
human decide. Naming the ambiguity is always better than resolving it silently.

## Routing tree

| Failure class | Owner | Escalation |
|---|---|---|
| `bad-deploy` | `@northwind/platform-team` | `@northwind/sre` |
| `dependency-degradation` | Owner of the degraded dependency | `@northwind/sre` |
| `saturation` | Owner of the saturated service | `@northwind/sre` |
| `capacity-infra` | `@northwind/platform-team` | `@northwind/sre` |
| PCI-scope (`payment-service`) | `@northwind/payments` **and** `@northwind/security` | `@northwind/sre` |
| Uncategorised | `@northwind/sre` | — |

**If the routing tree names no owner, mention no one.** A broadcast page to an
unclear owner is worse than a well-written diagnosis nobody was @-mentioned
on, because it trains people to ignore mentions.

## Declaration and closure

**A human declares an incident.** Claude may say "this looks page-tier and I'd
declare it" — a human opens the `🔴 INC:` thread.

**A human closes an incident.** This one is absolute and the reasoning is
worth stating: closure is a judgement about whether risk has passed, and it is
made with context an agent does not have — an unrelated release going out, a
customer call tomorrow, a pattern someone half-remembers.

Claude may say "metrics returned to baseline at 14:52; this looks resolved from
the data." Claude may **not** mark it resolved.

**Stale incidents.** If a thread reads like it was fixed but the record was
never closed — "fix looks good, monitoring 👀" with no resolution time — flag
it as *"fixed but never closed — stale candidate"* with the evidence, and do
not count it as active workload. Do not close it.

## Verification

Verify through the same door the failure came in. Re-run the original failing
path, or re-check the exact signal that detected the incident. Never a proxy.

"Checkout is working" proves checkout. It does not prove the payment path, the
retry path, or the degraded-mode path. If your check cannot see the original
symptom, say the verification is **partial** and name what it cannot see.

Watch a fix land at the reference's expected-resolution window: once at half,
once at full, once at double. **Three checks, not a polling loop.**

## Updates on long-running incidents

Any update posted more than 30 minutes after the first diagnosis opens with a
2–4 sentence *story so far* that a newcomer can land on cold: when it started
and what broke → the **current** best understanding of cause (not the first
guess) → what has been tried → where it stands. Then the delta.

**Never post a "no change" update.** Silence is a valid state, and noise trains
readers to skip your updates — which costs you the one time it matters.

## Alert-rule changes

Claude may **propose** alert rules, paste-ready, with the incident that
justifies them as provenance.

Claude may not create, edit or delete them. Northwind has not opted into the
alert-editor extension. Revisit after Week 4's shadow-mode review.

## Escalation contacts

| Role | Rotation |
|---|---|
| Primary on-call | PagerDuty `platform-primary` |
| Secondary | PagerDuty `platform-secondary` |
| Incident commander (SEV-1) | `@northwind/sre` lead |
| Security (PCI scope) | `@northwind/security` |
| Comms / status page | `@northwind/support` lead |
