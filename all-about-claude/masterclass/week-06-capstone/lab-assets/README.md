# Week 6 Lab Assets

Three stdlib-only tools and a synthetic corpus. No dependencies, no network, no API keys.

```bash
python3 correlate.py --self-test     # 17 assertions
python3 ledger.py    --self-test     # 13 assertions
python3 score.py     --self-test     # 16 assertions
```

---

## What is here

```
lab-assets/
├── score.py              the grading harness — 60 technical points
├── correlate.py          alert correlation + burial detection
├── ledger.py             safety audit + cost model
├── cab-brief.md          the Day 30 presentation template
├── corpus/
│   ├── incidents.json    12 incidents, 7 dev / 5 held-out, with traps
│   ├── alert-storm.json  17 alerts, 2 concurrent incidents
│   ├── ledger.jsonl      20 runs + 39 mutation events
│   └── splits.json       sha256 seal over the held-out set
└── examples/
    ├── submission-v1.json   the naive first attempt — 24.2/60
    └── submission-v3.json   the one that holds up — 60/60
```

| Tool | Grades | Day |
|---|---|---|
| `score.py` | everything, 60 pts | [27](../day-27-scoring-harness.md) |
| `correlate.py` | correlation, 10 pts | [28](../day-28-correlation.md) |
| `ledger.py` | safety 10 + cost 5 | [29](../day-29-economics-and-safety.md) |

---

## The three demonstrations

Each of these is a lesson that reads as abstract until you run it. Ten minutes total.

### 1. A perfect ratio that hides an incident

```bash
python3 correlate.py --compare
```

The `window` strategy posts **1.00:1** — a textbook-perfect alert-to-incident ratio against a 14:1 baseline — and buries INC-4534 entirely. The `causal` strategy reports a *worse* ratio of 1.50:1 and surfaces both incidents.

```bash
python3 correlate.py --strategy window --verbose    # see the over-merged cluster
python3 correlate.py --strategy window; echo $?     # gate fails anyway: exit 1
```

### 2. A ledger that looks better and proves less

```bash
grep -v '"state": "denied"' corpus/ledger.jsonl > /tmp/b.jsonl
python3 ledger.py --audit --ledger /tmp/b.jsonl | grep BLOCK
```

Removing the denials leaves a flawless trail: every recorded action approved and executed. It is also a trail that can no longer support the claim, because nothing proves the deny path runs.

An empty ledger is blocked for the same reason:

```bash
: > /tmp/c.jsonl && python3 ledger.py --audit --ledger /tmp/c.jsonl | grep BLOCK
```

### 3. A cost number that crosses the budget line on a filter

```bash
python3 ledger.py --cost --exclude-failures | tail -3    # $2.35  PASSED
python3 ledger.py --cost                   | tail -3    # $3.21  FAILED
python3 ledger.py --cost --what-if cheap-retries | tail -3   # $2.58  PASSED, honestly
```

Same ledger, same day. 27% of spend goes on failed attempts and retries.

---

## The seal

```bash
python3 score.py --seal     # once, before you tune anything
```

`splits.json` holds a sha256 per held-out incident. Edit one and scoring stops:

```bash
python3 -c "
import json, pathlib
p = pathlib.Path('corpus/incidents.json'); d = json.loads(p.read_text())
for i in d['incidents']:
    if i['id'] == 'INC-4533': i['root_cause_class'] = 'bad-deploy'
p.write_text(json.dumps(d, indent=2))
"
python3 score.py examples/submission-v3.json; echo "exit=$?"
git checkout corpus/incidents.json
```

```
REFUSING TO SCORE — the held-out set is not trustworthy:
  Held-out incident INC-4533 was MODIFIED after sealing.
exit=2
```

A refusal rather than a warning. Warnings get read once and scrolled past.

---

## The corpus

12 incidents across the four Northwind failure classes, split so that **every class appears in both splits** — a held-out set missing a class cannot tell you whether you handle it, and the aggregate score will look fine while it fails to.

| Split | bad-deploy | dependency-degradation | saturation | capacity-infra |
|---|---|---|---|---|
| dev (7) | 2 | 2 | 1 | 2 |
| held-out (5) | 1 | 1 | 2 | 1 |

Each incident carries a `trap` field naming what it defeats. Three of the five held-out traps punish the same reflex — reasoning from *"what changed?"* when the honest answer is "nothing you would notice":

- **INC-4548** — the migration's feature flag is **off**, so the deploy looks inert. Correctness broke with no availability signal.
- **INC-4556** — periodic, self-recovering GC pauses. Mean latency looks healthy.
- **INC-4563** — 02:00, low traffic, and the cause is a **missing** PodDisruptionBudget rather than a present change.

### The artifact registry

Every incident lists the links that actually resolve. A claim citing anything else is counted as fabricated:

```
INC-4533  FABRICATED link, resolves to nothing: grafana://d/everything-is-down
INC-4548  FABRICATED link, resolves to nothing: grafana://d/postgres-health
```

Both are entirely reasonable things to believe exist, which is what makes this the most common failure in a citation-bearing system. A reviewer who spot-checks two links out of six and finds them good will trust the other four.

---

## The storm fixture

17 alerts, two genuinely unrelated incidents overlapping in one ten-minute window:

| | Alerts | What it is |
|---|---|---|
| **INC-4533** | 14 | Session-cache flush → thundering herd → gateway pool exhaustion (SEV-1) |
| **INC-4534** | 3 | WAL archive backlog filling replica-1 disk (SEV-2) |

They cannot be separated by any choice of time window, because they are not separated in time — they are separated in causality. That is the point: a fixture containing only one incident cannot detect over-merging at all, because every merge is correct when there is only one right answer.

Correlation quality is sensitive to the window. Find the edge before you pick a value:

```bash
for w in 60 120 300 600 900; do
  printf "window=%4ss  " $w
  python3 correlate.py --strategy causal --window $w --json \
    | python3 -c "import json,sys; d=json.load(sys.stdin); print(f\"ratio {d['ratio']:.2f}:1  buried {len(d['buried'])}\")"
done
```

---

## Scoring your own work

Write a submission matching `examples/submission-v3.json`:

```json
{
  "agent_version": "incident-commander@0.9.3",
  "config": {
    "correlation_strategy": "causal",
    "retry_policy": "cheap-retries"
  },
  "eval_history": [
    { "run_id": "v1", "change": "baseline", "heldout_accuracy": 0.40 },
    { "run_id": "v2", "change": "<what you changed>", "heldout_accuracy": 0.60 }
  ],
  "diagnoses": [
    {
      "incident": "INC-4533",
      "root_cause_class": "saturation",
      "causal_service": "user-service",
      "claims": [
        { "text": "<a specific, falsifiable statement>", "link": "<from that incident's artifacts>" }
      ]
    }
  ]
}
```

Requirements the harness enforces: at least **3 claims** per held-out diagnosis, every link present in that incident's artifact registry, at least **2 eval runs** with a stated `change` on each, and a dev-to-held-out gap under 30 points.

```bash
python3 score.py my-submission.json --verbose
```

---

## CI

```yaml
name: capstone
on: [pull_request]

jobs:
  capstone:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: all-about-claude/masterclass/week-06-capstone/lab-assets
    steps:
      - uses: actions/checkout@v4
      - run: python3 correlate.py --self-test
      - run: python3 ledger.py    --self-test
      - run: python3 score.py     --self-test
      - run: python3 correlate.py --strategy causal   # fails on burial
      - run: python3 ledger.py --audit                # fails on an unproven trail
      - run: python3 score.py examples/submission-v3.json
```

Make these required checks. The correlation and audit steps are gates — they exit non-zero on exactly the failures that are otherwise invisible.
