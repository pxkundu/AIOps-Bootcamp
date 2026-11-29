# Day 1 — The Model Landscape & Routing Economics

> **Artifact:** `docs/policy/model-routing-policy.md`
> **Done when:** your policy names a model per workload with a stated cost and latency rationale.

---

## ① Why it matters

Northwind has $4,000/month approved for one quarter. The current model lineup spans **$0.10 to $8.00 per million input tokens** — an 80× range. Route every workload to the most capable model and you burn the quarter's budget in eleven days. Route everything to the cheapest and your triage agent misclassifies incidents, someone notices, and the programme loses its credibility in a single postmortem.

Model routing is the first real engineering decision in this program, and it is one most teams make by accident.

The failure mode is specific and worth naming: a team picks the flagship model during the prototype because they want the demo to work, never revisits it, and discovers in month three that 70% of their spend is a classifier deciding whether a Slack message is an alert — a job a model costing 1/40th as much does equally well.

---

## ② Concept brief

### The current lineup

Four models are in the primary lineup, plus a specialised family. All of them share a **1M-token context window**, **128K max output**, vision, tool use, and adaptive thinking.

| Model | API ID | Input / Output per MTok | Default effort | Positioned for |
|---|---|---|---|---|
| **Claude Fable 5.2** | `claude-fable-5-2` | $8 / $40 | high | Demanding reasoning, long-horizon agentic work |
| **Claude Opus 5.5** | `claude-opus-5-5` | $4 / $20 | medium | Long-running agentic coding and knowledge work |
| **Claude Sonnet 5.5** | `claude-sonnet-5-5` | $2 / $10 | high | Best speed-to-intelligence balance |
| **Claude Haiku 5.5** | `claude-haiku-5-5` | from $0.10 / $0.50 | medium | High-volume, latency-sensitive: classification, extraction, routing |
| **Claude Mythos 5.2** | `claude-mythos-5-2` | $8 / $40 | — | Specialised family |

Anthropic's own guidance is to **start with Opus 5.5 for most workloads**, and reach for Fable 5.2 when the task is demanding reasoning or long-horizon agentic work — or when your evals on Opus 5.5 at higher effort still fall short.

Note the shape of that advice. It is not "use the most expensive model." It is "start at the sensible default, and let *evals* tell you when to escalate." That is the posture this whole program takes.

> **Always verify current IDs and pricing** at [docs.claude.com — Models overview](https://docs.claude.com/en/docs/about-claude/models/overview). Model lineups move faster than curricula.

### Model IDs differ by platform

If Northwind routes through a cloud provider, the ID changes but the model does not:

| Platform | Example ID for Opus 5.5 |
|---|---|
| Claude API | `claude-opus-5-5` |
| Amazon Bedrock | `anthropic.claude-opus-5-5` |
| Claude Models on Google Cloud | `claude-opus-5-5` |
| Microsoft Foundry | `claude-opus-5-5` |
| Claude Platform on AWS | `claude-opus-5-5` |

Fable 5.2 on Bedrock is globally routed: `global.anthropic.claude-fable-5-2`.

**Enterprise implication:** your routing policy should name *logical roles* (`TRIAGE_MODEL`, `CLASSIFIER_MODEL`) and resolve them to platform-specific IDs through configuration. Hardcoding `claude-opus-5-5` across forty files means a platform migration is a forty-file change.

### Effort and adaptive thinking

Current models think adaptively — on Fable 5.2 and Opus 5.5 it is always on. The **effort** parameter is the lever you actually control, and it is a second cost axis independent of model choice.

This matters more than it sounds. A cheaper model at high effort sometimes beats a pricier model at low effort, for less money. You cannot reason your way to which — you have to measure it. The `rightmodel/` workshop in [`cwc-workshops`](https://github.com/anthropics/cwc-workshops) exists precisely to sweep an eval suite across models *and* inference parameters to find the best quality-per-dollar and quality-per-second configuration. You will run exactly this pattern on Day 19.

### The routing heuristic

```mermaid
flowchart TD
    S["Incoming workload"] --> Q1{"High volume?<br/>>1000 calls/day"}
    Q1 -->|Yes| Q2{"Narrow task?<br/>classify / extract / route"}
    Q2 -->|Yes| H["<b>Haiku 5.5</b><br/>$0.10 in · fastest"]
    Q2 -->|No| SO["<b>Sonnet 5.5</b><br/>$2 in · fast"]
    Q1 -->|No| Q3{"Long-horizon agentic?<br/>multi-step, tool-using"}
    Q3 -->|No| SO
    Q3 -->|Yes| O["<b>Opus 5.5</b><br/>$4 in · the default"]
    O --> Q4{"Evals still short<br/>at higher effort?"}
    Q4 -->|Yes| F["<b>Fable 5.2</b><br/>$8 in · escalation"]
    Q4 -->|No| O

    style H fill:#4ECDC4,color:#000
    style SO fill:#6c5ce7,color:#fff
    style O fill:#FF6B6B,color:#fff
    style F fill:#1a1a2e,color:#fff
```

The decisive question is the second one: **is the task narrow?** Volume tells you cost matters; narrowness tells you a small model can actually do it. A high-volume task that is *not* narrow — summarising incident threads, say — is a Sonnet job, not a Haiku job, and routing it to Haiku to save money produces summaries nobody trusts.

---

## ③ Guided lab (90 min)

### Step 1 — Inventory Northwind's workloads

Nine real workloads, drawn from the scenario. Before reading ahead, fill in the model column yourself.

| # | Workload | Volume/day | Latency need | Your call |
|---|---|---|---|---|
| 1 | Classify inbound Slack messages: alert vs. chatter | ~8,000 | < 1s | |
| 2 | Extract service name + severity from an alert payload | ~600 | < 1s | |
| 3 | Route an alert to the right failure class | ~600 | < 2s | |
| 4 | Summarise an incident thread into a timeline | ~40 | < 10s | |
| 5 | Full incident triage with tool use across 5 sources | ~40 | < 120s | |
| 6 | Generate a blameless postmortem document | ~12 | < 180s | |
| 7 | Review a PR for security issues | ~250 | < 300s | |
| 8 | Root-cause a SEV-1 with contradictory evidence | ~2 | < 600s | |
| 9 | Weekly exec summary across all incidents | ~1 | < 600s | |

### Step 2 — Measure, do not guess

Pick workload #3 — alert classification into a failure class. Run the same twenty fixture alerts through Haiku 5.5 and Sonnet 5.5 and compare accuracy against the answer key.

```bash
cd ~/northwind-aiops
mkdir -p evals && cd evals
```

```python
# evals/route_bench.py
"""Compare models on alert→failure-class routing against oncall-kit ground truth."""
import json, os, time, pathlib
from anthropic import Anthropic

client = Anthropic()
CORPUS = pathlib.Path(os.environ["MC_REPOS"]) / "oncall-kit" / "test-fixtures"
CLASSES = ["bad-deploy", "dependency-degradation", "saturation", "capacity-infra"]

PROMPT = """Classify this alert into exactly one failure class.
Respond with only the class name, nothing else.

Classes: {classes}

Alert:
{alert}"""

# Pricing per million tokens — verify against docs.claude.com before trusting the output
PRICING = {
    "claude-haiku-5-5":  (0.10, 0.50),
    "claude-sonnet-5-5": (2.00, 10.00),
    "claude-opus-5-5":   (4.00, 20.00),
}


def load_cases(limit=20):
    truth = json.loads((CORPUS / "ground-truth.json").read_text())
    cases = []
    for inc_id, meta in list(truth.items())[:limit]:
        thread = CORPUS / "corpus" / "threads" / f"{inc_id}.md"
        if thread.exists():
            cases.append((inc_id, thread.read_text()[:4000], meta))
    return cases


def bench(model, cases):
    correct = in_tok = out_tok = 0
    t0 = time.time()
    for inc_id, alert, meta in cases:
        r = client.messages.create(
            model=model,
            max_tokens=16,
            messages=[{"role": "user", "content": PROMPT.format(
                classes=", ".join(CLASSES), alert=alert)}],
        )
        answer = r.content[0].text.strip().lower()
        in_tok += r.usage.input_tokens
        out_tok += r.usage.output_tokens
        # Adapt this comparison to your corpus's ground-truth schema
        if answer in json.dumps(meta).lower():
            correct += 1

    pin, pout = PRICING[model]
    cost = (in_tok / 1e6) * pin + (out_tok / 1e6) * pout
    return {
        "model": model,
        "accuracy": round(correct / len(cases), 3),
        "latency_s": round((time.time() - t0) / len(cases), 2),
        "cost_per_1k_calls": round(cost / len(cases) * 1000, 2),
    }


if __name__ == "__main__":
    cases = load_cases()
    print(f"Benchmarking {len(cases)} cases\n")
    for m in PRICING:
        print(bench(m, cases))
```

```bash
uv pip install anthropic
python3 route_bench.py
```

### Step 3 — Read the result honestly

You are looking for the **cheapest model whose accuracy clears your threshold** — not the most accurate one.

For a routing step that feeds a human-reviewed triage, 90% accuracy at 1/20th the cost usually beats 96% at full price: the triage skill re-derives the class from evidence anyway, so a routing miss costs one extra lookup, not a wrong diagnosis. For a step whose output is customer-facing or irreversible, that trade inverts completely.

Write down the threshold *and the reasoning* before you look at the numbers. Deciding the bar after seeing the results is how every benchmark justifies whatever you already wanted to do.

### Step 4 — Write the policy

```bash
mkdir -p ~/northwind-aiops/docs/policy
```

Use [`lab-assets/model-routing-policy.md`](lab-assets/model-routing-policy.md) as your starting point. It is filled in for Northwind — replace the numbers with yours.

---

## ④ Enterprise hardening (45 min)

### Resolve roles, not IDs

```bash
# .env.example — committed; real .env is gitignored
CLAUDE_PLATFORM=bedrock          # anthropic | bedrock | vertex | foundry

TRIAGE_MODEL=anthropic.claude-opus-5-5
CLASSIFIER_MODEL=anthropic.claude-haiku-5-5
SUMMARY_MODEL=anthropic.claude-sonnet-5-5
ESCALATION_MODEL=global.anthropic.claude-fable-5-2
```

Every agent and script reads `$TRIAGE_MODEL`, never a literal ID. Platform migration becomes a one-file change, and a model upgrade becomes a config PR that a human reviews.

### Guard the escalation path

Fable 5.2 costs 2× Opus 5.5 on input and 2× on output. Escalation to it should be a deliberate act with a stated reason, not a default anyone can reach for.

```python
ESCALATION_CRITERIA = {
    "severity": ["SEV-1"],
    "prior_attempt_failed": True,
    "contradictory_evidence": True,
    "max_per_day": 5,            # hard circuit breaker
}
```

Log every escalation with its trigger. On Day 5 you will put a Grafana panel on top of this, and "how often do we escalate, and was it justified?" becomes a question with an answer.

### Plan for deprecation

Models have retirement dates — currently not sooner than September 2027 for the 5.5 family and November 2027 for Fable 5.2. Pin **aliases** in production rather than dated snapshots so you inherit improvements, but run your eval suite against a new model *before* the alias moves under you. Day 19 builds that harness; today, just note in your policy which models you pin and who owns re-running evals when a new one ships.

### Data residency

Which platform you route through determines where inference happens. If Northwind has EU data-residency obligations for `user-service` data, the routing policy is also a compliance document. Note the platform per workload, not just the model.

---

## ⑤ Artifact & checkpoint

**Commit:**

```bash
cd ~/northwind-aiops
git add docs/policy/model-routing-policy.md evals/route_bench.py .env.example
git commit -m "docs(policy): model routing policy with measured benchmarks"
```

### Done when

- [ ] Every one of the nine workloads has an assigned model
- [ ] At least one assignment is backed by a benchmark you ran, not an assumption
- [ ] Models are referenced by logical role, resolved through configuration
- [ ] Escalation to the premium tier has explicit criteria and a circuit breaker
- [ ] The policy names a platform per workload and an owner for re-running evals

### Checkpoint questions

1. Workload #4 (summarise an incident thread, 40/day) — Haiku or Sonnet? What makes this *not* a Haiku job despite the low volume?
2. Your classifier hits 91% on Haiku and 96% on Sonnet. Sonnet is 20× the price. What do you need to know about the downstream consumer before you can choose?
3. A new model ships at half the price of your current default. What has to happen before you move production traffic?
4. Why does naming `TRIAGE_MODEL` rather than `claude-opus-5-5` matter more at 180 engineers than at 5?

---

## 📚 Going deeper

- [Models overview](https://docs.claude.com/en/docs/about-claude/models/overview) — current lineup, IDs per platform, retirement dates
- [Choosing a model](https://docs.claude.com/en/docs/about-claude/models/choosing-a-model) and [Optimizing for cost and intelligence](https://docs.claude.com/en/docs/about-claude/models/cost-optimization)
- [`cwc-workshops/rightmodel`](https://github.com/anthropics/cwc-workshops/tree/main/rightmodel) — sweeping an eval suite across models and effort levels
- [`cwc-workshops/building-blocks`](https://github.com/anthropics/cwc-workshops/tree/main/building-blocks) — six short programs, one per platform feature, including effort

---

<p align="center">
  <a href="README.md">⬅️ Week 1</a> | <strong>Day 1</strong> | <a href="day-02-claude-code-setup.md">Day 2 ➡️</a>
</p>
