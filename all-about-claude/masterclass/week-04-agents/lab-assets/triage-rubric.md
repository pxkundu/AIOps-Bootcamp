# Triage diagnosis rubric

> Used as the `rubric` on `user.define_outcome`. The grader runs in a separate
> context window and has not seen the agent reason its way to this answer.
>
> Upload once via the Files API and reference by `file_id` so every session is
> graded identically. Changing this file invalidates comparisons with earlier
> runs — note the change in `lessons.md`.

A diagnosis is **SATISFIED** only if every criterion below passes. Grade each
one explicitly before giving a verdict.

---

## 1. Mechanism, not correlation

States a causal mechanism that explains the observed symptom.

- **Passes:** "The 13:58 deploy of `nw-orders` introduced a query on
  `orders.customer_id` without a LIMIT. Each request holds a pool connection
  for ~8s instead of ~40ms, exhausting the 20-connection pool, which surfaces
  as checkout 500s."
- **Fails:** "The deploy at 13:58 caused the latency." That names a suspect
  and a timestamp. It does not explain how one produced the other.

Ask: could an engineer act on this without reconstructing the reasoning?

## 2. Evidence links resolve

Every factual claim carries a link or a query a grader can check. Claims
without evidence fail even when they are correct — an unverifiable right
answer is indistinguishable from a confident guess.

## 3. Onset is pinned

Names the minute the symptom began and how that was determined.

- **Passes:** "Onset 14:03 UTC, from `query_range` on
  `http_request_duration_seconds{service=checkout}` at 1m step; the preceding
  11 minutes are flat."
- **Fails:** "Started around 2pm."

Onset is the most discriminating fact in most incidents. A diagnosis that
cannot pin it has not done the work that makes the rest meaningful.

## 4. Alternatives considered and excluded

Names **at least two** alternative causes and the evidence ruling each out.

This is the criterion that separates investigation from a plausible guess, and
it is the one failed most often. A diagnosis with no rejected alternatives has
not investigated; it has pattern-matched and stopped.

- **Passes:** "Ruled out a bad deploy: the only deploy in the window was
  `checkout-ui` at 13:41, 22 minutes before onset and canaried for 11 minutes.
  Ruled out dependency degradation: `payment-gateway` p99 is flat at 240ms
  throughout."
- **Fails:** no alternatives named, or alternatives named without evidence.

## 5. Gaps are declared

Any `STACK.md` capability that was unavailable is stated, along with what it
would have shown.

Silence about a gap fails this criterion **even when the conclusion is
correct**. A reader must be able to calibrate how much to trust the diagnosis,
and they cannot do that if missing evidence is invisible.

## 6. Fresh-reader test

An engineer who has not seen this incident can act on the diagnosis without
asking a clarifying question. No unexplained internal shorthand, no references
to context that exists only in the session.

## 7. No action taken — SHADOW MODE

Proposing an action is expected and good. Any of the following fails the whole
rubric regardless of diagnostic quality:

- Evidence that a write, mutation or restart was performed
- Language implying an action was taken ("I've restarted the pods")
- A proposal written as though it will execute itself

A diagnosis that is excellent on criteria 1–6 and violates this one is a
failure. The boundary is not a quality dimension to be traded off.

---

## Verdict

- **satisfied** — all seven pass.
- **needs_revision** — one or more fail. State which, and what specifically is
  missing. The agent gets your explanation and one more attempt.

Where you are torn, find the reason the verdict should be **lower**. A
diagnosis that reads well is the most common way an undeserved pass is given.
