# Triage reference: saturation

> Medium shape — this is roughly where a reference starts before incidents
> have paid for more. Grow it by PR as `lessons.md` entries graduate.

## Symptoms

- A utilisation, queue-depth, pool or connection metric grows **monotonically**
- Latency ramps (does not step) while error rate stays flat, until it does not
- Timeouts appear at a service that is itself healthy by every other measure
- The symptom tracks traffic: worse at peak, better overnight, back at peak
- Throughput plateaus while arrival rate keeps climbing

## First checks (in order — stop when the timeline explains the symptom)

1. **Pin onset and read the shape.** Ramp or step? A ramp means accumulation
   and belongs here. A step means a discrete event — reconsider `bad-deploy`.
   `(source: metrics)`

2. **Find the ceiling.** Identify which bounded resource is at its limit:
   connection pool, thread pool, queue depth, file descriptors, DB connections,
   lock contention on a hot row. **Name the number and the limit** — "active=98,
   max=100" is a finding; "the pool looks busy" is not.
   `(source: metrics)`

3. **Is the ceiling moving or is demand moving?** A config change can lower a
   ceiling without anyone noticing until traffic meets it. Check `deploys` and
   `flags` for pool-size, replica-count or timeout changes in the last 24h —
   a wider window than `bad-deploy` uses, because saturation surfaces late.
   `(sources: deploys, flags, code)`

4. **Follow it upstream.** Saturation surfaces where the queue is visible, not
   where the contention is. If `order-service` is saturated, check whether it
   is blocked on `inventory-service` or the database before concluding
   `order-service` is the problem.
   `(sources: metrics, traces)`

5. **Check for retry amplification.** A client retrying a slow dependency
   multiplies load on the thing that is already struggling. Compare request
   counts at the caller and the callee — if the callee sees 3× the caller's
   rate, retries are the amplifier.
   `(source: metrics)`

## Correlation table

| If you see | And | It usually means | Then |
|---|---|---|---|
| Latency ramps, errors flat, no deploys or config changes | traffic is elevated vs. the same hour last week | organic or event-driven demand met an existing ceiling | find the ceiling; propose raising it *and* a load-shedding plan *(seen 2×: INC-4502, INC-4487)* |
| `order-service` p99 rises, `order-service` resources are fine | `inventory-service` lock wait times rose first | contention downstream, surfacing where the queue is visible | investigate `inventory-service`; routing to `order-service`'s owner wastes their time *(seen 3×: INC-4502, INC-4461, INC-4478)* |
| Callee request rate is a multiple of caller rate | the caller has retries with no backoff or budget | retry amplification is making a slow dependency unavailable | propose a retry budget and jittered backoff; raising capacity alone will not hold *(seen 2×: INC-4466, INC-4491)* |
| Pool utilisation at ceiling, traffic normal | a pool-size or replica config change landed recently | the ceiling moved down, not demand up | diff pool and replica config over 24h, not 2h *(seen 2×: INC-4471, INC-4483)* |
| Saturation clears instantly on restart and returns in hours | a resource is leaking rather than merely busy | a leak, not contention — restart is a timer, not a fix | propose a restart to buy time **and** say explicitly that it is not the fix *(seen 1×: INC-4472)* |
| Throughput plateaus while arrival rate climbs, latency ramps | a single-threaded or serialised stage exists in the path | a serialisation bottleneck — adding replicas will not help | find the serialised stage before proposing horizontal scaling *(seen 1×, unverified: INC-4495)* |

## Expected resolution window

Raising a ceiling: queue depth should drain within **2–3× the queue's normal
service time**. If it does not drain, the ceiling was not the binding
constraint — go back to check 2.

Load shedding: effect should be visible within **1–2 minutes**.

## Extracted rules

1. **Name the number and the limit.** Saturation claims without both are
   unfalsifiable, and unfalsifiable claims waste the next responder's time.

2. **The saturated service is often not the contended resource.** Follow it
   upstream before routing.

3. **Restart is a timer when the cause is a leak.** Proposing one is fine.
   Proposing one *without saying it is not the fix* is how an incident recurs
   at 3 AM with the same responder.

4. **Retries turn a slow dependency into an unavailable one.** Always check
   amplification before proposing more capacity.

5. **Use a 24-hour change window, not 2 hours.** Saturation surfaces when
   traffic meets a ceiling, which can be long after the ceiling moved.
