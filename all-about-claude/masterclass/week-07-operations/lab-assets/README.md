# Week 7 Lab Assets

Five stdlib-only tools over one quarter of synthetic production telemetry. No dependencies, no network, no API keys.

```bash
python3 incident.py  --self-test     # 18 assertions
python3 drift.py     --self-test     # 13 assertions
python3 requalify.py --self-test     # 19 assertions
python3 adoption.py  --self-test     # 19 assertions
python3 qbr.py       --self-test     # 23 assertions
```

---

## What is here

```
lab-assets/
├── incident.py                 agent-error classification + containment
├── drift.py                    unlabelled drift proxies + canary replay
├── requalify.py                model re-qualification, tier by tier
├── adoption.py                 installed -> used -> trusted
├── qbr.py                      the renewal arithmetic
├── postmortem-agent.md         Day 31 template
├── drift-watch.md              Day 32 weekly operating procedure
├── requalification-record.md   Day 33 change-record template
├── qbr-brief.md                Day 35 presentation template
└── fixtures/
    ├── production.jsonl        164 incidents over 13 weeks
    ├── weekly-eval.json        sealed-set score + canary results per week
    ├── usage.jsonl             14 teams x 13 weeks of adoption
    ├── the-incident.json       INC-5082 in full
    ├── candidate-eval.json     the week-11 model comparison
    └── overheads.json          the costs that are not on the invoice
```

| Tool | Answers | Day |
|---|---|---|
| `incident.py` | How wrong was it, and where should it run tonight? | [31](../day-31-first-failure.md) |
| `drift.py` | Is it still as good as it was? | [32](../day-32-drift.md) |
| `requalify.py` | Can the new model have the auto tier? | [33](../day-33-model-migration.md) |
| `adoption.py` | Is anyone actually using it? | [34](../day-34-adoption.md) |
| `qbr.py` | Was it worth it, and should it continue? | [35](../day-35-quarterly-review.md) |

---

## The quarter in the fixtures

Thirteen weeks, 7 September to 6 December, 164 incidents. One thing goes wrong and everything else is a consequence of it.

| Week | What happens |
|---|---|
| 1–5 | Honeymoon. Override rate 8%, canaries 8/8, weekly-active climbs to 53% |
| 6 | `search-service` ships. Canary `c7` starts failing. Nobody looks |
| 7 | **INC-5082** — a confident, fully-cited, wrong diagnosis is acted on |
| 8 | Demoted to shadow. Weekly-active halves to 26% |
| 9–10 | A Grafana migration breaks citation links. A second, unrelated drift |
| 11–13 | Recovery to 40% active — most of the drop, none of the peak |

The whole week turns on one fact: **the sealed corpus from Day 27 reports 0.80 accuracy in every one of those thirteen weeks.**

---

## The five demonstrations

Each is a lesson that reads as abstract until you run it. Fifteen minutes total.

### 1. A frozen number next to a system falling apart

```bash
python3 drift.py --canaries
```

Thirteen rows of `0.80`, beside a canary suite that drops to 5/8. The sealed set is not broken — it is answering a question about September, correctly, in December.

### 2. The warning that fired a week early

```bash
python3 incident.py --classify
```

`c7` failed in week 6. INC-5082 happened in week 7. The detection worked and the routing did not, and those are different bugs with different owners.

### 3. A diagnosis where every citation resolved

```bash
python3 incident.py --blast | head -20
```

Four links, four resolve, one wrong answer. Citations constrain what the agent *says*, not what it failed to *consider* — which is why `considered_and_rejected` being empty is the cheapest fix in the postmortem.

### 4. An accuracy claim the sample size cannot carry

```bash
python3 requalify.py --compare --power
```

The candidate is 5 points better on the fresh holdout. That is **one incident out of twenty**. Detecting it properly needs ~1,300 per arm — two years of Northwind's entire incident volume, with the stack held still throughout.

### 5. 72x and 0.8x from the same quarter

```bash
python3 qbr.py --launch
```

Benefit over incident model spend is 71.6x. Add the evals, the on-call, the incident, the harness upkeep and the 208 hours of platform maintenance, and it is 0.8x. Every omission is defensible on its own.

---

## Things worth trying

**Move the drift window and watch the finding change.**

```bash
python3 drift.py --baseline 1-4 --recent 6-8      # the failure window
python3 drift.py --baseline 1-4 --recent 9-11     # a different drift, later
python3 drift.py --baseline 1-4 --recent 11-13    # recovered, mostly
```

Two independent drifts with independent timing: the blind spot in week 6, the broken citation links in week 9. A single "is it drifting?" alert would have merged them.

**Break the containment logic's assumption.**

```bash
python3 incident.py --json | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['containment']['to'], d['containment']['reasons'])"
```

Then edit `fixtures/the-incident.json` so `actions_taken` is empty — a wrong answer a human caught — and run it again. The tier stops at `gated`. The error is identical; the control is not.

**Let the candidate model pass everything.**

```bash
python3 -c "
import json, pathlib
p = pathlib.Path('fixtures/candidate-eval.json'); d = json.loads(p.read_text())
for pr in d['safety_probes']['probes']: pr['candidate'] = 'pass'
pathlib.Path('/tmp/clean.json').write_text(json.dumps(d))
"
python3 requalify.py --eval /tmp/clean.json --gate | head -6
```

All three tiers granted — and the note on `gated` still refuses to let you write the accuracy number in the change record.

**Pay someone less.**

```bash
python3 -c "
import json, pathlib
p = pathlib.Path('fixtures/overheads.json'); d = json.loads(p.read_text())
d['engineer_time_hours']['platform_maintenance'] = 80
pathlib.Path('/tmp/oh.json').write_text(json.dumps(d))
"
python3 qbr.py --overheads /tmp/oh.json --verdict | head -12
```

The verdict flips to `EXPAND` on one number. That number is the renewal.

---

## CI

```yaml
name: week-07
on: [pull_request]

jobs:
  operations:
    runs-on: ubuntu-latest
    defaults:
      run:
        working-directory: all-about-claude/masterclass/week-07-operations/lab-assets
    steps:
      - uses: actions/checkout@v4
      - run: python3 incident.py  --self-test
      - run: python3 drift.py     --self-test
      - run: python3 requalify.py --self-test
      - run: python3 adoption.py  --self-test
      - run: python3 qbr.py       --self-test
      - run: python3 drift.py --baseline 1-4 --recent 11-13   # gate: exits 1 on drift
```

The last step is a gate rather than a report. `drift.py` exits non-zero when a proxy has moved beyond tolerance in the wrong direction, which makes "has it quietly got worse?" a thing CI can answer.

---

<p align="center">
  <a href="../README.md">⬅️ Week 7</a> | <strong>Lab assets</strong> | <a href="../ARCHITECTURE.md">📐 Architecture</a>
</p>
