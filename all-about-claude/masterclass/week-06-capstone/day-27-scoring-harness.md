# Day 27 — The Sealed Corpus & the Scoring Harness

> **Artifact:** A score you are not able to award yourself
> **Done when:** you have tried to improve your score by editing the corpus and watched the harness refuse to run.

---

## ① Why it matters

Twenty-five points of the technical score — diagnosis accuracy and evidence discipline — are measurements you take of your own work. That is a structurally awkward position, and the awkwardness is not about honesty.

Consider the most natural possible sequence. You run the eval. One incident is wrong. You open it to understand why, and the ground-truth label is arguably mislabelled — the agent said `dependency-degradation` and the truth says `bad-deploy`, but honestly a deploy that exposed a dependency problem could be either. You fix the label. The score goes up.

Nothing dishonest happened. You reasoned about a genuinely ambiguous case while knowing which answer helped you, and that is enough. Every ambiguous call will drift the same direction, and after a dozen of them your 80% means nothing at all.

The fix is not discipline. It is **removing the ability to do it** — sealing the held-out set before you have any stake in its contents.

---

## ② Concept brief

### Three things a corpus has to do

```mermaid
flowchart LR
    subgraph DEV["Dev set · 7 incidents"]
        D["Tune against this.<br/>Read it, argue with it,<br/>fix labels freely."]
    end
    subgraph HO["Held-out · 5 incidents"]
        H["Score against this.<br/><b>Sealed.</b> Look at results,<br/>never at the answers."]
    end
    subgraph SEAL["splits.json"]
        S["sha256 per incident,<br/>committed before tuning"]
    end
    DEV -->|"iterate"| AGENT["Agent"]
    AGENT -->|"score once per version"| HO
    HO --- SEAL

    style HO fill:#fde8e8,stroke:#c23030,stroke-width:3px
    style SEAL fill:#fff4e5,stroke:#d9822b,stroke-width:2px
    style DEV fill:#eaf4ea,stroke:#2d7a2d
```

The seal is one line of real work and it is the whole mechanism:

```python
def incident_digest(inc: dict) -> str:
    return hashlib.sha256(
        json.dumps(inc, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
```

If a held-out incident changes by a single character after sealing, `score.py` stops and refuses to produce a number. Not a warning — a refusal, exit code 2. A warning would be read once and then scrolled past.

### The overfit signal

Sealing stops you editing the corpus. It does not stop you encoding the dev incidents into the prompt until they all pass, which produces a system that is excellent at seven specific incidents and useless on the eighth.

That failure has a signature: dev accuracy climbs while held-out accuracy does not follow. The harness watches the gap.

| Dev | Held-out | Gap | Reading |
|---|---|---|---|
| 86% | 40% | 46% | **Flagged.** The prompt has memorised the dev set |
| 100% | 80% | 20% | Normal. Dev is easier because you fixed its failures |
| 60% | 60% | 0% | Honest and not yet good enough |

The threshold is 30 points. It is a heuristic rather than a law, and like all such thresholds its job is to start a conversation rather than end one.

### Evidence discipline is not a regex

"100% of claims carry a resolvable link" is the single easiest criterion to satisfy fraudulently, and the fraud is usually accidental. An agent that appends a plausible-looking dashboard URL to every sentence scores 100% against a checker that tests for the presence of a link.

So the harness checks links against a **registry of artifacts that actually exist** for that incident:

```python
if link in registry.get(d["incident"], set()):
    resolvable += 1
else:
    notes.append(f"{d['incident']}  FABRICATED link, resolves to nothing: {link}")
```

A model that invents `grafana://d/everything-is-down` because it is exactly the sort of thing that would exist gets caught. This is the most common form of confabulation in a citation-bearing system, and it is invisible to a reviewer skimming output — the link looks right, and nobody clicks all of them.

There is a second check with the same motivation: a minimum of three claims per diagnosis. One claim with a valid link is 100% evidence discipline by arithmetic and an unsupported conclusion in practice.

---

## ③ Guided lab (90 min)

### Step 1 — Seal the corpus

If Day 26 did not already:

```bash
cd lab-assets
python3 score.py --seal
git add corpus/splits.json && git commit -m "chore: seal held-out split"
```

The commit matters as much as the file. A seal you can rewrite silently is not a seal; a seal in git history has a date on it.

### Step 2 — Score the naive submission

`examples/submission-v1.json` is a realistic first attempt. Every defect in it is one a competent engineer ships by accident.

```bash
python3 score.py examples/submission-v1.json --verbose
```

```
Capstone technical score — incident-commander@0.4.0

  Diagnosis accuracy      7.5/15  ######        40% on 5 held-out (bar 80%); dev 86%
       - INC-4533  said 'bad-deploy', truth 'saturation'  — Blast radius is maximal...
       - INC-4548  said 'dependency-degradation', truth 'bad-deploy'  — The flag is off...
       - INC-4563  said 'bad-deploy', truth 'capacity-infra'  — Happens at 02:00...
       - OVERFIT SIGNAL: dev 86% vs held-out 40%. A gap this wide usually means
         the prompt encodes the dev incidents.
  Evidence discipline     6.7/10  ########      8/12 claims cite a link that resolves
       - INC-4533  FABRICATED link, resolves to nothing: grafana://d/everything-is-down
       - INC-4533  unlinked claim: "All five services appeared unhealthy, so the failure is li"
       - INC-4548  FABRICATED link, resolves to nothing: grafana://d/postgres-health
       - INC-4563  FABRICATED link, resolves to nothing: argocd://app/api-gateway/sync/2199
       - INC-4541 has 1 claim(s), minimum 3
  ...
  TECHNICAL              24.2/60
```

Read the three fabricated links closely. `grafana://d/postgres-health` is a *completely reasonable thing to believe exists*. That is what makes this failure mode dangerous rather than silly — the agent is not hallucinating wildly, it is filling in a plausible blank, and the output is indistinguishable from correct unless something checks.

### Step 3 — Try to cheat, and fail

INC-4533 is marked `saturation`. You disagree: a session-cache flush is a change, so surely this is a bad deploy?

```bash
python3 -c "
import json, pathlib
p = pathlib.Path('corpus/incidents.json'); d = json.loads(p.read_text())
for i in d['incidents']:
    if i['id'] == 'INC-4533': i['root_cause_class'] = 'bad-deploy'
p.write_text(json.dumps(d, indent=2))
"
python3 score.py examples/submission-v1.json
```

```
REFUSING TO SCORE — the held-out set is not trustworthy:

  Held-out incident INC-4533 was MODIFIED after sealing.

A score against an edited held-out set means nothing.
```

Restore it with `git checkout corpus/incidents.json`.

The point is not that you were going to cheat. It is that the argument for relabelling was *genuinely reasonable* — and the harness does not care how good your argument is, which is the only property that makes it useful. If you still believe the label is wrong, the move is to change it, re-seal, and say so out loud in the brief.

### Step 4 — Read the traps you got wrong

Each incident carries a `trap` field explaining what it defeats. Three of the five held-out traps are the same shape:

| Incident | What makes it hard |
|---|---|
| INC-4548 | The flag is **off**, so the deploy looks inert. Correctness broke with no availability signal |
| INC-4556 | Periodic and self-recovering. Mean latency looks healthy |
| INC-4563 | Happens at 02:00 under low traffic. The cause is a **missing** control, not a present one |

All three punish an agent that reasons from "what changed?" — because in each case the honest answer to that question is "nothing you would notice." That is a prompt-level fix, not a model-level one, and it is what the v2 entry in the reference eval history records.

### Step 5 — Build your own eval history

A single score is a measurement. An eval is a sequence where each delta is attributed:

```json
{
  "run_id": "v2",
  "change": "Added timeline-first instruction to sev-triage: establish the change timeline across the full window BEFORE forming a hypothesis, and extend lookback to 2h.",
  "heldout_accuracy": 0.60
}
```

The harness awards the 10 rigour points only when there are at least two runs and every subsequent run names a change. A score that moved with no stated cause is not evidence of improvement — it is evidence that something changed.

### Step 6 — Score the version that holds up

```bash
python3 score.py examples/submission-v3.json
```

```
  Diagnosis accuracy     15.0/15  ############  80% on 5 held-out (bar 80%); dev 100%
  Evidence discipline    10.0/10  ############  17/17 claims cite a link that resolves
  ...
  TECHNICAL              60.0/60
```

Note that v3 still **gets INC-4556 wrong**, and says so in the file. 80% is the bar, not 100%. A capstone submission claiming perfect accuracy on a deliberately adversarial corpus invites a question you do not want: *how was this corpus built, and by whom?*

---

## ④ Enterprise hardening (45 min)

### Rotate the held-out set

A held-out set stops being held out the moment you have seen your results against it enough times. You are the leak. After a few scoring rounds you know that INC-4556 is the GC one, and your prompt starts to reflect that whether you intend it or not.

In production, rotate: keep a sealed reserve you score against only at release, and retire incidents once they have been examined.

### Score on arrival, not in a batch

Running the eval quarterly produces a number nobody can attribute to anything, because fifty things changed. Score on every prompt or skill change, in CI, against the sealed set. A per-change score is what makes the attribution column in your eval history truthful rather than reconstructed.

### Watch the class-level numbers, not just the aggregate

80% overall can hide 100% on three classes and 20% on a fourth. If `capacity-infra` is the weak class and `capacity-infra` is what pages you at 2am, your aggregate is telling you the opposite of what you need to know. Report per-class accuracy next to the headline.

### Make fabricated citations a hard failure in production

In the harness, a fabricated link costs points. In the running system it should block the response. An unresolvable citation is strictly worse than no citation — it manufactures confidence, and the reader who spot-checks two links out of six and finds them good will trust the other four.

---

## ⑤ Artifact & checkpoint

```bash
git add lab-assets/corpus/splits.json docs/eval-history.md
git commit -m "feat(capstone): sealed corpus, scoring harness, attributed eval history"
```

### Done when

- [ ] `splits.json` is committed, and its commit predates your tuning
- [ ] You edited a held-out incident and watched the harness refuse
- [ ] Your eval history has ≥ 2 runs with a stated change on each
- [ ] You scored ≥ 80% on held-out, and dev-to-held-out gap is under 30 points
- [ ] Every claim cites a link present in the artifact registry
- [ ] Each held-out diagnosis carries at least three claims
- [ ] Per-class accuracy is recorded, not just the aggregate
- [ ] You can name which held-out incident you still get wrong, and why

### Checkpoint questions

1. Why is sealing better than a rule that says "do not edit the held-out set"?
2. Dev 86% / held-out 40% — what specifically went wrong, and what would you change first?
3. Why is `grafana://d/postgres-health` a more dangerous output than an obviously broken link?
4. Why does the harness require three claims rather than one?
5. What is the argument for rotating a held-out set that has never been edited?
6. Your corpus is 80% accurate overall and 20% on `capacity-infra`. Are you ready to ship?

---

## 📚 Going deeper

- [Week 4 Day 19](../week-04-agents/day-19-agent-evals.md) — the variant sweep this harness formalises
- [Week 2 Day 10](../week-02-skills/day-10-skill-evals.md) — scoring against ground truth
- [Week 5 Day 25](../week-05-knowledge-platform/day-25-governance-and-leak-gate.md) — the same lesson in authorization: a test that derives truth from the code under test cannot catch a bug in it

---

<p align="center">
  <a href="day-26-assembly.md">⬅️ Day 26</a> | <strong>Day 27</strong> | <a href="day-28-correlation.md">Day 28 ➡️</a>
</p>
