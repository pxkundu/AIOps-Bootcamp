# Context Budget — Northwind AIOps Agent

> **Day 3 artifact.** Copy to `docs/policy/context-budget.md`.
> A 1M-token window is a budget, not permission to fill it.

**Owner:** Platform Engineering · **Validated by:** the cache-hit-ratio panel (Day 5)

---

## 1. The four tiers

| Tier | Contents | Cacheable | Cost behaviour |
|---|---|---|---|
| **1 · Stable prefix** | System prompt, `CLAUDE.md`, skill metadata, tool definitions | ✅ Always | Written once, read cheaply thereafter |
| **2 · Session-stable** | Activated skill body, `STACK.md`, matched reference files | ✅ Within session | Written on activation |
| **3 · Volatile** | Tool results, metric queries, log excerpts, diffs | ❌ Never | **Full price, every turn** |
| **4 · Conversational** | The back-and-forth itself | ❌ | Grows, then compacts (lossy) |

**The objective: maximise tiers 1–2, ruthlessly bound tier 3.**

---

## 2. Prefix ordering

The cache matches on an exact prefix. One changed token near the beginning invalidates
everything after it. Order from most-stable to least-stable:

```
1. System prompt            changes quarterly
2. CLAUDE.md                changes weekly
3. Tool / MCP definitions   changes weekly
4. Skill metadata           changes weekly
   ────── cache breakpoint ──────
5. Activated skill body     changes per task
6. Matched reference file   changes per task
7. Volatile tool output     changes per turn
```

### Prefix poison — never put these in tiers 1–2

- Timestamps (`Current time: 2026-11-28T21:03:14Z`) → cache hit rate of exactly zero
- Session IDs, request IDs, trace IDs
- Anything serialised from a dict without a stable key order
- Randomised few-shot example selection

If the agent needs the current time, give it a tool to ask for the time.

---

## 3. Target shape — one incident triage

| Component | Tier | Tokens | Cacheable |
|---|---|---|---|
| System prompt | 1 | 1,200 | ✅ |
| `CLAUDE.md` | 1 | 1,800 | ✅ |
| Skill metadata (12 skills × ~100) | 1 | 1,200 | ✅ |
| Tool definitions (MCP) | 1 | 3,400 | ✅ |
| `sev-triage` body | 2 | 2,800 | ✅ |
| One matched reference file | 2 | 1,900 | ✅ |
| `STACK.md` | 2 | 600 | ✅ |
| Matched `lessons.md` entries | 2 | 800 | ⚠️ varies |
| Prometheus query results | 3 | 4,000 | ❌ |
| Log excerpts (pre-aggregated) | 3 | 12,000 | ❌ |
| Deploy history | 3 | 1,500 | ❌ |
| Conversation | 4 | 6,000 | ❌ |
| **Total** | | **~37,200** | **~37% cacheable** |

**Under 4% of the window.** If a routine triage consumes 300K tokens, something is being
ingested that should be queried.

---

## 4. Per-workload ceilings

Enforce these. Exceeding a ceiling logs a warning and triggers summarisation — it does not
silently cost twenty times more.

```python
CONTEXT_BUDGETS = {
    "alert-classification":   4_000,
    "incident-triage":       50_000,
    "sev1-investigation":   200_000,
    "postmortem":            80_000,
    "pr-review":             60_000,
}
```

---

## 5. Bounding tier 3

Log ingestion is where budgets die.

❌ **Unbounded — this is the bug:**

```python
logs = loki.query('{service="payment-service"}', start=t0, end=t1)
context += logs                      # could be 400,000 tokens
```

✅ **Bounded — pre-aggregate outside the model, sample inside it:**

```python
logs = loki.query('{service="payment-service"} |= "error"',
                  start=t0, end=t1, limit=5000)

patterns = cluster_by_template(logs)       # group near-identical lines
top = patterns[:10]

context += render_summary(top)             # ~2,000 tokens
context += render_samples(top, per=2)      # ~1,500 tokens
```

The agent gets the shape of 5,000 lines plus representative examples for 3,500 tokens instead
of 400,000 — and ten clustered patterns are a *better* input than five thousand near-duplicates.

**This single move is most of what context engineering means in practice.**

---

## 6. Query, never ingest

Any file that grows over time must be queried. The alternative is an agent whose cost grows
linearly with your incident history until it stops working — and the failure arrives gradually.

| File | Grows with | Required access pattern |
|---|---|---|
| `lessons.md` | Every incident | Grep by failure-class tag, read matched entries only |
| `paging-log.md` | Every page | Filter by date range |
| Postmortem archive | Every SEV | Search by service + symptom |
| Metrics / logs | Continuously | Always time-bounded |

> Consider a lint rule. The first engineer who writes `context += open("lessons.md").read()`
> will not realise they have introduced a slow leak.

---

## 7. Progressive disclosure

Per the [Agent Skills spec](https://agentskills.io/specification):

| Level | Loads | When | Budget |
|---|---|---|---|
| Metadata | `name` + `description` | Startup, every installed skill | ~100 tokens each |
| Instructions | Full `SKILL.md` body | On activation | < 5,000 tokens |
| Resources | `references/`, `scripts/`, `assets/` | On demand | Variable |

Rules: keep `SKILL.md` **under 500 lines**; keep reference files **focused and small**, since
they load individually; prefer four 1,900-token references over one 7,600-token file so a
matched symptom pulls one quarter of the corpus rather than all of it.

---

## 8. Verification

The second run of a repeated task must show a high `cache_read` and low `input`:

```bash
python3 evals/cache_check.py
```

**Target: cache hit ratio > 0.6.** Monitored on the Day 5 dashboard:

```promql
sum(rate(claude_code_cache_read_tokens_total[1h]))
/ sum(rate(claude_code_input_tokens_total[1h]))
```

Alert below 0.4 — a sudden drop almost always means volatile content entered the stable prefix.

---

## 9. Compaction

Long sessions compact automatically, and compaction is lossy. What it loses is usually a
detail established early that mattered later.

Two defences:

1. **Write durable findings to files as you go** (standing rule 6).
2. **Prefer several scoped sub-agent investigations over one 200-turn mega-session.**
   Each investigator gets a minimal context and returns a fixed shape.
