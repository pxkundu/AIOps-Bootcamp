# lessons.md — the living incident log

<!-- Appended by Claude after every incident without asking. Pruned by humans
     whenever. Newest first, below the status banner.

     NEVER ingest this file whole -- grep it by #tag. It grows unbounded by
     design, and that is fine as long as nothing reads all of it. -->

**Status:** Quiet week. Watching the `inventory-service` lock contention from
INC-4502 — third `#saturation` entry with the same mechanism, so it is due for
graduation into `references/saturation.md`. Next: that PR.

<!-- The banner is the resume point. Anyone -- or any session -- picking this
     file up reads the first five lines and knows where things stand. Claude
     updates it whenever it appends an entry. -->

---

## Entry formats — three kinds

**Incident entry** (the default — a resolved incident, or a hypothesis that died):

```
## {{date}} · {{one-line title}} · #{{class-tag}} · {{INC-nnn}}
- What happened: {{one fresh-reader sentence}}
- Root cause: {{mechanism, with evidence link}}
- Fix: {{what resolved it, who decided}}
- Gotcha / rule: {{the reusable lesson — the reason this file exists}}
```

**Investigation entry** (a long or inconclusive investigation worth its trail,
so no future session re-walks the same dead ends):

```
## {{date}} · Investigation: {{what}} · #{{tag}} · {{thread link}}
| step | result |
|---|---|
| {{check run}} | {{✅/❌ + link}} |
- Checked out on paper: {{everything that SHOULD make it work, each verified}}
- Could not verify: {{what, why, and the exact one-line command the owner
  should run — hand the human a grep, not a mystery}}
- Rabbit holes eliminated: {{hypothesis → the evidence that killed it}}
- Confidence: {{~N%, and what the remaining % is, named}}
```

**GOTCHA one-liner** (a tool or environment surprise, not an incident):

```
- GOTCHA ({{date}}): {{the surprise, and the rule it implies — one line}}
```

## Graduation

When a tag accumulates **three entries with the same mechanism**, or an entry
stops being a story and becomes a *procedure* (a checklist someone could follow
cold), promote it into that class's reference file by PR and replace the
entries with one pointer line.

Record the promotion itself as an entry — the reference file's provenance
points back here.

```
incident → lessons.md → (3× same mechanism) → references/*.md → better triage
```

---

## 2026-11-28 · payment-service pool exhaustion from a latent config change · #bad-deploy · INC-4471
- What happened: payment-service errors went from 0.2% to 11% at 14:03; fourteen
  alerts fired across four services over the next six minutes.
- Root cause: a config-map change at 13:20 lowered the HTTP connection-pool
  ceiling from 250 to 100. It was harmless until evening traffic crossed the
  new ceiling 43 minutes later. The 13:58 deploy everyone blamed was unrelated
  (evidence: config-map apply event, pool utilisation panel).
- Fix: reverted the config-map; recovery in ~7 min. Human-approved, platform-team
  executed.
- Gotcha / rule: **a latent change is still the cause.** Absence of an immediate
  effect does not exonerate a change — rank changes in the window by mechanism
  plausibility, not recency. Also: config and code are separate change feeds, and
  the changelog only showed one of them. (Promoted to `references/bad-deploy.md`
  rules 1–3.)

## 2026-11-21 · order-service timeouts were inventory-service lock contention · #saturation · INC-4502
- What happened: order-service p99 climbed from 400ms to 3.1s over twenty
  minutes with flat error rates and no changes anywhere.
- Root cause: inventory-service lock wait times on a hot row rose first;
  order-service queued behind it and surfaced the symptom (evidence: lock-wait
  panel, trace waterfall).
- Fix: none applied during the incident — traffic fell and it cleared. Index
  change shipped the following week.
- Gotcha / rule: **saturation surfaces where the queue is visible, not where
  the contention is.** Routing this to order-service's owner cost 25 minutes of
  the wrong team's time. Third occurrence of this mechanism — due for
  graduation.

## 2026-11-14 · Investigation: intermittent 502s at the edge, never reproduced · #uncategorized · thread-link
| step | result |
|---|---|
| gateway error rate | ✅ 0.03%, flat (link) |
| upstream health checks | ✅ all passing (link) |
| CDN config change history | ❌ no binding — could not check |
| client-reported trace IDs | ❌ none sampled (10% sampling) |
- Checked out on paper: gateway, upstreams, pool headroom, TLS cert validity —
  everything that SHOULD make it work, each verified ✅.
- Could not verify: whether the edge layer returned these. The owner should run
  the Fastly log query for 5xx by POP over the window — we have no `cdn`
  binding (see STACK.md Gaps).
- Rabbit holes eliminated: "pool exhaustion" → utilisation flat at 34% all day
  (link); "a bad deploy" → no deploys in 6h (link).
- Confidence: ~60% this is edge-layer, not origin. The remaining 40% is the
  10% trace sampling hiding a low-volume origin path — named in the escalation.

## 2026-11-09 · Example: theorized from config instead of checking metrics · #process · thread-link
- What happened: ~50 minutes spent on a plausible timeout-config theory that
  the metrics never supported.
- Root cause: config review before data review.
- Fix: n/a (process lesson).
- Gotcha / rule: query the data first, then theorise. Config tells you what
  *could* go wrong; metrics tell you what *did*. (Promoted to `CLAUDE.md`
  rule 5.)

- GOTCHA (2026-11-05): Tempo samples at 10%, so **absence of a trace is not
  evidence of absence of a request.** An hour was lost concluding a code path
  was dead when it was simply unsampled. When evidence says something
  impossible, suspect the measuring instrument first.

- GOTCHA (2026-10-29): ArgoCD's "last sync" timestamp is when the sync
  *completed*, not when the change landed on pods. For timeline purposes they
  can differ by several minutes on a large rollout — use the pod-ready
  transition, not the sync time.
