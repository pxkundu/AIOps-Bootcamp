# Day 21 — Identity, ACL Mirroring & the Permission Model

> **Artifact:** A working ACL evaluator and an identity graph with transitive groups
> **Done when:** 18 self-tests pass, including a group cycle that does not hang.

---

## ① Why it matters

Every "build our own Glean" project starts the same way. Someone wires up a connector, chunks the documents, embeds them, puts them in a vector store, and gets a working demo in two days. It is genuinely impressive.

Then someone asks the question that ends the project: *"wait — can everyone see everything in there?"*

The answer is yes, and fixing it is not a feature you add. Permissions change what you store, when you resolve it, how you rank, and what you can cache. Retrofitting them means re-indexing the corpus, which is why Glean's own documentation says it in capitals:

> **Never index sensitive content with an allow-all ACL "for now."** Permissions are the boundary between a useful connector and a data leak, and retrofitting them means re-indexing everything. Get them right in the first run.

So we start here, before a single document is indexed.

---

## ② Concept brief

### Two things a connector must bring back

Content is the obvious one. The other is the **access model**, and it has two halves:

1. **Per-document ACLs** — who may see this specific object
2. **The identity graph** — users, groups, and memberships

Both are required, and the reason is worth stating precisely: **an ACL naming a group your identity graph has never heard of matches nobody.** The clauses are references. Without the graph to resolve them, they resolve to the empty set.

### The permission model

Three clause types, OR'd together:

| Clause | Semantics |
|---|---|
| `allowed_users` | Any listed user, by email or datasource ID |
| `allowed_groups` | Any member of any listed group |
| `allowed_group_intersections` | Member of **every** group in one entry; multiple entries are alternatives |

The third is an **OR of ANDs** — disjunctive normal form — and it expresses the real policies that the first two cannot. "Payments engineers with PCI clearance" is not `payments-team` and it is not `pci-authorized`. It is their intersection, and the difference is the entire point of having the clause.

It is also the clause most likely to be implemented wrong, in a specific way: `required & user_groups` (any overlap) instead of `required <= user_groups` (subset). One character. Turns your AND into an OR. Day 25 has you inject exactly this.

### Nested groups, and why you resolve at query time

Groups contain groups. `employees` contains `engineering` contains `payments-team`. A member of the innermost is a member of all three.

The tempting optimisation is to flatten this at index time — expand every group into a user list and store that. It makes query-time evaluation trivial.

It is also wrong, for a reason that has nothing to do with correctness of the expansion:

> **Don't flatten groups into user lists: group membership changes constantly, and a flattened ACL is stale the moment someone joins a team.**

A flattened ACL is a *snapshot of a membership decision*, embedded in a document record, that nothing will update when the directory changes. Someone transfers off the payments team on Monday and keeps access until the next full reindex. Worse, the staleness is invisible — there is no error, no log line, just a person who can read something they should not.

Store the reference. Resolve at query time. Pay the cost.

### Cycles

Real directories contain group cycles. Someone makes A a member of B and, two years later, someone else makes B a member of A. Neither notices.

Your transitive resolution must handle this without hanging. A `seen` set is the whole fix, and the reason to mention it is that the naive recursive version is the one most people write first and it hangs in production on a corpus you cannot easily inspect.

### Fail closed

Unknown group → matches nobody. Empty permissions → matches nobody. Empty intersection entry → **does not** match everybody.

That last one deserves attention. An intersection entry of `[]` is vacuously satisfied by every user under a naive subset check — `set() <= anything` is `True` in Python. A malformed or partially-written ACL thereby becomes allow-all, which is the worst possible direction for a bug to fail. Guard it explicitly:

```python
if required and required <= principal.groups:
```

The `if required` is doing real security work. It is not defensive clutter.

### What this model does not have

**There is no explicit deny.** The model is allow-only: a principal is granted access if any clause matches.

This is a genuine simplification and worth understanding before you adopt it. Deny rules compose badly — once you have both, you need a precedence rule, and precedence rules between allow and deny are where access-control systems grow bugs that nobody can reason about. Most source systems you mirror are allow-oriented anyway.

Where you need "everyone in engineering except contractors," you model it as a group that means that, and you let the **source system** own the subtraction. This is the right call for a second reason: the source system is where access decisions are audited and revoked, so pushing the logic there keeps one source of truth rather than two that drift.

---

## ③ Guided lab (90 min)

### Step 1 — Read the model before writing it

```bash
cd all-about-claude/masterclass/week-05-knowledge-platform/lab-assets
python3 acl.py --self-test
```

```
  PASS  ana inherits employees via engineering
  PASS  cara does not inherit employees
  ...
  PASS  empty intersection is not allow-all
  PASS  dangling group detected

18/18 passed
```

Now open [`acl.py`](lab-assets/acl.py) and find `_matching_clause()`. It is about twenty lines, and it is the entire authorization decision for the platform.

Note that `can_access()` and `explain()` both route through it. That is deliberate: **two copies of an authorization rule will drift**, and when they do, your audit log confidently reports a decision the enforcement path did not make. That is strictly worse than either copy being wrong on its own, because it destroys your ability to investigate.

### Step 2 — Build the identity graph

[`examples/identities.json`](lab-assets/examples/identities.json) is the Northwind directory. Look at the membership list and then at the `_notes` block, which explains the two most important fixtures:

```
Gus  : payments-team,  NOT pci-authorized
Hana : pci-authorized, NOT payments-team
```

These exist to prove an intersection is a real AND. **A principal in neither group proves nothing**, because they are denied under either reading — and almost every corpus people write contains only that kind of negative case.

Resolve the graph:

```bash
python3 kindex.py --user ana@northwind.com --whoami
python3 kindex.py --user eve@northwind.com --whoami
```

Ana shows four groups, only two of which are direct — `employees` and `engineering` arrive through nesting. Eve the contractor shows one group and sees two documents out of ten.

### Step 3 — Prove the intersection is an AND

The central test of the day:

```bash
for u in ana gus hana ben; do
  echo "--- $u ---"
  python3 kindex.py --user $u@northwind.com --query "cardholder data retention"
done
```

Only Ana returns the PCI runbook. Gus is on the payments team; Hana has PCI clearance; neither has both.

Now break it deliberately. In `acl.py`, change:

```python
if required and required <= principal.groups:     # AND
```

to:

```python
if required and required & principal.groups:      # OR  ← the bug
```

Re-run. Gus and Hana now both get the cardholder-data runbook. That is a PCI finding, from a one-character change, in a function that still passes every positive test you have.

Change it back.

### Step 4 — Watch it fail closed

```bash
python3 acl.py --explain examples/identities.json <(python3 - <<'PY'
import json; print(json.dumps({
  "id":"test","title":"Ghost ACL",
  "permissions":{"allowed_groups":["group-nobody-synced"]}}))
PY
)
```

Every user denies. Nothing errors. The document is indexed, costs you storage, and is invisible to everyone.

This is the right failure direction and a genuinely confusing one to debug from the other end, because the bug reports arrive as *"the agent doesn't know about the vendor security questionnaire"* and send someone into the retrieval layer for a day. Day 25's gate surfaces these as dangling references for exactly that reason.

### Step 5 — Add a real ACL from your own stack

Pick a real document class at your company — a runbook, a policy, a customer record — and write its ACL honestly:

```json
{
  "id": "your-doc-001",
  "title": "...",
  "permissions": {
    "allowed_group_intersections": [
      { "required_groups": ["...", "..."] }
    ]
  }
}
```

Then answer, in writing:

1. Which groups does this reference, and does your directory actually have them?
2. Who is in **exactly one** of them? That person is your canary.
3. How long after someone leaves a team does this stop granting them access?

Question 3 is the one nobody has an answer to on the first try, and it leads directly into tomorrow.

---

## ④ Enterprise hardening (45 min)

### Measure your permission lag

Permission changes become effective only after the relevant content, identity or webhook-triggered sync completes. Between a revocation in the source system and that sync, your index is granting access that no longer exists.

That window is a number. Measure it per connector and write it down:

```markdown
| connector  | content sync | identity sync | worst-case lag |
|---|---|---|---|
| confluence | 4h           | 1h            | 4h             |
| jira       | 15m          | 1h            | 1h             |
| gdrive     | 2h           | 1h            | 2h             |
```

Then decide what is acceptable for your most sensitive corpus, and treat the gap as a risk you have accepted rather than one you have not noticed. For an offboarding event, four hours is usually unacceptable — which is why offboarding should trigger an identity sync directly rather than waiting for the schedule.

### Never log the denied set

It is tempting to log "user X was denied documents A, B, C" for debuggability. Those titles are exactly the information the ACL exists to withhold, and application logs are typically readable by a much wider group than the documents are.

Log the **count** and the decision reason. Never the identifiers.

### Treat identity sync as a dependency, not a background job

If identity sync fails silently, ACLs referencing newly-created groups resolve to nobody and content goes dark. If it fails *after* a group is deleted and recreated with a different ID, the behaviour is worse.

Alert on identity sync failure with the same severity as content sync failure. In practice it deserves higher severity, because content staleness is visible to users and permission staleness is not.

### Decide your service-account policy now

Some agents have no invoking user — a scheduled sweep, a content-triggered workflow. Those need a service identity, which means an identity whose reach is bounded by nothing but its scope.

Write the policy before you need it, because it will be written under deadline pressure otherwise:

- A named human owner, not a team alias
- An explicit knowledge scope, never "everything"
- A review date
- Security review on the specific scope

Day 24 enforces this mechanically.

---

## ⑤ Artifact & checkpoint

```bash
git add lab-assets/acl.py lab-assets/examples/identities.json
git commit -m "feat(platform): ACL evaluator with transitive groups and fail-closed semantics"
```

### Done when

- [ ] `python3 acl.py --self-test` passes 18/18
- [ ] Your identity graph resolves nested groups transitively
- [ ] A group cycle does not hang
- [ ] An empty intersection entry does **not** grant access
- [ ] An unknown group matches nobody
- [ ] Your corpus has a principal in **exactly one** side of an intersection
- [ ] You injected the AND→OR bug, saw the leak, and reverted it
- [ ] Authorization logic exists in exactly **one** function
- [ ] Permission lag is measured per connector and written down
- [ ] A service-account policy is drafted

### Checkpoint questions

1. Why is flattening groups into user lists wrong, even when the expansion is correct at the time?
2. An ACL references a group your directory does not have. Who can see the document?
3. Why does `if required` matter before `required <= principal.groups`?
4. Your corpus denies a document to six users. Which of them actually proves the intersection is an AND?
5. Why do `can_access` and `explain` share one function?
6. Someone leaves the payments team at 09:00. When do they lose access, and how do you know?

---

## 📚 Going deeper

- [Glean: permissions in the indexing SDK](https://developers.glean.com/libraries/indexing-sdk/permissions) — the ACL model and the negative-test rule
- [Glean: core security principles](https://docs.glean.com/security/security-principles) — permission mirroring, no privilege escalation
- [Glean: how connectors power the experience](https://docs.glean.com/connectors/connectors-power-glean.md) — identity resolution and the Enterprise Graph

---

<p align="center">
  <a href="README.md">⬅️ Week 5</a> | <strong>Day 21</strong> | <a href="day-22-permission-aware-retrieval.md">Day 22 ➡️</a>
</p>
