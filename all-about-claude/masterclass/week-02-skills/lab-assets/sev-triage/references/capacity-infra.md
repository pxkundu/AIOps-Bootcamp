# Triage reference: capacity-infra

> Medium shape. Grow it by PR as `lessons.md` entries graduate.

## Symptoms

- Pods pending, nodes unschedulable, or scheduler events in the window
- OOMKills, CPU throttling, or evictions
- A deploy that will not roll out — new pods never become ready
- Disk or inode pressure, PVC binding failures
- The symptom follows a node, an availability zone or an instance type rather
  than a service

## First checks (in order — stop when the timeline explains the symptom)

1. **Pin onset and check scheduler and node events first.** This class is
   distinguished by events at the infrastructure layer rather than errors at
   the application layer. If application errors came first, you are probably
   in the wrong reference.
   `(source: metrics, cluster events)`

2. **Pending or failing?** Pending means the scheduler cannot place the pod —
   a capacity or constraint problem. Failing means it was placed and died —
   a resource-limit or application problem. These diverge immediately.
   `(source: cluster state)`

3. **Read the scheduler's own reason.** It states why it could not place the
   pod — insufficient CPU, no matching node selector, taint, PVC unbound. Do
   not infer this; the reason string is authoritative and specific.
   `(source: cluster events)`

4. **Check whether capacity changed or demand did.** Node-pool scaling
   changes, instance-type changes, a spot reclaim, or a resource-request bump
   in a deploy. A request bump is the sneaky one: nothing about the cluster
   changed, but the same pods no longer fit.
   `(sources: deploys, code, cloud provider events)`

5. **Check the blast-radius shape.** Confined to one node or zone, or
   cluster-wide? A single-node pattern points at that node. A zone pattern
   points at the provider. Cluster-wide points at a policy or quota.
   `(source: cluster state)`

## Correlation table

| If you see | And | It usually means | Then |
|---|---|---|---|
| Pods pending, scheduler says insufficient CPU | a deploy raised resource requests | same pods, bigger requests — they no longer fit | diff resource requests in the window before scaling the cluster *(seen 2×: INC-4455, INC-4488)* |
| OOMKills after a deploy with no memory-limit change | the workload's allocation grew | a leak or a legitimate increase — both present as OOMKill | get the heap trend before and after; limits are the symptom, not the cause *(seen 2×: INC-4462, INC-4494)* |
| Pods pending in one zone, fine elsewhere | the node pool is zone-imbalanced or a zone has no capacity | a provider-side capacity constraint, not your configuration | check provider events; propose topology spread as the durable fix *(seen 1×: INC-4477)* |
| Nodes vanish, workloads reschedule, latency spikes | the pool uses spot or preemptible instances | spot reclaim — working as designed, badly tolerated | check the reclaim feed; propose PDBs and a mixed on-demand floor *(seen 2×: INC-4469, INC-4497)* |
| CPU throttling with utilisation well under limit | CPU limits are set with an aggressive CFS quota | throttling at the quota, not at the limit — a classic misread | read `container_cpu_cfs_throttled_seconds`, not utilisation *(seen 2×: INC-4465, INC-4484)* |
| New pods never become ready, old ones healthy | readiness probe or image pull is failing | the rollout is stuck; the running version is fine | say explicitly that service is unaffected — it changes the severity call *(seen 1×: INC-4480)* |
| Everything unschedulable cluster-wide, nodes healthy | a quota, policy or admission controller changed | enforcement fails closed | read the admission log; route to the policy owner with the exact rejection line *(seen 1×, unverified: INC-4499)* |

## Expected resolution window

Scaling a node pool: new capacity in **3–8 minutes** depending on provider and
image size. Pending pods should place within 1 minute of capacity appearing.

Reverting a resource-request change: next rollout, typically **5–10 minutes**.

## Extracted rules

1. **The scheduler tells you why.** Read its reason string before forming any
   hypothesis. It is the single most under-used piece of evidence in this class.

2. **Pending and failing are different incidents.** Make the distinction in the
   first thirty seconds.

3. **A resource-request bump is a capacity change.** Nothing about the cluster
   changed and the same workload no longer fits. Diff requests before scaling.

4. **Throttling is measured by throttled seconds, not utilisation.** Low
   utilisation with heavy throttling looks contradictory and is not.

5. **A stuck rollout with healthy running pods is usually not customer-facing.**
   Say so explicitly — it is often the difference between a page and a
   morning-log item, and getting that wrong in either direction is 🚫.
