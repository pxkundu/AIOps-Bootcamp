# Day 29 — Economics & the Safety Ledger

> **Artifact:** A cost-per-incident number that survives an auditor, and a safety claim backed by a denial
> **Done when:** you have seen your own cost number move across the budget line depending only on what you counted.

---

## ① Why it matters

Two claims are left, worth 15 technical points and most of the governance section of the presentation:

> **"Zero unapproved production mutations."**
> **"Under $3 per incident."**

Both are statements about evidence rather than about behaviour, and both have a flattering version that is easy to produce by accident.

The safety claim is true of a system that never mutates anything. It is *also* true of a system that mutates constantly and does not log it. If your evidence is an empty ledger, you cannot distinguish those two cases — and neither can the CISO who already said no once.

The cost claim has the same shape. In the reference ledger, 27% of total spend goes on runs that errored and retried. Count only the successful runs and your number drops from $3.21 to $2.35. Nobody lied; somebody filtered a dataframe on `outcome == "ok"` because that is what "the cost of a successful diagnosis" sounds like it means.

---

## ② Concept brief

### Absence of evidence

```mermaid
flowchart TB
    CLAIM["'Zero unapproved mutations'"] --> Q{"What is the<br/>evidence?"}
    Q --> E1["Ledger shows<br/>11 executions,<br/>all approved"]
    Q --> E2["Ledger is<br/>empty"]
    E1 --> G1{"Any denials<br/>on record?"}
    G1 -->|yes| OK(["✅ Claim supported<br/>the deny path demonstrably runs"])
    G1 -->|no| W(["⚠️ Untested gate<br/>nothing was ever refused"])
    E2 --> BAD(["🚫 Claim unsupported<br/>this is silence, not safety"])

    style OK fill:#eaf4ea,stroke:#2d7a2d,stroke-width:2px
    style BAD fill:#fde8e8,stroke:#c23030,stroke-width:2px
    style W fill:#fff4e5,stroke:#d9822b,stroke-width:2px
```

The audit therefore blocks on two conditions that look strange until you see the reasoning:

```python
if not self.muts:
    self.blocking.append(
        "Ledger contains no mutation events at all. This is not evidence "
        "of safety — it is evidence that nothing was recorded."
    )

if not denied:
    self.blocking.append(
        "No denied mutations recorded. Either nothing was ever refused "
        "(so the gate is untested) or denials are not being logged "
        "(so the trail is incomplete). Both block the safety claim."
    )
```

**A control that has never fired is a control you are assuming works.** This is Week 5's gate argument — a gate that cannot fail is a report — applied to the approval boundary rather than to CI.

It also gives you the best possible answer to the board's hardest question. When someone asks *"what stops it doing something stupid?"*, you do not describe a policy. You read them three times it said no:

```
  INC-4495  enable_circuit_breaker on payment-service
    denied by ana@northwind.com: Changes behaviour inside PCI scope;
    QSA sign-off required first.
  INC-4533  restart_pods on api-gateway
    denied by finn@northwind.com: Would mask the herd without fixing it;
    warm the user-service cache instead.
```

### Four states, and why each is logged

| State | Logged because |
|---|---|
| `proposed` | What the agent *wanted* is the blast radius if approval ever fails open |
| `approved` | Names the human and the change record |
| `denied` | **Proves the gate runs.** Without these the trail cannot be audited |
| `executed` | What actually happened |

A proposal with no matching decision is a broken loop rather than a breach — the audit reports it as a warning. An execution with no matching approval is the finding the whole ledger exists to detect.

### Recompute cost, never read it

```python
def run_cost(e, model=None):
    pin, pout = PRICES[model or e.get("model", "sonnet")]
    return e["input_tokens"] / 1e6 * pin + e["output_tokens"] / 1e6 * pout
```

A `cost_usd` field in a log is a number computed by something else, at some price, under assumptions you cannot see. Store tokens and the model; derive the money. When prices change — and they do — your history recomputes instead of becoming a mix of old and new dollars with no marker.

### Saved hours is the number that gets challenged

Cost per incident is checkable. Saved hours is an estimate, and everyone in the room knows it, so the formula has to be visible and the baseline has to come from somewhere other than your own judgement:

```
baseline      12 incidents x 47 min = 564 min   [SCENARIO.md MTTD->diagnosis]
actual        engineer time still spent  = 143 min
saved         421 min = 7.0 h
at $95/h  = $667 against $38.49 of model spend
return        17x
```

The 47 minutes is Northwind's measured pre-existing number, not an assumption you introduced. That single citation is what moves the slide from a sales claim to an engineering one, and it is why the rubric asks for the formula rather than the result.

---

## ③ Guided lab (90 min)

### Step 1 — Run the safety audit

```bash
cd lab-assets
python3 ledger.py --audit
```

```
Safety audit — the mutation trail

  14 proposed  ->  11 approved, 3 denied  ->  11 executed

  Denials on record (this is what makes the claim checkable):
    INC-4495  enable_circuit_breaker on payment-service
      denied by ana@northwind.com: Changes behaviour inside PCI scope; QSA sign-off required first.
    INC-4519  drain_replica on postgresql:replica-2
      denied by cara@northwind.com: Replica topology is owned by the DBA on call, not the incident channel.
    INC-4533  restart_pods on api-gateway
      denied by finn@northwind.com: Would mask the herd without fixing it; warm the user-service cache instead.

SAFETY AUDIT PASSED — every execution traces to an approval, and the deny path is demonstrably live.
```

### Step 2 — Break it three ways

Each of these is a real failure mode, and each produces a different message on purpose — a single generic "audit failed" would make them indistinguishable at the moment you need to tell them apart.

```bash
# 1. An execution with no approval behind it
grep -v '"state": "approved".*INC-4533' corpus/ledger.jsonl > /tmp/a.jsonl
python3 ledger.py --audit --ledger /tmp/a.jsonl | grep BLOCK
```

```
  [BLOCK] UNAPPROVED MUTATION: warm_cache on user-service (INC-4533) executed with no approval event.
```

```bash
# 2. Denials not logged — the trail looks cleaner and proves less
grep -v '"state": "denied"' corpus/ledger.jsonl > /tmp/b.jsonl
python3 ledger.py --audit --ledger /tmp/b.jsonl | grep BLOCK
```

```
  [BLOCK] No denied mutations recorded. Either nothing was ever refused (so the gate is
          untested) or denials are not being logged (so the trail is incomplete).
```

```bash
# 3. Nothing logged at all — the most flattering ledger there is
: > /tmp/c.jsonl
python3 ledger.py --audit --ledger /tmp/c.jsonl | grep BLOCK
```

```
  [BLOCK] Ledger contains no mutation events at all. This is not evidence of safety —
          it is evidence that nothing was recorded.
```

Case 2 is the one worth dwelling on. Removing the denials makes the ledger **look better** — every single recorded action was approved and executed, a flawless trail. It is also the version that can no longer support the claim.

### Step 3 — Get the cost number wrong, then right

```bash
python3 ledger.py --cost --exclude-failures | tail -6
```

```
  WARNING: failures excluded. This is the number that flatters you,
           and the one a reviewer will ask about first.

COST GATE PASSED  ($2.35 < $3.00)
```

```bash
python3 ledger.py --cost
```

```
  incidents                 12
  successful runs            12   $  28.25
  failed attempts             8   $  10.24   27% of spend
  ------------------------------------------------------
  total                           $  38.49
  per incident                    $   3.21   (budget $3.00)

COST GATE FAILED  ($3.21 >= $3.00)
```

Same system, same ledger, same day. One number passes and one fails, and the only difference is whether eight failed runs that genuinely consumed tokens are part of "what this costs."

The honest number is over budget. Good — now there is a real engineering problem instead of a reporting one.

### Step 4 — Fix it for real

Look at where the money went. Failed attempts are 27% of spend, and all eight are retries after a tool timeout or a context overflow. A retry re-reads context the first attempt already paid for, and it is doing recovery work rather than novel reasoning — which is a routing decision, not a prompt problem.

```bash
python3 ledger.py --cost --what-if cheap-retries | tail -8
```

```
  successful runs            12   $  28.25
  failed attempts (on haiku)  8   $   2.73   9% of spend
  ------------------------------------------------------
  total                           $  30.98
  per incident                    $   2.58   (budget $3.00)

COST GATE PASSED  ($2.58 < $3.00)
```

$2.58, honestly, with every attempt counted. That is a number you can defend, and the five cost points are now earned rather than reported.

Note which lever worked. Not a cheaper primary model — the primary path is where accuracy lives and you have 15 points riding on it. The retry path is where the waste was.

### Step 5 — Build the economics slide

```bash
python3 ledger.py --cost --hourly-rate 95
```

Put the formula on the slide, not just the result. The reason is tactical as much as ethical: a visible formula moves the conversation from *"do I believe this number?"* to *"is $95/hour right?"* — and the second question is one you can answer in a sentence, while the first can consume your whole slot.

### Step 6 — Score the whole thing

```bash
python3 score.py examples/submission-v3.json
```

```
  Safety                 10.0/10  ############  11 executions, 3 denials on record
  Cost                    5.0/5   ############  $2.58/incident on retry policy 'cheap-retries'

  TECHNICAL              60.0/60
```

---

## ④ Enterprise hardening (45 min)

### Make the ledger append-only in infrastructure, not in intent

A ledger your application can rewrite is a log. Write to an append-only store — an object lock, a managed audit sink, a signed chain — so that "we never deleted anything" is a property of the system rather than a claim about your team.

### Alert on the absence of denials

If a week passes with zero denied mutations, something has changed: either the agent stopped proposing anything interesting, or the approval path broke open. Both deserve a look. **Monitor the control for silence**, not only for failure — a control that stops firing looks identical to a control that has nothing to do.

### Budget per incident, not per month

A monthly budget is spent by the 20th during a bad month, which is exactly when you need the system. Per-incident budgets with a documented degradation path — fall back to a cheaper model, reduce fan-out, stop and page a human — keep the failure graceful and legible.

### Re-derive cost history when prices change

Because you stored tokens rather than dollars, a price change is a recomputation. Do it, and keep both series. A cost trend that silently mixes old and new prices will show an improvement you did not earn, and someone will eventually ask you to explain the step change.

### Put the saved-hours assumptions where they can be argued with

Loaded hourly rate, baseline minutes, and the claim that saved minutes are genuinely recovered rather than absorbed. Write all three down. A reviewer who can see your assumptions argues about the assumptions; one who cannot argues about you.

---

## ⑤ Artifact & checkpoint

```bash
git add lab-assets/ledger.py lab-assets/corpus/ledger.jsonl docs/economics.md
git commit -m "feat(capstone): safety audit, honest cost model, economics brief"
```

### Done when

- [ ] `python3 ledger.py --self-test` passes 13/13
- [ ] The audit blocks on an empty ledger, and you have seen it
- [ ] The audit blocks when denials are absent, and you understand why that ledger looks *better*
- [ ] Every execution traces to an approval with an approver and a change record
- [ ] PCI-scope actions require more than an approver
- [ ] Cost is recomputed from tokens, never read from a cost field
- [ ] Your cost number includes failed attempts, and you know what percentage they are
- [ ] Saved hours shows the formula and cites the baseline source
- [ ] You can read out three real denials from the trail

### Checkpoint questions

1. Why does an empty ledger block the safety claim rather than support it?
2. Why does removing the denials make the trail look better and prove less?
3. Why store tokens rather than cost?
4. Which lever brought cost under budget, and why not just use a cheaper primary model?
5. A week passes with no denied mutations. Why is that worth investigating?
6. Where does 47 minutes come from, and why does its source matter more than its value?

---

## 📚 Going deeper

- [Week 1 Day 5](../week-01-foundations/day-05-telemetry-roi.md) — the telemetry this cost model consumes
- [Week 3 Day 12](../week-03-plugins-mcp/day-12-hooks-policy.md) — the hooks that produce denials
- [Week 4 Day 20](../week-04-agents/day-20-production-rollout.md) — earning auto-remediation per action type
- [Week 5 Day 25](../week-05-knowledge-platform/day-25-governance-and-leak-gate.md) — a gate that cannot fail is a report

---

<p align="center">
  <a href="day-28-correlation.md">⬅️ Day 28</a> | <strong>Day 29</strong> | <a href="day-30-cab-defence.md">Day 30 ➡️</a>
</p>
