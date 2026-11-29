# Triage reference: dependency-degradation

> Medium shape. Grow it by PR as `lessons.md` entries graduate.

## Symptoms

- Latency rises first, errors follow a few minutes later as timeouts trip
- An upstream dependency (PSP, database replica, internal service) slowed
  before the alerting service did
- Errors are concentrated in one code path — the one that calls the dependency
- Circuit breakers opening, or timeout counts rising faster than error counts
- The symptom tracks a third party's status page, not your own change feed

## First checks (in order — stop when the timeline explains the symptom)

1. **Pin onset at the alerting service, then at each dependency.** The
   dependency whose metrics moved *first* is the lead. Ordering here is the
   whole investigation.
   `(source: metrics)`

2. **Check the dependency's own health**, not your view of it. Your timeout
   count tells you that it is slow; its latency tells you why.
   `(sources: metrics, logs)`

3. **Separate "slower" from "erroring."** Rising latency with flat errors is
   degradation. Rising errors with flat latency is usually a contract change
   or auth failure — a different investigation entirely.
   `(source: metrics)`

4. **Check timeout and retry configuration.** A dependency 2× slower is
   survivable with a correct timeout and fatal with one set to match its happy
   path. The config may be fine and the dependency may have moved.
   `(source: code)`

5. **Check for a third-party incident.** For external dependencies (PSPs,
   auth providers, CDNs), check their status before investigating further.
   State explicitly if you cannot reach it — "status page unreachable" is a
   finding, silence is not.
   `(source: external)`

## Correlation table

| If you see | And | It usually means | Then |
|---|---|---|---|
| Latency rises then errors follow ~2–5 min later | timeout count rises in step with errors | timeouts tripping on a slower-but-working dependency | fix the timeout *or* the dependency, and say which you are proposing *(seen 3×: INC-4471, INC-4463, INC-4490)* |
| Errors rise with no latency change | error responses are fast | a contract, auth or quota failure — not degradation | read one failing response body before theorising *(seen 2×: INC-4467, INC-4481)* |
| `payment-service` errors, PSP status page green | PSP p99 moved but p50 did not | tail degradation, invisible on a status page | use your own measurement of the dependency; status pages report availability, not latency *(seen 2×: INC-4471, INC-4486)* |
| One replica slow, others fine | the load balancer still routes to it | a single unhealthy member, and health checks too shallow to notice | propose removing the member; propose a deeper health check as the durable fix *(seen 2×: INC-4474, INC-4492)* |
| Dependency recovers but your service does not | connection pool or circuit breaker still open | stale connections or a breaker that needs the probe interval to elapse | wait one breaker interval before escalating; say how long that is *(seen 1×: INC-4479)* |
| Every service looks unhealthy at once | they share one dependency | one upstream, not N incidents — classic fan-out | name the shared dependency and file **one** incident *(seen 2×: INC-4533, INC-4470)* |

## Expected resolution window

Dependency recovery: your error rate should follow within **1–2 circuit-breaker
probe intervals**. Know that interval before you start waiting, and state it.

Timeout change: effective on the next deploy — propose it as a durable fix, not
as an incident mitigation.

## Extracted rules

1. **Order of onset identifies the lead.** Pin onset at every candidate, not
   just at the alerting service.

2. **Status pages report availability, not latency.** A green page with a bad
   p99 is normal, not contradictory. Trust your own measurement.

3. **A timeout mismatch is your bug, not theirs.** A dependency is allowed to
   get slower. Your timeout is the thing you control.

4. **Fan-out across many services usually means one shared dependency.** Resist
   filing N incidents; find the one.

5. **Fast errors are not degradation.** Separate the two in the first minute —
   they lead to completely different investigations.
