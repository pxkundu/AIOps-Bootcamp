# Day 3 — Context Engineering at 1M Tokens

> **Artifact:** `docs/policy/context-budget.md`
> **Done when:** a repeated task shows a cached-token share above 60% on its second run.

---

## ① Why it matters

Every current Claude model has a 1M-token context window. The natural reaction is relief — *finally, I can just put everything in.*

That reaction costs Northwind money and accuracy, in that order.

**Money:** at $4/MTok input on Opus 5.5, a 400K-token context costs $1.60 *per turn*. A twenty-turn investigation is $32 before the agent has produced a single output token. Run forty incidents a day and you are at $1,280/day against a $4,000/month budget.

**Accuracy:** a context stuffed with forty marginally-relevant documents is a context where the three relevant ones are harder to find. Dumping your entire runbook corpus into the window does not make the agent better informed; it makes it less discriminating.

Context engineering is the discipline of deciding what goes in, in what order, and what gets cached. It is the highest-leverage cost lever you have, and it is almost entirely a structuring problem rather than a prompting one.

---

## ② Concept brief

### The context budget

Think of the window as a budget with four tiers that behave differently:

```
┌─────────────────────────────────────────────────────────────────┐
│ TIER 1 · STABLE PREFIX              cached, cheap on reuse      │
│   System prompt · CLAUDE.md · skill metadata · tool definitions │
├─────────────────────────────────────────────────────────────────┤
│ TIER 2 · SESSION-STABLE             cached within the session   │
│   Activated skill bodies · STACK.md · loaded reference files    │
├─────────────────────────────────────────────────────────────────┤
│ TIER 3 · VOLATILE                   full price, every turn      │
│   Tool results · metric queries · log excerpts · the diff       │
├─────────────────────────────────────────────────────────────────┤
│ TIER 4 · CONVERSATIONAL             grows, then gets compacted  │
│   The back-and-forth itself                                      │
└─────────────────────────────────────────────────────────────────┘
```

The whole game is **maximising tiers 1 and 2 and ruthlessly bounding tier 3.** A design where the stable prefix is large and the volatile portion is small is both cheaper and more accurate than one where they are reversed, even at identical total token counts.

### Prompt caching

A stable prefix can be cached and reused across calls at a fraction of the input price. Cache writes cost slightly more than normal input; cache reads cost dramatically less. The break-even is low — typically two or three reuses.

Two rules follow, and they are both about ordering:

**Order matters absolutely.** The cache matches on an exact prefix. One token changed near the beginning invalidates everything after it. So: stable content first, volatile content last. Always.

**Timestamps are prefix poison.** A system prompt beginning `Current time: 2026-11-28T21:03:14Z` has a cache hit rate of zero, forever. If the agent needs the time, give it a tool to ask for the time.

### Progressive disclosure

This is the architectural idea that makes skills work, and it generalises well beyond them. The Agent Skills spec describes three levels:

| Level | What loads | When | Cost |
|---|---|---|---|
| **Metadata** | `name` + `description` | At startup, for *every* installed skill | ~100 tokens each |
| **Instructions** | The full `SKILL.md` body | Only when the skill activates | Recommended < 5,000 tokens |
| **Resources** | `references/`, `scripts/`, `assets/` | Only when the task calls for them | Variable |

Install forty skills and you pay ~4,000 tokens of metadata at startup — one-time, cacheable, trivial. You pay for a skill's *body* only when it is actually relevant.

This inverts the naive design. Instead of "load everything that might help", you load a cheap index and let the agent pull detail on demand. The spec's guidance is to keep `SKILL.md` under 500 lines and move detail into separate reference files.

`oncall-kit`'s triage skill is a clean worked example: four failure classes, four reference files, and the skill loads exactly one — the one matching the symptom. Three quarters of the reference corpus never enters the window.

### Context editing and the memory tool

Two platform features extend what fits in a long-running agent:

- **Context editing** lets you prune stale content mid-session — old tool results that have served their purpose and now just cost money.
- **The memory tool** gives the agent durable storage outside the window, so facts survive compaction.

Both are demonstrated in [`cwc-workshops/building-blocks`](https://github.com/anthropics/cwc-workshops/tree/main/building-blocks), which has one short Python program per feature.

### The rule that prevents unbounded growth

From `oncall-kit`'s triage procedure, on reading the lessons file:

> *Search `lessons.md` for this class's #tag and read the matching entries — never ingest the whole file; it grows unbounded by design.*

That is the general principle stated precisely. Any file that accumulates over time must be **queried, never ingested**. The alternative is an agent whose context cost grows linearly with your incident history until it stops working — and the failure arrives gradually, which makes it worse.

---

## ③ Guided lab (90 min)

### Step 1 — Measure where your tokens go

```bash
cd ~/northwind-aiops
claude
```

Run a realistic triage task, then:

```
> /cost
```

Record the split between input, output and cached tokens. This is your baseline.

Install the **`token-weather`** mod from the playground for a live view of the window above your prompt — a weather icon, fill percentage, and a chart of recent turns. Watching the window fill in real time builds intuition faster than reading about it.

```bash
cd "$MC_REPOS/claude-code-playground/claude-code/mods/token-weather"
cat README.md    # follow the "Run it" section
```

### Step 2 — Build a context budget

Create `docs/policy/context-budget.md` from [`lab-assets/context-budget.md`](lab-assets/context-budget.md). Account for a full incident triage:

| Component | Tier | Est. tokens | Cacheable |
|---|---|---|---|
| System prompt | 1 | 1,200 | ✅ |
| `CLAUDE.md` | 1 | 1,800 | ✅ |
| Skill metadata (12 skills) | 1 | 1,200 | ✅ |
| Tool definitions (MCP) | 1 | 3,400 | ✅ |
| `sev-triage` body | 2 | 2,800 | ✅ |
| One matched reference file | 2 | 1,900 | ✅ |
| `STACK.md` | 2 | 600 | ✅ |
| Matched `lessons.md` entries | 2 | 800 | ⚠️ varies |
| Prometheus query results | 3 | 4,000 | ❌ |
| Log excerpts | 3 | 12,000 | ❌ |
| Deploy history | 3 | 1,500 | ❌ |
| Conversation | 4 | 6,000 | ❌ |
| **Total** | | **~37,200** | **~37% cacheable** |

Thirty-seven thousand tokens — under 4% of the window. **That is the target shape.** If a routine triage is consuming 300K tokens, something is being ingested that should be queried.

### Step 3 — Bound the volatile tier

Tier 3 is where budgets die. Log excerpts are the usual culprit.

❌ **Unbounded** — this is the bug:

```python
logs = loki.query(f'{{service="payment-service"}}', start=t0, end=t1)
context += logs          # could be 400,000 tokens
```

✅ **Bounded** — pre-aggregate, then sample:

```python
logs = loki.query(f'{{service="payment-service"}} |= "error"',
                  start=t0, end=t1, limit=5000)

patterns = cluster_by_template(logs)        # group near-identical lines
top = patterns[:10]

context += render_summary(top)              # ~2,000 tokens
context += render_samples(top, per=2)       # ~1,500 tokens
```

The agent gets the *shape* of 5,000 log lines plus representative examples, for 3,500 tokens instead of 400,000. It is also a better input: ten clustered patterns are easier to reason over than five thousand near-duplicates.

This generalises. **Pre-aggregate outside the model; put the summary plus samples inside it.** Most of what people call context engineering is this one move, applied consistently.

### Step 4 — Verify the cache is working

```python
# evals/cache_check.py
import os
from anthropic import Anthropic

client = Anthropic()

STABLE = open("CLAUDE.md").read() + open(".claude/skills/sev-triage/SKILL.md").read()

def run(volatile_query: str):
    r = client.messages.create(
        model=os.environ["TRIAGE_MODEL"],
        max_tokens=512,
        system=[{
            "type": "text",
            "text": STABLE,
            "cache_control": {"type": "ephemeral"},   # mark the stable prefix
        }],
        messages=[{"role": "user", "content": volatile_query}],
    )
    u = r.usage
    return {
        "input": u.input_tokens,
        "cache_write": getattr(u, "cache_creation_input_tokens", 0),
        "cache_read": getattr(u, "cache_read_input_tokens", 0),
    }

print("run 1 (cold):", run("Triage: payment-service error rate 11%, started 14:03"))
print("run 2 (warm):", run("Triage: order-service p99 3.1s, started 09:40"))
```

Run 1 writes the cache. Run 2 should show a large `cache_read` and a small `input`. If run 2 does not read the cache, your prefix is not byte-identical — look for a timestamp, a UUID, or a dict that serialises in nondeterministic order.

---

## ④ Enterprise hardening (45 min)

### Cost ceilings per workload

```python
CONTEXT_BUDGETS = {
    "alert-classification": 4_000,
    "incident-triage":     50_000,
    "sev1-investigation": 200_000,
    "postmortem":          80_000,
}
```

Enforce them. Exceeding a budget should log a warning and trigger summarisation, not silently cost twenty times more. An agent that quietly grows its context is a cost incident waiting for a month-end invoice.

### Design the stable prefix deliberately

Order the prefix from most-stable to least-stable so that a change low in the stack invalidates as little as possible:

```
1. System prompt          (changes quarterly)
2. CLAUDE.md              (changes weekly)
3. Tool / MCP definitions (changes weekly)
4. Skill metadata         (changes weekly)
5. ── cache breakpoint ──
6. Activated skill body   (changes per task)
7. Volatile content       (changes per turn)
```

### Query, never ingest

Apply the rule to every growing file:

| File | Grows with | Access pattern |
|---|---|---|
| `lessons.md` | Every incident | Grep by class tag, read matched entries |
| `paging-log.md` | Every page | Filter by date range |
| Postmortem archive | Every SEV | Search by service + symptom |
| Metrics | Continuously | Query with a time bound, always |

Make this a lint rule if you can. The first engineer who writes `context += open("lessons.md").read()` will not realise they have introduced a slow leak.

### Watch for the compaction cliff

Long sessions compact automatically — older turns are summarised to free space. Compaction is lossy, and the thing it loses is usually a detail established early that mattered later.

Two defences: write durable findings to files as you go (rule 6, *files over memory*), and prefer several scoped sub-agent investigations over one 200-turn mega-session. Day 17 builds the second pattern properly.

---

## ⑤ Artifact & checkpoint

```bash
cd ~/northwind-aiops
git add docs/policy/context-budget.md evals/cache_check.py
git commit -m "docs(policy): context budget and caching strategy"
```

### Done when

- [ ] `context-budget.md` accounts for every component of a triage, by tier
- [ ] Cached share exceeds 60% on the second run of a repeated task
- [ ] Log ingestion is bounded by pre-aggregation, with a sample strategy
- [ ] Per-workload context ceilings are defined
- [ ] Every growing file has a documented query pattern, not an ingest pattern

### Checkpoint questions

1. Your system prompt starts with the current timestamp. What is your cache hit rate, and why is it that number exactly?
2. A triage consumes 340K tokens. Name the two most likely causes and how you would confirm each.
3. Why does progressive disclosure improve *accuracy*, not just cost?
4. `lessons.md` reaches 50,000 tokens. What breaks, and when do you notice?

---

## 📚 Going deeper

- [Prompt caching](https://docs.claude.com/en/docs/build-with-claude/prompt-caching)
- [Context editing and the memory tool](https://docs.claude.com/en/docs/build-with-claude/context-editing)
- [Agent Skills — progressive disclosure](https://agentskills.io/specification)
- [`cwc-workshops/building-blocks`](https://github.com/anthropics/cwc-workshops/tree/main/building-blocks) — memory tool and context editing in short programs
- [`claude-code-playground` · `token-weather` mod](https://github.com/anthropics/claude-code-playground/tree/main/claude-code/mods/token-weather)

---

<p align="center">
  <a href="day-02-claude-code-setup.md">⬅️ Day 2</a> | <strong>Day 3</strong> | <a href="day-04-security-sandboxing.md">Day 4 ➡️</a>
</p>
