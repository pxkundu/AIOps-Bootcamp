# Week 5 Lab Assets — Northwind Knowledge Agents

A working permission-aware knowledge platform in ~900 lines of dependency-light
Python. Every tool here runs; the outputs quoted in the lab days are real.

```bash
cd lab-assets
python3 acl.py --self-test                         # 18/18
python3 kindex.py --user ana@northwind.com --whoami
python3 leak_test.py --verbose                     # the gate
python3 validate_agent.py examples/*.agent.yaml    # the publishing gate
```

Only external dependency: **PyYAML**, and only for the agent specs.

---

## The stack

```
  validate_agent.py  ──  publishing gate: identity, tools, scopes
         │
  tool-registry.yaml ──  what exists, who may use it, what needs confirmation
         │
  leak_test.py       ──  release gate: two layers, proves the negative
         │
  kindex.py          ──  retrieval: AUTHORIZE → rank → cite
         │
  acl.py             ──  the authorization decision. Everything rests here.
```

| File | What it is |
|---|---|
| [`acl.py`](acl.py) | Identity graph with transitive groups, the three ACL clause types, fail-closed semantics. One `_matching_clause()` is the whole decision |
| [`kindex.py`](kindex.py) | BM25 over an ACL-filtered candidate set, with per-user scoped statistics |
| [`leak_test.py`](leak_test.py) | Two-layer gate: declared policy + derived negative matrix |
| [`validate_agent.py`](validate_agent.py) | Rejects privilege escalation, ungranted tools, weakened confirmations |
| [`tool-registry.yaml`](tool-registry.yaml) | The governed catalogue, including deliberately ungranted entries |
| [`examples/identities.json`](examples/identities.json) | 8 principals, nested groups, two intersection canaries |
| [`examples/documents.json`](examples/documents.json) | 10 documents with two planted defects |
| [`examples/expectations.json`](examples/expectations.json) | 22 human-declared policy assertions |
| [`examples/ticket-deflection.agent.yaml`](examples/ticket-deflection.agent.yaml) | A good spec: workflow mode, invoking user, narrow scope |
| [`examples/nightly-stale-doc-sweep.agent.yaml`](examples/nightly-stale-doc-sweep.agent.yaml) | A **defensible** service-account agent |
| [`examples/BAD-policy-helper.agent.yaml`](examples/BAD-policy-helper.agent.yaml) | Seven planted governance mistakes |

---

## Three things worth copying verbatim

**One function makes every authorization decision.** `can_access()` and
`explain()` both route through `_matching_clause()` in [`acl.py`](acl.py).
Two copies of an authorization rule will drift, and when they do your audit
log confidently reports a decision the enforcement path never made — strictly
worse than either copy being wrong alone, because it destroys your ability to
investigate.

**The gate needs an independent source of truth.**
[`expectations.json`](examples/expectations.json) is human-written from
access policy, not derived from the code. A gate that computes "what should
be denied" by calling the function under test proves only self-consistency.
This file exists because the gate here originally did exactly that, passed a
deliberately injected AND→OR regression, and had to be rebuilt.

**Canaries must sit in exactly one side of an intersection.** Gus is in
`payments-team` but not `pci-authorized`; Hana is the reverse. A principal in
*neither* group is denied under both a correct AND and a buggy OR, so it
proves nothing — and that is what most hand-written corpora contain.

---

## The planted defects

Both fixtures ship broken on purpose, and the gate reports both as warnings
rather than failures:

| Where | Defect | Why it is a warning |
|---|---|---|
| `wiki-003` | ACL names `security-team`, which no identity sync created | Fails closed, so not a leak — but the document is invisible to everyone, and this surfaces weeks later as "the agent doesn't know about X" |
| `wiki-004` | Uses `allow_all_datasource_users` | Defensible for office wifi info. The control is that allow-all is a reviewed *list*, not an invisible default |

---

## Verify the gate can actually fail

A gate that has never failed is a hypothesis. Run this:

```bash
cp -r . /tmp/leak-demo && cd /tmp/leak-demo

# One character: turn the intersection AND into an OR
sed -i '' 's/required <= principal.groups/required \& principal.groups/' acl.py

python3 leak_test.py        # → 2 POLICY VIOLATIONS, exit 1
```

Then prove layer 2 alone would have missed it:

```bash
mv examples/expectations.json /tmp/
python3 leak_test.py        # → "No leaks", GATE PASSED — with the bug still in
```

38 negative assertions, all green, PCI data readable by two people who should
not have it. That contrast is the most useful thing in this directory.

---

## Known limits

Honest about what this is not:

- **BM25, no embeddings.** Keeps it dependency-free. Semantic search changes
  nothing about the authorization architecture — authorize first, then rank,
  whatever the ranker is.
- **No chunking.** Real corpora chunk documents, and chunk-level ACLs
  inherit from the parent. Same model, more bookkeeping.
- **In-memory, linear scan.** Fine to a few thousand documents. At scale you
  push ACL filtering into the search engine as an indexed pre-filter on the
  posting list — still authorize-first, implemented where it is fast.
- **No connectors.** Two hand-fed JSON files stand in for ~100 maintained
  integrations, which is the part you would buy.
- **Allow-only, no deny rules.** A deliberate simplification; see Day 21 for
  the reasoning and what it costs you.

---

## Provenance

The permission model mirrors Glean's, because it is the right shape and its
constraints are the ones that matter:

- [Glean: permissions in the indexing SDK](https://developers.glean.com/libraries/indexing-sdk/permissions) — the ACL clauses, and the negative-test rule this week is built on
- [Glean: core security principles](https://docs.glean.com/security/security-principles) — permission mirroring, and agents running as the invoking user
- [Glean: how agents work](https://docs.glean.com/agents/overview/how-agents-work) — Auto vs Workflow, triggers, tools
- [Glean: connector refresh rates](https://docs.glean.com/connectors/crawling-refresh-rates.md) — permission-change lag

Product details drift; **the live docs win over anything written here.**

---

<p align="center">
  <a href="../README.md">⬅️ Week 5</a> | <strong>Lab Assets</strong> | <a href="../day-21-identity-and-acls.md">Day 21 ➡️</a>
</p>
