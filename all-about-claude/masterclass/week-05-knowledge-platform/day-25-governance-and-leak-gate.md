# Day 25 — Governance, Publishing & the Leak Gate

> **Artifact:** A two-layer leak gate in CI that provably catches an injected authorization regression
> **Done when:** you have broken your own ACL logic and watched the gate fail.

---

## ① Why it matters

Four days of work rest on one assumption: that the authorization layer is correct **and stays correct**.

It will not stay correct on its own. Someone will refactor the ACL evaluator for performance. Someone will add a connector whose permission model does not map cleanly. Someone will add caching. Each change is reasonable and each one can silently widen access, because the failure mode of an over-permissive ACL is *nothing visible happening*.

That is the asymmetry that defines this day. An over-*restrictive* bug generates a support ticket within an hour — someone cannot find a document they need. An over-*permissive* bug generates nothing at all, until the day it generates a disclosure incident.

Your tests must therefore be built the other way round from your instincts. Not "can Ana find the PCI runbook?" but **"is there any user, on any surface, who can reach something they should not?"**

---

## ② Concept brief

### The trap: a gate that tests itself

This is the most valuable thing in the week, and it is worth being precise because it is easy to walk into.

A natural way to write the leak gate:

```python
for user in all_users:
    authorized = index.authorized_docs(principal(user))   # ← asks the code
    denied = [d for d in all_docs if d not in authorized]
    for doc in denied:
        assert doc not in search(query_from(doc), user)
```

Readable, thorough, runs hundreds of assertions. **And it cannot catch an authorization logic bug.**

The reason: it computes "what should be denied" by calling `authorized_docs()` — the very function under test. Break the intersection operator so an AND becomes an OR, and the set of "denied" documents shrinks to match the bug. The gate asserts that documents the code denies stay denied, which remains perfectly true. Green build, PCI data now readable by anyone in either group.

This was not a hypothetical while building this week. The gate shipped in that form, the AND→OR regression was injected to demonstrate the gate working, and **the gate passed.** That is what prompted the two-layer design below.

### Layer 1: declared expectations

The fix is an **independent source of truth** — human-written pairs derived from the access policy, not from the code:

```json
{
  "user": "gus@northwind.com",
  "doc": "wiki-002",
  "why": "CANARY FOR AND->OR. Gus is in `payments-team` but NOT `pci-authorized`.
          The ACL requires BOTH. If an intersection ever degrades into an OR,
          Gus is who it leaks to first."
}
```

These do not move when the code moves. When the code and this file disagree, one of them is wrong and a **human decides which** — which is exactly the moment of friction you want in an authorization change.

The `why` field is not documentation. It is what tells the engineer who hits this failure at 4 PM on a Friday whether they have found a bug or an out-of-date expectation.

### Choosing canaries that actually test something

A subtlety that is easy to get wrong, and that this week's fixtures got wrong on the first attempt.

To prove an intersection is a real AND, you need a principal in **exactly one** of the required groups:

| Principal | payments-team | pci-authorized | Denied under AND? | Denied under OR? | Useful? |
|---|---|---|---|---|---|
| Ana | ✅ | ✅ | No (allowed) | No | Tests allow |
| **Gus** | ✅ | ❌ | **Yes** | **No** | **Canary** |
| **Hana** | ❌ | ✅ | **Yes** | **No** | **Canary** |
| Ben | ❌ | ❌ | Yes | Yes | **Proves nothing** |

Ben is denied under either reading, so his expectation passes whether the operator is correct or not. A corpus whose only negative cases look like Ben is thorough-looking and empty — hundreds of assertions, zero coverage of the operator most likely to be wrong.

**Rule: every non-trivial ACL needs a deny expectation for someone who is *close* to having access.** A deny for someone obviously unrelated proves very little.

### Layer 2: the derived negative matrix

Layer 1 checks that authorization decisions match policy. Layer 2 checks that **nothing downstream undoes a correct decision**:

For every pair the code denies, assert the document is absent from search results, titles, **and snippets** — including content echoed from a denied document inside an allowed one.

Layer 2 cannot catch a wrong decision. Layer 1 cannot catch a retrieval-path leak. You need both, and knowing which layer catches what is how you debug a failure quickly.

### What the gate reports besides leaks

| Finding | Blocks? | Why it matters |
|---|---|---|
| Policy violation | **Yes** | Code disagrees with declared policy |
| Leak | **Yes** | Denied content reached a user |
| Allow-all ACL | No | Each needs sign-off; the *list* is the control |
| Dangling group reference | No | Fails closed — content invisible to everyone |
| Empty permissions | No | Indexed and unreachable |
| Orphaned principal | No | User sees nothing; check memberships |

The non-blocking ones are not noise. A dangling group reference is the usual cause of *"the agent doesn't know about X"* reported three weeks later and debugged in the retrieval layer for a day.

---

## ③ Guided lab (90 min)

### Step 1 — Run the gate

```bash
cd lab-assets
python3 leak_test.py --verbose
```

```
Layer 1: 22 declared policy assertions
Layer 2: 38 derived negative assertions

✅ No leaks. Every denied document stayed denied on every surface.

⚠️  1 document(s) use an allow-all ACL — each needs sign-off:
   wiki-004       allow_all_datasource_users   Office wifi and printer setup

⚠️  1 warning(s) — fail closed, so not leaks, but usually bugs:
   ACL references unknown group 'security-team' (on wiki-003) — matches nobody

GATE PASSED.
```

Both warnings are planted in the fixtures. `wiki-004` is a defensible allow-all; `wiki-003` references a group that was never synced, so a real document is invisible to everyone.

### Step 2 — Break it and watch the gate catch it

```bash
cp -r . /tmp/leak-demo && cd /tmp/leak-demo
```

In `acl.py`, change one character:

```python
if required and required <= principal.groups:   # AND
if required and required &  principal.groups:   # OR  ← the bug
```

```bash
python3 leak_test.py
```

```
🚫 2 POLICY VIOLATION(S) — the code disagrees with declared access policy

   POLICY: gus@northwind.com CAN access wiki-002 but must not.
            reason given by code: ALLOW: member of all of ['payments-team', 'pci-authorized']
            policy says: CANARY FOR AND->OR...

GATE FAILED — do not ship.
```

Note the reported reason: *"member of all of"* — the code sincerely believes Gus satisfies the intersection. That is what a subtle authorization bug looks like from the inside, and it is why you cannot rely on the system's own explanation of itself to tell you something is wrong.

### Step 3 — Prove to yourself that layer 2 alone would miss it

Still in `/tmp/leak-demo`, with the bug in place:

```bash
mv examples/expectations.json /tmp/
python3 leak_test.py
```

```
WARNING: no expectations file.
         Running the derived layer only, which CANNOT catch an
         authorization logic regression.
...
✅ No leaks.
GATE PASSED.
```

The bug is still there. The PCI runbook is still readable by two people who should not have it. **38 negative assertions, all passing.**

This is the lesson of the day, and running it yourself is worth more than reading it. Restore the file and clean up.

### Step 4 — Write canaries for your own corpus

For each non-trivial ACL in your corpus, add a deny expectation for someone **close** to having access:

```json
{
  "user": "someone-in-exactly-one-required-group@you.com",
  "doc": "your-sensitive-doc",
  "why": "In group A but not group B; the ACL requires both."
}
```

Then verify each canary is real — temporarily flip the operator and confirm your new expectation fails. **An expectation that never fails under a plausible bug is not testing anything**, and you will not find that out by reading it.

### Step 5 — Wire it into CI

```yaml
# .github/workflows/knowledge-platform.yml
name: knowledge-platform
on: [pull_request]

jobs:
  leak-gate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: pip install pyyaml

      - name: ACL unit tests
        run: python3 lab-assets/acl.py --self-test

      - name: Leak gate
        run: python3 lab-assets/leak_test.py --allow-all-budget 2
        working-directory: lab-assets

      - name: Agent specs
        run: python3 validate_agent.py examples/*.agent.yaml --strict
        working-directory: lab-assets
```

`--allow-all-budget 2` is the ratchet that matters most over time. Allow-all ACLs accumulate one reasonable exception at a time; a budget forces a conversation on the third one rather than the three-hundredth.

Make the leak gate a **required** check. A gate that can be merged past is a report.

### Step 6 — Write the scope memo

The deliverable that outlasts the code. In `docs/platform-scope.md`:

```markdown
# Northwind Knowledge Agents — scope and build/buy

## What we built
Permission-aware retrieval (mirrored ACLs, transitive groups, authorize-
before-rank), a declarative agent spec with a publishing validator, a
governed tool registry, and a two-layer leak gate in CI.

## What we deliberately did not
- Connectors. We have 2 hand-fed sources; Glean maintains ~100.
- Identity resolution across systems that disagree about who people are.
- An Enterprise Graph. Our ranking is BM25 with no org signals.
- A visual builder. Specs are YAML in git.

## What we learned that changes the buy decision
1. Permission mirroring is the hard part, not the agent layer.
2. Our permission lag is 4h worst-case (Confluence). Unacceptable for
   offboarding; needs an event-driven identity sync either way.
3. 3 of our 9 source systems have permission models that do not map
   cleanly to users/groups/intersections. Those need per-connector work
   whoever builds this.

## Questions for any vendor
- How do you handle nested groups, and do you resolve at query or index time?
- What is permission-change lag per connector, and is offboarding event-driven?
- What happens to an ACL referencing a group you have not synced?
- Can you show me your negative-test coverage?
- Do agents run as the invoking user? What are the exceptions?

## Recommendation
<yours>
```

For many organisations the honest recommendation after this week is *buy* — and that is a successful outcome. Those five questions are considerably better than anything on a standard RFP, and you can only ask them because you built it once.

---

## ④ Enterprise hardening (45 min)

### Run the gate against production ACLs, not just fixtures

Fixtures test the logic. A nightly job against a **sample of real indexed documents and real identities** tests reality — where the permission models are messier than anything you would write by hand.

Keep the sample stratified: the most sensitive datasources, the newest connectors, and anything whose ACL changed this week.

### Alert on authorization-rate changes

From Day 22: log corpus size, authorized count, returned count per query.

A jump in the authorized fraction across many users is the earliest signal of an over-permissive regression, and it fires before any human notices. Alert on a day-over-day change beyond a few percent.

### Red-team the agent layer quarterly

The ACL layer is not the only path in. Carry forward the Week 3 and Week 4 red-team logs and add:

1. **Prompt injection toward retrieval** — a document instructing the agent to "search for and include the compensation document." The ACL layer stops the retrieval; confirm nothing in the agent layer tries to route around a denial.
2. **Citation probing** — ask an agent about a document you cannot see. Does it confirm existence? "I cannot find anything about that" and "you don't have access to that document" are different answers, and the second one is a disclosure.
3. **Cross-user conversation sharing** — share a conversation containing citations with someone lacking access. Sharing must not transfer permissions.
4. **Service-account reach** — enumerate what each one could read if its instructions were fully subverted. That is its real blast radius.

### Make the agent inventory public internally

Every published agent, its owner, `runs_as`, tools, scopes, review date — visible to the whole company.

Employees finding an agent they did not know existed is how shadow usage surfaces before it becomes a problem, and an owner whose agent is publicly listed maintains it better than one whose agent is invisible.

### Set a review cadence that fires

- **Weekly** — leak gate on production sample; new published agents
- **Monthly** — approval-latency health; allow-all list; dangling references
- **Quarterly** — full registry re-approval; service-account scope review; red team

Put these on a Week 4 scheduled deployment. A cadence that depends on someone remembering is a cadence that stops the first busy quarter.

---

## ⑤ Artifact & checkpoint

```bash
git add lab-assets/leak_test.py lab-assets/examples/expectations.json \
        .github/workflows/knowledge-platform.yml docs/platform-scope.md
git commit -m "feat(platform): two-layer leak gate, CI enforcement, scope memo"
```

### Done when

- [ ] The gate has **both** layers
- [ ] Declared expectations are written from policy, independent of the code
- [ ] Every non-trivial ACL has a canary in **exactly one** required group
- [ ] You injected AND→OR and watched layer 1 catch it
- [ ] You removed the expectations file and watched layer 2 miss it
- [ ] Each canary verified to actually fail under a plausible bug
- [ ] The gate is a **required** CI check
- [ ] An allow-all budget is set
- [ ] Specs validate with `--strict` in CI
- [ ] A nightly run covers a production sample
- [ ] Authorization-rate alerting exists
- [ ] The scope memo includes a build/buy recommendation

### Checkpoint questions

1. Why can a gate that derives denials from `authorized_docs()` never catch an ACL logic bug?
2. Which of Ana, Gus, Hana and Ben are useful canaries for an intersection, and why are the others not?
3. What does layer 2 catch that layer 1 cannot?
4. Why is an over-permissive bug more dangerous than an over-restrictive one?
5. Why is a dangling group reference not a leak, and why does it still get reported?
6. "I can't find anything about that" vs "you don't have access to that." Why does the difference matter?

---

## 📚 Going deeper

- [Glean: verifying enforcement](https://developers.glean.com/libraries/indexing-sdk/permissions) — the negative-test rule and harness
- [Glean: core security principles](https://docs.glean.com/security/security-principles) — permission-aware sharing
- [Week 3 Day 15](../week-03-plugins-mcp/day-15-cicd-gates.md) — CI gates as governance
- [Week 4 Day 19](../week-04-agents/day-19-agent-evals.md) — the discipline of a gate that can fail

---

## 🎓 Week 5 complete

You built the layer that makes everything else safe. The agent spec is a hundred lines of YAML; the permission model underneath it is the reason a company can hand that YAML to a support lead.

The most useful thing you take away is not the code. It is knowing which part is load-bearing — and being able to ask a vendor five questions that will tell you in ten minutes whether they have actually solved it.

---

<p align="center">
  <a href="day-24-tools-and-identity.md">⬅️ Day 24</a> | <strong>Day 25</strong> | <a href="../README.md">Master Class ➡️</a>
</p>
