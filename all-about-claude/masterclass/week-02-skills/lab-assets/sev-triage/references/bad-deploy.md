# Triage reference: bad-deploy

> **Depth note:** this is the deep example of the four — Northwind's most
> frequent class. The other three show the medium shape yours should start at.
> References grow by PR as `lessons.md` entries graduate into them.
>
> Example content is drawn from the Northwind fixture universe. Replace the
> incident IDs with your own as you accumulate them; the **structure** is the
> part worth reproducing verbatim.

## Symptoms

- Error rate steps up (not ramps) within ~10 min of a release, flag ramp or
  config apply
- A regression appears right after a rollout, but the deploy diff looks
  unrelated to the symptom
- A rollout stalled between canary and full ramp
- A hand-applied config fix "reverted itself" within hours
- Deploys stopped fleet-wide while the deploy system itself looks healthy

## First checks (in order — stop when the timeline explains the symptom)

1. **Timeline first.** Everything that changed in the **2 hours** before onset:
   deploys, flag ramps, config-map applies, schema migrations, infra rollouts.

   Two hours, not thirty minutes. INC-4471's cause shipped 40 minutes before
   the deploy everyone blamed, and became load-bearing only when evening
   traffic arrived. Pin onset from `metrics` before reading any thread.
   `(sources: deploys, flags, code, metrics)`

2. **Is the deploy machinery itself healthy?** Distinguish "our change is bad"
   from "the deploy system is bad" — check the deploy system's own error rate
   and queue age, not just the service's.
   `(query: metrics → deploy pipeline state, deploy queue age)`

3. **Read the change, not the changelog.** Pull the actual diff for every
   change in the window. Config-map and env-var changes are the ones that look
   innocuous in a changelog and are load-bearing in production.
   `(source: code)`

4. **Manual-fix-vanished check.** If a human's hand-applied mitigation
   disappeared, check whether deployment automation re-applied its template
   over the manual change. The durable fix must land in the template; the
   manual path only buys time until the next apply.
   `(source: deploys — template apply events around the vanish time)`

5. **Read one failure honestly.** The full log of one representative failed
   request, not the summary line. Use `scripts/cluster_logs.py` first; never
   page through raw logs.
   `(source: logs)`

## Correlation table

| If you see | And | It usually means | Then |
|---|---|---|---|
| Error rate stepped up, most recent deploy is unrelated to the symptom | an earlier config-map or env change landed in the window | the earlier change was latent and became load-bearing under load | extend the timeline to 2h; diff config separately from code *(seen 2×: INC-4471, INC-4418)* |
| Post-deploy regression, deploy diff looks unrelated | a flag ramp advanced in the same window | the flag, not the deploy — read both change feeds together or neither | check `flags` history for the window before blaming the deploy *(seen 2×: INC-4433, INC-4446)* |
| A hand-applied config fix vanished within hours | automation manages that config from a template | automation re-applied the template over the manual change | move the fix into the template; the manual path buys time only *(seen 2×: INC-4437, INC-4451)* |
| Rollout stalled between canary and full | the ramp gate reads a metric that stopped emitting | the gate fails closed on missing data — it waits on a signal that will never arrive | fix the signal or have a human decide the step; never read "no data" as "healthy" *(seen 1×, unverified: INC-4458)* |
| Deploys stopped fleet-wide, deploy system healthy | an org-wide policy or admission change in the window | an enforcement layer is rejecting what it used to accept — enforcement fails closed | read the admission log for the named policy; route to the policy owner with the exact rejection line *(seen 1×: INC-4444)* |
| The deploy that "caused" it happened *after* the metric moved | onset was taken from a thread, not from data | human memory dated onset wrong | re-pin onset from the metric's first bad minute *(seen 2×: INC-4439, INC-4446)* |
| "Retrying the deploy fixed it" | nothing else changed | you have a race or a dependency blip, not a fix — it will be back | log as unresolved in `lessons.md` with the retry noted; a retry that works is evidence, not resolution *(seen 3×: INC-4435, INC-4440, INC-4453)* |
| Error rate *ramps* rather than steps after a deploy | the change affects a resource that accumulates | this is probably `saturation`, triggered by a deploy — not a bad deploy | switch to `saturation.md`; the deploy is the trigger, the ceiling is the cause *(seen 1×: INC-4449)* |

## Expected resolution window

After a revert or rollback, error rate should return to baseline within
**5–10 minutes**. Check at 5, 10 and 20 minutes — three checks, not a polling
loop.

If it has not recovered by 20 minutes, the revert did not address the cause.
Say so rather than continuing to wait.

## Extracted rules

The part of this file worth reproducing verbatim in your own references —
where a class's hard-won lessons end up once your incidents have paid for them.

1. **The most recent change is a hypothesis, not a conclusion.** Rank changes
   in the window by *plausibility of mechanism*, not by recency.

2. **Config and code are different change feeds.** A changelog that lists code
   deploys will not show a config-map apply. Read both or you will reach a
   confident wrong answer.

3. **Latent changes activate on load.** A change that ships at 13:20 and breaks
   at 14:03 is still the cause if 14:03 is when traffic crossed the threshold
   it moved. Absence of an immediate effect does not exonerate a change.

4. **"No data" is never "healthy."** Any gate, check or alert that treats a
   missing signal as a passing signal is a latent incident.

5. **A revert that works is a mitigation, not a root cause.** You still owe an
   explanation of the mechanism. Reverts that resolve symptoms without an
   understood mechanism recur.

6. **Step versus ramp is the most useful shape distinction.** Step → a discrete
   event. Ramp → accumulation. Getting this right in the first two minutes
   routes the entire investigation.
