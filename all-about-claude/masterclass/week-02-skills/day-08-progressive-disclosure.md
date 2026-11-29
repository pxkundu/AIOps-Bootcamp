# Day 8 — Progressive Disclosure, References & Scripts

> **Artifact:** a refactored `sev-triage` skill pack with scripts
> **Done when:** `SKILL.md` is under 500 lines and reference files load only when their class is matched.

---

## ① Why it matters

Your Day 7 skill works. Over the next quarter it will get worse, and the mechanism is worth understanding before it happens to you.

Every incident teaches something. Someone adds a correlation row. A new failure mode appears and gets a paragraph. An edge case gets a caveat. Each addition is individually justified and individually small. Eight weeks later `SKILL.md` is 1,400 lines, it loads in full on every activation, and two things have gone wrong at once:

**It costs more.** 1,400 lines is roughly 14,000 tokens per activation, 40 times a day.

**It works worse.** This is the part people do not expect. An agent reading 1,400 lines of instructions — 90% irrelevant to the incident in front of it — struggles to extract what matters. The documented symptom is agents pursuing unproductive paths triggered by instructions that do not apply to the current task.

Progressive disclosure is the structural answer, and today you apply it properly: a thin routing body, four references of which exactly one loads, and scripts for the work that should never be done by a language model at all.

---

## ② Concept brief

### The three levels, as a budget

| Level | Loads | When | Recommended budget |
|---|---|---|---|
| **Metadata** | `name` + `description` | Startup, every skill | ~100 tokens |
| **Instructions** | `SKILL.md` body | On activation | **< 500 lines / ~5,000 tokens** |
| **Resources** | `references/`, `scripts/`, `assets/` | On demand | Unlimited |

The spec's guidance is explicit: keep `SKILL.md` under 500 lines and 5,000 tokens — "just the core instructions the agent needs on every run." When a skill legitimately needs more, that content moves to `references/`.

### What belongs at each level

The question for every piece of content: **does the agent need this on every single run, or only sometimes?**

| Content | Level | Why |
|---|---|---|
| How to classify a symptom | Body | Every run |
| The output format | Body | Every run |
| Standing-rule citations | Body | Every run |
| What a saturation incident looks like | `references/saturation.md` | Only when it is saturation |
| The PromQL for pool utilisation | `references/saturation.md` | Only then |
| Clustering 5,000 log lines | `scripts/` | Deterministic — should not be a model's job |
| The postmortem template | `assets/` | Only at write time |

### Reference files: small and many

The spec's advice is to keep individual reference files focused, because agents load them on demand and smaller files mean less context.

The arithmetic is the whole argument. One 7,600-token `failure-classes.md` versus four 1,900-token files:

- **Monolith:** every activation pays 7,600 tokens, 75% of it irrelevant
- **Split:** every activation pays 1,900 tokens, all relevant

Same content, same information, quarter of the cost — and a sharper input. For reference files over ~300 lines, include a table of contents so the agent can navigate without reading everything.

### Organising by variant

When a skill spans several domains, organise by variant so exactly one loads. From `skill-creator`:

```
cloud-deploy/
├── SKILL.md              (workflow + selection logic)
└── references/
    ├── aws.md
    ├── gcp.md
    └── azure.md
```

Your `sev-triage` is the same shape, with failure classes instead of clouds.

### Scripts: the part people skip

A `scripts/` directory holds executable code the agent runs. Scripts matter for a reason beyond convenience: **they can execute without being loaded into context.**

Use a script whenever the work is deterministic and repetitive:

| Task | Script or model? |
|---|---|
| Clustering 5,000 log lines into templates | **Script** — deterministic, and 5,000 lines must never enter context |
| Computing a p99 from raw samples | **Script** — arithmetic |
| Diffing two ArgoCD manifests | **Script** — structural |
| Deciding whether a diff explains a latency spike | **Model** — judgement |
| Weighing contradictory evidence | **Model** — judgement |

The log-clustering case is your Day 3 context lesson in executable form. The script reads 5,000 lines and returns ten patterns with counts. The agent sees 2,000 tokens instead of 400,000, and gets a better input.

Scripts should be self-contained or clearly document dependencies, include helpful error messages, and handle edge cases gracefully — the agent will run them unattended, and a script that dies with a bare traceback wastes a turn.

### Pointing at references well

How you reference a file determines whether it loads at the right moment. Be explicit about *when*:

❌ **Vague** — the agent cannot tell when this applies:
```markdown
See `references/saturation.md` for more information.
```

✅ **Conditional** — names the trigger:
```markdown
If the signal is a utilisation or queue metric growing monotonically,
read `references/saturation.md` before running any checks. Do not read
the other reference files — a wrong class sends the investigation down
the wrong path, and reading all four costs 4× for no benefit.
```

That second sentence does real work. Without it agents sometimes read every reference "to be thorough", which defeats the entire architecture.

---

## ③ Guided lab (90 min)

### Step 1 — Measure what you have

```bash
cd ~/northwind-aiops/.claude/skills/sev-triage
wc -l SKILL.md references/*.md
```

Estimate tokens — roughly `chars / 3.5`:

```bash
for f in SKILL.md references/*.md; do
  printf "%-45s %6d lines  ~%6d tokens\n" "$f" "$(wc -l < "$f")" "$(( $(wc -c < "$f") / 4 ))"
done
```

Then compute the number that matters: **tokens loaded for one `bad-deploy` incident.** Body + one reference + `STACK.md` + matched lessons. Write it down — you are about to improve it.

### Step 2 — Refactor the body down

Go through `SKILL.md` and move anything class-specific into its reference. Keep only: the procedure, the classification table, the output format, standing-rule citations.

Target shape — roughly 120 lines:

```markdown
---
name: sev-triage
description: >
  [your Day 6-tuned description]
---

# Severity Triage

Standing rules in `CLAUDE.md` apply — especially rule 1 (propose, don't act),
rule 4 (every claim carries a link), rule 5 (data before theory).

## Procedure

1. **Load context.** Read `ONCALL.md` (policy) and `STACK.md` (bindings).
   Files over memory (rule 6).

2. **Pin the onset minute from metrics** — before reading any thread.
   Human memory dates onset wrong; the metric does not.

3. **Classify the symptom** and load EXACTLY ONE reference:

   | Signal that moved | Load |
   |---|---|
   | Error rate stepped up near a release | `references/bad-deploy.md` |
   | Latency rose, upstream slowed first | `references/dependency-degradation.md` |
   | Utilisation or queue grew monotonically | `references/saturation.md` |
   | Pods pending, OOMKills, nodes unschedulable | `references/capacity-infra.md` |
   | None of the above | No reference — say so explicitly and work from first principles: timeline, then blast radius, then narrow. |

   Do not read the other references. A wrong class sends the investigation
   down the wrong path; reading all four costs 4× for nothing.

4. **Check `lessons.md`** — grep for this class's tag and read only matching
   entries. Never ingest the file; it grows unbounded by design.

5. **Correlate before committing.** Sweep other alert channels for the same
   window. Five alerts are frequently one incident.

6. **Run the reference's first checks in order**, stopping when the timeline
   explains the symptom.

7. **Apply the correlation table**, verifying any candidate against the timeline.

8. **Post the diagnosis** in the format below.

9. **STOP.** Propose; never execute. (Rule 1.)

## Output format

[the six-line diagnosis block from Day 7]

## Scripts

- `scripts/cluster_logs.py` — collapse raw log lines into templates with
  counts. ALWAYS use this instead of reading log output directly; raw logs
  will blow the context budget and are a worse input than the clusters.
- `scripts/timeline.py` — assemble a merged change timeline from the
  `deploys`, `flags` and `code` bindings for a given window.
```

### Step 3 — Write the log-clustering script

This is the single highest-value script in the pack.

```python
#!/usr/bin/env python3
"""Collapse raw log lines into templates with counts.

Turns 5,000 near-identical lines into ~10 patterns the agent can reason
over. Reads stdin or a file; writes a compact markdown summary to stdout.

    cluster_logs.py --samples 2 < raw.log
    cluster_logs.py --samples 2 --top 15 raw.log
"""
import argparse, re, sys
from collections import Counter, defaultdict

# Order matters: most specific first, so a UUID is not eaten by the hex rule.
NORMALISERS = [
    (re.compile(r"\b[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}\b"), "<UUID>"),
    (re.compile(r"\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}\S*"), "<TS>"),
    (re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}(?::\d+)?\b"), "<IP>"),
    (re.compile(r"\b[0-9a-fA-F]{12,}\b"), "<HEX>"),
    (re.compile(r"\b\d+(?:\.\d+)?(ms|s|MB|GB|KB)\b"), r"<NUM>\1"),
    (re.compile(r"\b\d+\b"), "<N>"),
    (re.compile(r'"[^"]{24,}"'), '"<STR>"'),
]


def template(line: str) -> str:
    for pattern, repl in NORMALISERS:
        line = pattern.sub(repl, line)
    return line.strip()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("file", nargs="?", help="log file; omit to read stdin")
    ap.add_argument("--top", type=int, default=10, help="patterns to report")
    ap.add_argument("--samples", type=int, default=2, help="examples per pattern")
    args = ap.parse_args()

    src = open(args.file) if args.file else sys.stdin
    counts, examples = Counter(), defaultdict(list)

    total = 0
    for line in src:
        if not line.strip():
            continue
        total += 1
        key = template(line)
        counts[key] += 1
        if len(examples[key]) < args.samples:
            examples[key].append(line.rstrip())

    if not total:
        print("No log lines read. Check the query window and the binding.")
        return 1

    top = counts.most_common(args.top)
    covered = sum(c for _, c in top)

    print(f"# Log clusters\n")
    print(f"{total:,} lines → {len(counts):,} patterns. "
          f"Top {len(top)} cover {covered/total:.0%}.\n")

    for i, (tmpl, count) in enumerate(top, 1):
        print(f"## {i}. ×{count:,} ({count/total:.1%})\n")
        print(f"`{tmpl[:200]}`\n")
        for ex in examples[tmpl]:
            print(f"    {ex[:200]}")
        print()

    if (tail := total - covered) > 0:
        print(f"_{tail:,} lines ({tail/total:.0%}) in {len(counts)-len(top):,} "
              f"rarer patterns — re-run with a higher --top if the cause is not above._")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

Test it honestly, on real volume:

```bash
chmod +x scripts/cluster_logs.py
# 5,000 synthetic lines with a few distinct shapes
python3 - <<'PY' > /tmp/raw.log
import random, uuid
for i in range(5000):
    r = random.random()
    if r < 0.7:
        print(f"2026-11-29T14:0{i%6}:11Z INFO order-service req={uuid.uuid4()} status=200 dur={random.randint(10,90)}ms")
    elif r < 0.95:
        print(f"2026-11-29T14:0{i%6}:11Z ERROR payment-service req={uuid.uuid4()} upstream timeout after 3000ms")
    else:
        print(f"2026-11-29T14:0{i%6}:11Z WARN api-gateway pool exhausted active={random.randint(95,100)} max=100")
PY

python3 scripts/cluster_logs.py --top 5 /tmp/raw.log
wc -c /tmp/raw.log            # input size
python3 scripts/cluster_logs.py --top 5 /tmp/raw.log | wc -c    # output size
```

The ratio between those last two numbers is the lesson. Write it in your notes.

### Step 4 — Split the references

Four files, each with the same four sections, each self-contained:

```
references/
├── bad-deploy.md               (deepest — Northwind's most common class)
├── dependency-degradation.md
├── saturation.md
└── capacity-infra.md
```

Start from [`lab-assets/sev-triage/references/`](lab-assets/sev-triage/references/). Keep each under ~250 lines; add a table of contents past 300.

A useful convention from `oncall-kit`: the classification table in `SKILL.md` **must match the files actually present in `references/`**, and if they have diverged, trust the directory and flag the drift. State that in the body — it turns a silent failure into a reported one.

### Step 5 — Measure the improvement

```bash
for f in SKILL.md references/*.md; do
  printf "%-45s %6d lines  ~%6d tokens\n" "$f" "$(wc -l < "$f")" "$(( $(wc -c < "$f") / 4 ))"
done
```

Recompute tokens for one `bad-deploy` incident and compare to Step 1. Then verify behaviour, which matters more than the arithmetic:

```bash
cd ~/northwind-aiops && claude
```

```
> order-service p99 climbed from 400ms to 3.1s over twenty minutes.
> No deploys, no config changes, no errors. Investigate.
```

Watch which reference loads. It should read `saturation.md` or `dependency-degradation.md` — **one of them, not all four.** If it reads several, your step-3 instruction is not emphatic enough.

---

## ④ Enterprise hardening (45 min)

### Budget the pack

Add to `docs/policy/context-budget.md`:

| Component | Tokens | Loaded |
|---|---|---|
| `sev-triage` metadata | ~110 | Always |
| `sev-triage` body | ~1,400 | On activation |
| One matched reference | ~1,900 | On classification |
| `STACK.md` | ~600 | On activation |
| Matched `lessons.md` entries | ~800 | On lookup |
| **Per-incident total** | **~4,800** | |

Against the 50,000-token `incident-triage` ceiling from Day 3, that leaves ample room for the volatile tier — which is where it should go.

### Guard against regrowth

Entropy pushes the body back up, one justified paragraph at a time. Automate the pushback:

```bash
# scripts/check-skill-size.sh
#!/usr/bin/env bash
set -euo pipefail
fail=0

for md in .claude/skills/*/SKILL.md; do
  lines=$(wc -l < "$md")
  if (( lines > 500 )); then
    echo "✗ $md: $lines lines (limit 500) — move detail to references/"
    fail=1
  elif (( lines > 400 )); then
    echo "⚠ $md: $lines lines — approaching the limit"
  fi
done

for ref in .claude/skills/*/references/*.md; do
  lines=$(wc -l < "$ref")
  (( lines > 300 )) && echo "⚠ $ref: $lines lines — add a table of contents"
done

exit $fail
```

Wire it into the CI job you build on Day 15. A PR that pushes a skill over 500 lines should fail with a message that tells the author what to do about it.

### Treat scripts as code

A `scripts/` directory is a supply-chain surface. It runs on an engineer's machine with their credentials.

- **Review every script** at the same bar as application code
- **No network calls** unless the skill's `compatibility` field declares them
- **Unit tests** for anything doing parsing or arithmetic — `cluster_logs.py` deserves tests for its normalisation rules
- **Pin dependencies**, or depend only on the standard library (as above)

### Version the pack

```yaml
metadata:
  owner: platform-engineering
  version: "1.2"
  last-mined: "2026-11-29"
  corpus-size: "48"
```

`last-mined` is the one people forget and need most. Playbooks rot when the system changes underneath them, even when nobody edits a word — a migration, a replaced tool, a new architecture. A date tells a responder whether the reference predates the thing that just broke.

---

## ⑤ Artifact & checkpoint

```bash
cd ~/northwind-aiops
git add .claude/skills/sev-triage/ scripts/check-skill-size.sh docs/policy/context-budget.md
git commit -m "refactor(skills): progressive disclosure, split references, add scripts"
```

### Done when

- [ ] `SKILL.md` is under 500 lines (target ~120)
- [ ] Four reference files, each under ~250 lines, each self-contained
- [ ] The classification table matches the files actually in `references/`
- [ ] `cluster_logs.py` works and you have measured its compression ratio
- [ ] A test incident loads **exactly one** reference
- [ ] Per-incident token cost is recorded, before and after
- [ ] `check-skill-size.sh` passes
- [ ] Frontmatter carries `version` and `last-mined`

### Checkpoint questions

1. Why does splitting one 7,600-token reference into four 1,900-token files improve *accuracy*, not just cost?
2. Your agent reads all four references "to be thorough." What is wrong, and where exactly do you fix it?
3. Which of these belongs in a script, and why: computing a p99 from raw samples, or deciding whether a config diff explains a latency spike?
4. Why does `last-mined` matter more than `version` when a responder is deciding whether to trust a reference?
5. A teammate adds 300 lines of genuinely useful detail to `SKILL.md`. What do you tell them in review?

---

## 📚 Going deeper

- [Progressive disclosure in the spec](https://agentskills.io/specification#progressive-disclosure)
- [Using scripts in skills](https://agentskills.io/skill-creation/using-scripts)
- [Spending context wisely](https://agentskills.io/skill-creation/best-practices) — "add what the agent lacks, omit what it knows"
- [`skills/pdf/`](https://github.com/anthropics/skills/tree/main/skills/pdf) — a clean three-level skill: `SKILL.md`, `REFERENCE.md`, `FORMS.md`, and eight scripts
- [`oncall-kit/skills/triage/references/`](https://github.com/anthropics/oncall-kit/tree/main/skills/triage/references) — four references at different maturity levels

---

<p align="center">
  <a href="day-07-runbook-to-skill.md">⬅️ Day 7</a> | <strong>Day 8</strong> | <a href="day-09-document-skills.md">Day 9 ➡️</a>
</p>
