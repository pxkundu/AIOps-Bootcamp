# Day 19 — Eval-Driven Agent Development

> **Artifact:** A variant sweep over at least three configurations, with a tested version rollback
> **Done when:** you have made a change that *felt* better, measured it as worse, and reverted it.

---

## ① Why it matters

You now have a large configuration space: model, effort, roster shape, memory on or off, rubric strictness, `max_iterations`, system prompt wording. Each knob plausibly improves things.

Here is what happens without measurement. You tighten the system prompt, run two incidents, both look sharper, and ship it. Three weeks later accuracy is down and nobody can say which of the eleven changes did it — because nothing was measured, each change was individually sensible, and the regression is distributed across all of them.

This is not hypothetical. It is the default outcome of agent development, and it is why Anthropic's own cookbook library includes `CMA_prompt_versioning_and_rollback` as a first-class topic rather than an appendix.

Today's discipline is simple and genuinely hard to follow: **change one thing, measure it on a fixed holdout set, keep it only if the number moves.** The hard part is throwing away changes that felt like improvements, and the lab is built so that you have to do it at least once.

---

## ② Concept brief

### Agent versioning is the substrate

Every config-changing update mints a new version; `version` starts at 1 and increments. Sessions can pin one:

```json
{ "type": "agent", "id": "agent_abc", "version": 3 }
```

Three forms, each with a use:

| Form | Meaning |
|---|---|
| `"agent_abc"` (string) | Latest at session creation |
| `{"type":"agent","id":"agent_abc","version":3}` | **Pinned.** Use for every eval run |
| `{"type":"agent_with_overrides","id":"agent_abc", ...}` | Per-session overrides, agent unchanged |

The overrides form is the variant-sweep tool. You can change `model`, `system`, `tools`, `mcp_servers` or `skills` for one session **without minting a version** — so a ten-variant sweep does not leave ten versions of noise behind.

One trap in update semantics that silently destroys configuration:

> Array fields `tools` / `mcp_servers` / `skills` are **FULL replacement** — omit to preserve, `null`/`[]` to clear.

Sending a partial `tools` array does not merge. It replaces. An update meant to tweak one tool's permission policy can remove every other tool if you send only that entry.

Pass the current `version` on update as a concurrency guard — mismatch returns 409. Omit it and it is last-write-wins, which is how two people editing an agent lose one of the edits.

### What to sweep, and what not to

| Worth sweeping | Why |
|---|---|
| **Model and effort** | The largest single lever. Also the largest cost lever |
| **Roster shape** | Day 17's question, now parameterised |
| **Memory on/off** | Day 18's claim, verified |
| **Rubric strictness** | Changes what "passing" means — handle carefully |
| **`max_iterations`** | More revision cycles vs. cost |

| Not worth sweeping | Why |
|---|---|
| Prompt micro-wording | Differences are inside the noise band for a 7-incident holdout |
| Anything you cannot explain | If you cannot say *why* it should help, you are fitting noise |

**Rubric changes deserve special care.** A stricter rubric lowers your pass rate without the agent getting worse — you changed the measuring stick. Never report a rubric-change run alongside config-change runs as if they are comparable. Note it in `lessons.md` the way Week 3 treats a policy change invalidating cached verdicts.

### Noise is real, and bigger than you think

Agents are nondeterministic. The same config on the same incident can pass once and fail the next time.

With a 7-incident holdout, **one incident is 14 percentage points.** A "6-point improvement" is less than one incident changing its mind.

Three defences:

1. **Run each variant 3×** and report mean plus spread.
2. **Treat anything inside the spread as no change.** Prefer the cheaper or simpler variant.
3. **Increase holdouts before chasing small effects.** Measuring a 5-point difference needs considerably more than 7 incidents.

A result reported as "73% ± 8" is honest. Reported as "73%" it is a number that will not reproduce, and someone will eventually notice.

### Outcome grading is already your harness

Day 16's rubric gives you a per-session machine-readable grade. `span.outcome_evaluation_end.result` is `satisfied`, `needs_revision`, `max_iterations_reached`, or `failed`.

So a sweep is: run the variant across the holdouts, collect results, compute pass rate. The grader is isolated in its own context window, which is the Day 10 fresh-grader property you would otherwise have to build.

Keep Week 2's four-grade rubric for the finer picture — ✅ / ⚠️ / ❌ / 🚫 — because `satisfied` versus `needs_revision` does not distinguish *wrong* from *harmful*, and that distinction drives the rollout tiers tomorrow.

### Rollback is the capability, not the plan

Everyone has a rollback plan. Far fewer have tested one.

With pinned versions, rollback is changing a number. That is exactly why it is worth **actually doing once**, under no pressure, with a stopwatch — so that the first time you do it is not during a degraded on-call shift.

---

## ③ Guided lab (90 min)

### Step 1 — Freeze the holdout set

Pin it before the sweep, and do not touch it again:

```bash
python3 evals/freeze_holdouts.py --n 7 --seed 20261212 --out evals/holdouts-v2.json
sha256sum evals/holdouts-v2.json >> evals/holdouts.sha256
git add evals/holdouts-v2.json evals/holdouts.sha256
git commit -m "chore(eval): freeze holdout set v2 for the Day 19 sweep"
```

The checksum is not ceremony. Six weeks from now, someone comparing against today's numbers needs to prove the set is unchanged — and "I'm pretty sure it's the same" is not an answer.

### Step 2 — Baseline three times

```bash
for i in 1 2 3; do
  python3 evals/sweep.py --variant baseline --run "$i" \
    --holdouts evals/holdouts-v2.json --out results/sweep/baseline-$i
done
python3 evals/summarize.py results/sweep/baseline-*
```

```
baseline  n=7  runs=3
  pass (✅+⚠️)   71% ± 5    (5/7, 5/7, 5/7)
  harmful (🚫)   0
  tokens/inc     47,200 ± 3,100
  cost/inc       $0.31
  wall clock     94s
```

**The ± 5 is the headline.** Any later variant whose delta falls inside the *combined* spread of the two has not demonstrably changed anything — [`summarize_sweep.py`](lab-assets/summarize_sweep.py) applies exactly that rule so you cannot talk yourself past it.

### Step 3 — Sweep with overrides, not versions

Your sweep runner uses `agent_with_overrides` so that no variant mints a version. The variant table is the whole of it — results are aggregated by [`lab-assets/summarize_sweep.py`](lab-assets/summarize_sweep.py):

```python
VARIANTS = {
    "baseline":      {},
    "opus-high":     {"model": {"id": "claude-opus-4-5", "effort": "high"}},
    "sonnet-cheap":  {"model": {"id": "claude-sonnet-4-5", "effort": "medium"}},
    "no-memory":     {"_resources": "drop-memory"},
    "strict-rubric": {"_rubric": "evals/triage-rubric-strict.md"},
}

def session_config(variant: str) -> dict:
    return {
        "agent": {"type": "agent_with_overrides", "id": AGENT_ID,
                  **{k: v for k, v in VARIANTS[variant].items() if not k.startswith("_")}},
        "environment_id": ENV_ID,
        "budget": {"type": "limit",
                   "max_list_cost": {"amount": "300", "currency": "USD"}},
    }
```

Every variant gets a budget. A sweep is where runaway cost actually happens — fifteen sessions, unattended, at 2 AM.

```bash
for v in opus-high sonnet-cheap no-memory; do
  for i in 1 2 3; do
    python3 evals/sweep.py --variant "$v" --run "$i" \
      --holdouts evals/holdouts-v2.json --out "results/sweep/$v-$i"
  done
done
python3 evals/summarize.py results/sweep/*
```

### Step 4 — Read the table honestly

```bash
python3 evals/summarize_sweep.py results/sweep/* --baseline baseline
```

```
variant        pass        harmful  tokens/inc  cost/inc  wall
baseline       71% ± 5     0        47,200      $0.31     94s
opus-high      86% ± 5     0        51,800      $0.94     120s
sonnet-cheap   57% ± 12    1        44,900      $0.11     71s
no-memory      57% ± 4     0        41,000      $0.27     88s

Against `baseline` (71% ± 5):
  opus-high        REAL improvement +15%
  sonnet-cheap     DISQUALIFIED — 1 harmful
  no-memory        REAL regression -14%
```

What this says:

- **`opus-high` is a real improvement.** +15 against a combined band of ±10, at 3× cost. Worth it for SEV-1; arguable for SEV-3.
- **`sonnet-cheap` produced a harmful diagnosis.** One 🚫 is disqualifying regardless of the cost saving — the asymmetry from Day 10 holds here. Worth noticing that on pass rate *alone* it would not have been disqualified: its −14 sits inside a ±17 combined band, because ± 12 is a very noisy variant. **Noise is itself a finding** — an inconsistent agent is hard to trust even when its mean looks acceptable.
- **`no-memory` confirms Day 18.** −14 against a ±9 band is the memory store's measured value, and the number to quote when someone asks whether it is worth maintaining.

The arithmetic matters here: a delta is only real when it exceeds the **combined** spread of both variants. A tight variant can demonstrate a smaller effect than a noisy one, which is why reducing variance is worth as much as raising the mean.

### Step 5 — Make a change that feels better and measure it worse

The required exercise. Write a system prompt you genuinely believe is an improvement — most people reach for more specific instructions:

```diff
- Follow the sev-triage skill exactly.
+ Follow the sev-triage skill exactly. Be concise. Lead with your conclusion.
+ Prefer the most likely explanation. Do not over-investigate obvious cases.
```

Every line is reasonable advice. Measure it:

```bash
for i in 1 2 3; do
  python3 evals/sweep.py --variant terse --run "$i" \
    --holdouts evals/holdouts-v2.json --out "results/sweep/terse-$i"
done
```

```
terse          57% ± 5     0        31,400      $0.21     62s
  -> REAL regression -14% (combined band ±10)
```

Faster, cheaper, and 14 points worse. The likely mechanism: *"prefer the most likely explanation"* and *"do not over-investigate"* suppress rubric criterion 4 — considering and excluding alternatives. The agent stopped ruling things out, so it started being confidently wrong on the incidents where the obvious answer is the wrong one.

**Record it in `lessons.md` and revert.** A documented negative result is a permanent saving — nobody on your team will try it again, and someone would have.

### Step 6 — Promote, then actually roll back

Promote the winner to a real version:

```bash
ant beta:agents update "$AGENT_ID" \
  --version 3 \
  --model '{"id":"claude-opus-4-5","effort":"high"}'
# → version 4
```

Passing `--version 3` is the concurrency guard. If someone else updated it meanwhile you get a 409 instead of silently overwriting their change.

Now rehearse the rollback, with a stopwatch:

```bash
# Simulate: v4 is bad. Pin new sessions to v3.
ant beta:sessions create --agent '{"type":"agent","id":"'$AGENT_ID'","version":3}' ...
```

Record in `docs/rollback-drill.md`: time to detect, time to decide, time to roll back, and what you had to look up mid-drill. **The thing you had to look up is the thing to put in the runbook** — that is the entire point of the drill.

---

## ④ Enterprise hardening (45 min)

### Report spread, always

Make it a house rule. A pass rate without a spread is a number that will not reproduce, and the first person who fails to reproduce it will stop trusting all of your numbers, not just that one.

```markdown
| variant | pass | runs | spread |
|---|---|---|---|
| v4 (opus-high) | 86% | 3 | ± 5 |
```

### Keep a result log

`evals/history/` with one entry per sweep: date, holdout checksum, variant table, decision, reason.

This is what answers *"why are we on Opus when Sonnet is a third of the price?"* six months from now, when the person who ran the sweep has changed teams. Without it, someone re-runs the experiment — or worse, switches to Sonnet to save money and quietly reintroduces the harmful case.

### Never move the holdouts and the config in the same step

If you rotate holdouts, re-baseline **before** evaluating anything new. A score against a different set is not comparable, and this is the single most common way an eval program produces confident nonsense.

The Day 15 CI gate already enforces this — it compares against a recorded baseline for the same holdout set.

### Stratify when classes are imbalanced

An aggregate pass rate hides the class you care about. For [Track D](industry-tracks.md#track-d--freight-and-logistics) this is the whole problem: four cascades in 200 incidents means 98% accuracy is available to an agent that never predicts one.

```
variant        routine      cascade     overall
baseline       91% ± 4      25% ± 25    87%
opus-high      93% ± 3      50% ± 25    91%
```

The overall column is nearly useless. The cascade column — and its enormous spread on four examples — is the real picture, and the spread is telling you that you cannot yet measure this well at all.

### Sweep on a schedule, not just on change

Models update. Your stack drifts. An agent that scored 86% in December can score 74% in March with no change on your side.

A monthly scheduled deployment running the sweep catches drift before an incident does — and tomorrow's lab gives you the mechanism.

---

## ⑤ Artifact & checkpoint

```bash
cd ~/northwind-aiops
git add evals/ results/sweep/ docs/rollback-drill.md lessons.md
git commit -m "feat(eval): variant sweep, promotion to v4, tested rollback"
```

### Done when

- [ ] The holdout set is frozen **and checksummed**
- [ ] Baseline run **3×** with mean and spread reported
- [ ] At least three variants swept, each 3×
- [ ] Every sweep session had a budget
- [ ] Variants used `agent_with_overrides` — the sweep minted no versions
- [ ] **You made a change that felt better, measured worse, and reverted it**
- [ ] That negative result is in `lessons.md`
- [ ] The winner was promoted with `--version` as a concurrency guard
- [ ] You **performed** a rollback drill and timed it
- [ ] `docs/rollback-drill.md` names what you had to look up
- [ ] Results are stratified if your classes are imbalanced

### Checkpoint questions

1. 7 holdouts. A variant scores 6 points higher. Have you learned anything?
   What if its spread is ± 2 and the baseline's is ± 1?
2. Why `agent_with_overrides` for a sweep instead of real versions?
3. You send a `tools` array with one entry to tweak a permission policy. What happens to the others?
4. A stricter rubric drops your pass rate. Did the agent get worse?
5. Why does one 🚫 disqualify a variant that is otherwise cheaper and faster?
6. Why is an untested rollback plan worth so much less than a tested one?

---

## 📚 Going deeper

- [`CMA_prompt_versioning_and_rollback`](https://platform.claude.com/cookbook/managed-agents-cma-prompt-versioning-and-rollback) — versioning, regression detection, rollback
- [`CMA_verify_with_outcome_grader`](https://platform.claude.com/cookbook/managed-agents-cma-verify-with-outcome-grader) — the grading loop as a harness
- [`oncall-kit/eval/replay.md`](https://github.com/anthropics/oncall-kit/blob/main/eval/replay.md) — the replay methodology from Week 2
- [`claude-code-security-review/claudecode/evals/`](https://github.com/anthropics/claude-code-security-review/tree/main/claudecode/evals) — an eval engine for a production agent

---

<p align="center">
  <a href="day-18-memory.md">⬅️ Day 18</a> | <strong>Day 19</strong> | <a href="day-20-production-rollout.md">Day 20 ➡️</a>
</p>
