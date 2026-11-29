# Model Routing Policy — Northwind Commerce

> **Day 1 artifact.** Copy to `docs/policy/model-routing-policy.md` and replace the numbers
> with ones you measured. A policy with borrowed numbers is a guess with a template.

**Owner:** Platform Engineering · **Review cadence:** monthly, or when a new model ships
**Budget:** $4,000/month · **Last benchmarked:** _[date you ran `route_bench.py`]_

---

## 1. Model lineup

Verify against [docs.claude.com — Models overview](https://docs.claude.com/en/docs/about-claude/models/overview)
before each review. All current models: 1M context, 128K max output, vision, tool use, adaptive thinking.

| Model | API ID | Input / Output per MTok | Default effort |
|---|---|---|---|
| Claude Fable 5.2 | `claude-fable-5-2` | $8 / $40 | high |
| Claude Opus 5.5 | `claude-opus-5-5` | $4 / $20 | medium |
| Claude Sonnet 5.5 | `claude-sonnet-5-5` | $2 / $10 | high |
| Claude Haiku 5.5 | `claude-haiku-5-5` | from $0.10 / $0.50 | medium |

---

## 2. Logical roles

Code and skills reference **roles**, never literal model IDs. A platform migration becomes a
one-file change; a model upgrade becomes a reviewable config PR.

| Role | Model | Resolved from |
|---|---|---|
| `CLASSIFIER_MODEL` | Haiku 5.5 | `.env` / managed policy |
| `SUMMARY_MODEL` | Sonnet 5.5 | `.env` / managed policy |
| `TRIAGE_MODEL` | Opus 5.5 | `.env` / managed policy |
| `ESCALATION_MODEL` | Fable 5.2 | `.env` / managed policy |

### Platform resolution

| Platform | `TRIAGE_MODEL` resolves to |
|---|---|
| Claude API | `claude-opus-5-5` |
| Amazon Bedrock | `anthropic.claude-opus-5-5` |
| Claude Models on Google Cloud | `claude-opus-5-5` |
| Microsoft Foundry | `claude-opus-5-5` |

> Fable 5.2 on Bedrock is globally routed: `global.anthropic.claude-fable-5-2`.

---

## 3. Workload routing

| # | Workload | Vol/day | Latency | Role | Rationale |
|---|---|---|---|---|---|
| 1 | Slack message: alert vs. chatter | 8,000 | < 1s | `CLASSIFIER` | Binary, high volume. Cost dominates; Haiku clears the bar. |
| 2 | Extract service + severity from payload | 600 | < 1s | `CLASSIFIER` | Structured extraction from a known schema. |
| 3 | Route alert to failure class | 600 | < 2s | `CLASSIFIER` | 4-way classification. Triage re-derives the class from evidence, so a miss costs one lookup — not a wrong diagnosis. |
| 4 | Summarise incident thread → timeline | 40 | < 10s | `SUMMARY` | Low volume but **not narrow**. Needs judgement about what matters. Routing this to Haiku produces summaries nobody trusts. |
| 5 | Full incident triage, 5 tool sources | 40 | < 120s | `TRIAGE` | Long-horizon agentic work with tool use. The default. |
| 6 | Generate blameless postmortem | 12 | < 180s | `SUMMARY` | Long output, structured input, low ambiguity. |
| 7 | PR security review | 250 | < 300s | `TRIAGE` | Missed vulnerabilities are expensive and asymmetric. |
| 8 | SEV-1, contradictory evidence | 2 | < 600s | `ESCALATION` | Meets escalation criteria (§4). |
| 9 | Weekly exec summary | 1 | < 600s | `SUMMARY` | Synthesis over pre-aggregated data. |

---

## 4. Escalation to `ESCALATION_MODEL`

Fable 5.2 costs 2× Opus 5.5 on both input and output. Escalation is a deliberate act with a
stated reason, not a default anyone can reach for.

**All of the following must hold:**

```python
ESCALATION_CRITERIA = {
    "severity": ["SEV-1"],
    "prior_attempt_failed": True,       # TRIAGE_MODEL already tried and fell short
    "contradictory_evidence": True,     # sources disagree
    "max_per_day": 5,                   # hard circuit breaker
}
```

Every escalation logs its trigger. The Day 5 dashboard answers "how often, and was it justified?"

---

## 5. Measured benchmark

Record what you actually ran. Replace this table — do not inherit it.

**Task:** workload #3, alert → failure class, 20 cases from `oncall-kit` ground truth
**Acceptance threshold (set _before_ seeing results):** ≥ 88% accuracy

| Model | Accuracy | Latency/call | Cost / 1k calls | Decision |
|---|---|---|---|---|
| Haiku 5.5 | _0.91_ | _0.6s_ | _$0.14_ | ✅ **Selected** — clears threshold at 1/20th the cost |
| Sonnet 5.5 | _0.96_ | _1.1s_ | _$2.80_ | Rejected — +5pp does not justify 20× |
| Opus 5.5 | _0.96_ | _1.9s_ | _$5.60_ | Rejected — no gain over Sonnet |

> **Method note:** the threshold was fixed before the benchmark ran. Choosing the bar after
> seeing results is how a benchmark justifies whatever you already wanted to do.

---

## 6. Cost projection

| Workload | Vol/mo | Avg in/out tokens | Model | Est. $/mo |
|---|---|---|---|---|
| 1–3 classification | 273,000 | 800 / 20 | Haiku | _$25_ |
| 4 summaries | 1,200 | 12,000 / 1,500 | Sonnet | _$47_ |
| 5 triage | 1,200 | 37,000 / 3,000 | Opus | _$250_ |
| 6 postmortems | 360 | 25,000 / 6,000 | Sonnet | _$40_ |
| 7 PR review | 7,500 | 18,000 / 2,000 | Opus | _$840_ |
| 8 escalation | 60 | 60,000 / 8,000 | Fable | _$48_ |
| 9 exec summary | 4 | 40,000 / 5,000 | Sonnet | _$1_ |
| **Total** | | | | **_~$1,251_** |

Against a $4,000 budget. Headroom absorbs growth and the cache-miss tax when caching regresses.

> Projections assume the caching strategy in `context-budget.md` holds. Validate against the
> Day 5 cost-by-model panel at the first monthly review — real traffic will contradict part
> of this, and finding out which part is the point.

---

## 7. Deprecation & upgrades

- **Pin aliases, not dated snapshots**, so improvements are inherited automatically.
- **Run the eval suite before an alias moves.** Owner: Platform Engineering.
- Current retirement floors: 5.5 family not sooner than Sept/Oct 2027; Fable 5.2 not sooner
  than Nov 2027. Verify at [model deprecations](https://docs.claude.com/en/docs/about-claude/model-deprecations).

---

## 8. Data residency

| Workload | Platform | Why |
|---|---|---|
| 1–3 classification | _[fill in]_ | Alert metadata only |
| 5 triage | _[fill in]_ | May touch `user-service` data — check EU obligations |
| 7 PR review | _[fill in]_ | Source code |

Inference location is determined by platform, not by model. Where residency obligations exist,
this policy is also a compliance document.

---

## 9. Review log

| Date | Change | Driver |
|---|---|---|
| _[date]_ | Initial policy | Day 1 |
