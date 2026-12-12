#!/usr/bin/env python3
"""leak_test.py -- the release gate. Proves the negative case.

    "Counting indexed documents proves nothing about permissions.
     Test the negative case: a user who should not see a document
     must not see it."
                                        -- Glean indexing SDK docs

Every team building one of these writes a positive test: Ana searches for the
PCI runbook, Ana finds it, green check, ship. That test passes just as happily
when the ACL layer is disabled entirely, which is exactly how these systems
reach production broken.

This gate asserts the complement, in two independent layers.

LAYER 1 -- DECLARED expectations (examples/expectations.json).
    Human-written (user, document, allow|deny) pairs derived from the access
    POLICY, not from the code. This layer exists because of a trap that is
    easy to walk into: a gate that computes "what should be denied" by
    calling the same authorization function it is testing proves only that
    the code agrees with itself. Change `required <= groups` to
    `required & groups` -- turning an intersection from AND into OR -- and a
    self-referential gate stays green, because its expectations moved with
    the bug. Declared pairs do not move.

LAYER 2 -- DERIVED negative matrix.
    For every pair the implementation currently denies, assert the document
    is absent from search results, titles AND snippets. This layer cannot
    catch a wrong authorization decision, but it catches the other half:
    a correct decision that leaks anyway through the retrieval path. A
    result list that omits a document while quoting it in another document's
    snippet has still leaked it.

Both are necessary. Layer 1 checks that the policy is right; layer 2 checks
that nothing downstream undoes it.

Exit code is 0 only when there are no leaks. Wire it into CI as a required
check and treat a failure the way you would treat a failing auth test,
because that is what it is.

    python3 leak_test.py
    python3 leak_test.py --expectations examples/expectations.json --verbose
"""
from __future__ import annotations

import argparse
import json
import pathlib
import sys

from acl import Permissions, can_access, dangling_references, explain
from kindex import KnowledgeIndex, tokenize

# Terms common enough that their appearance in a snippet is not evidence of a leak.
STOPWORDS = {
    "the", "and", "for", "are", "with", "from", "that", "this", "not", "all",
    "any", "has", "have", "was", "were", "will", "can", "but", "our", "your",
    "their", "its", "his", "her", "them", "they", "you", "out", "per", "via",
    "northwind", "team", "data", "access", "user", "users", "page", "see",
}


class Findings:
    def __init__(self) -> None:
        self.leaks: list[str] = []
        self.policy_violations: list[str] = []
        self.warnings: list[str] = []
        self.allow_all: list[str] = []
        self.checks = 0
        self.declared = 0

    def leak(self, msg: str) -> None:
        self.leaks.append(msg)

    def violation(self, msg: str) -> None:
        self.policy_violations.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)


def check_declared(idx: KnowledgeIndex, expectations: dict, f: Findings,
                   verbose: bool = False) -> None:
    """Layer 1: assert the implementation against human-declared policy.

    These expectations are independent of the code under test, which is the
    only reason this layer can catch an authorization logic regression.
    """
    known_docs = set(idx.docs)
    known_users = set(idx.graph.users)

    for kind in ("deny", "allow"):
        for entry in expectations.get(kind, []):
            user, doc_id = entry["user"], entry["doc"]
            f.declared += 1

            if doc_id not in known_docs:
                f.warn(f"expectation references unknown document {doc_id!r}")
                continue
            if user not in known_users:
                f.warn(f"expectation references unknown user {user!r}")
                continue

            principal = idx.graph.principal(user)
            doc = idx.docs[doc_id]
            allowed = can_access(principal, doc.permissions)

            if kind == "deny" and allowed:
                f.violation(
                    f"POLICY: {user} CAN access {doc_id} ({doc.title!r}) but must not.\n"
                    f"            reason given by code: {explain(principal, doc.permissions)}\n"
                    f"            policy says: {entry.get('why', '(no reason recorded)')}")
            elif kind == "allow" and not allowed:
                f.violation(
                    f"POLICY: {user} CANNOT access {doc_id} ({doc.title!r}) but should.\n"
                    f"            reason given by code: {explain(principal, doc.permissions)}\n"
                    f"            policy says: {entry.get('why', '(no reason recorded)')}")
            elif verbose:
                print(f"  ok  {kind:<5} {user:<22} {doc_id}")


def distinctive_terms(body: str, limit: int = 6) -> list[str]:
    """Terms from a document's own body, used to try to pull it into results."""
    seen, out = set(), []
    for t in tokenize(body):
        if len(t) > 3 and t not in STOPWORDS and t not in seen:
            seen.add(t)
            out.append(t)
        if len(out) >= limit:
            break
    return out


def run(idx: KnowledgeIndex, expectations: dict | None = None,
        verbose: bool = False) -> Findings:
    f = Findings()
    graph = idx.graph
    all_docs = list(idx.docs.values())

    # ---- 0. LAYER 1: declared policy, independent of the code ------------
    if expectations:
        check_declared(idx, expectations, f, verbose=verbose)

    # ---- 1. LAYER 2: the derived negative matrix, every surface ----------
    for user in graph.users:
        principal = graph.principal(user)
        authorized = {d.id for d in idx.authorized_docs(principal)}
        denied = [d for d in all_docs if d.id not in authorized]

        for doc in denied:
            f.checks += 1

            # (a) Direct retrieval by distinctive terms from the doc itself.
            terms = distinctive_terms(doc.body)
            if terms:
                hits = idx.search(" ".join(terms), user, limit=50)
                if any(h.doc.id == doc.id for h in hits):
                    f.leak(f"{user} retrieved DENIED {doc.id} ({doc.title!r}) "
                           f"via its own terms {terms}")
                    continue

                # (b) Content echo: denied text surfacing inside another result.
                for h in hits:
                    blob = f"{h.snippet} {h.doc.title}".lower()
                    echoed = [t for t in terms if t in blob
                              and t not in tokenize(h.doc.text)]
                    if echoed:
                        f.leak(f"{user} saw content from DENIED {doc.id} "
                               f"echoed in {h.doc.id}: {echoed}")

            # (c) Title retrieval -- a surprisingly common partial leak.
            if doc.title:
                hits = idx.search(doc.title, user, limit=50)
                if any(h.doc.id == doc.id for h in hits):
                    f.leak(f"{user} retrieved DENIED {doc.id} by its title")

        if verbose:
            print(f"  {user:<24} {len(authorized):>2} allowed / "
                  f"{len(denied):>2} denied — {len(denied)} negative assertions")

    # ---- 2. Allow-all ACLs must be an explicit, reviewed list ------------
    for doc in all_docs:
        if doc.permissions.is_allow_all:
            flag = ("allow_anonymous" if doc.permissions.allow_anonymous
                    else "allow_all_datasource_users")
            f.allow_all.append(f"{doc.id:<14} {flag:<28} {doc.title}")

    # ---- 3. Dangling references fail closed, but silently -----------------
    dangling = dangling_references([d.permissions for d in all_docs], graph)
    for g in sorted(dangling["groups"]):
        owners = [d.id for d in all_docs if g in d.permissions.referenced_groups()]
        f.warn(f"ACL references unknown group {g!r} (on {', '.join(owners)}) — "
               f"matches nobody; those documents are invisible to everyone")
    for u in sorted(dangling["users"]):
        f.warn(f"ACL references unknown user {u!r} — matches nobody")

    # ---- 4. Documents with no permissions at all -------------------------
    for doc in all_docs:
        if doc.permissions.is_empty:
            f.warn(f"{doc.id} has empty permissions — indexed but unreachable")

    # ---- 5. Orphaned principals ------------------------------------------
    for user in graph.users:
        if not idx.authorized_docs(graph.principal(user)):
            f.warn(f"{user} can see zero documents — check group memberships")

    return f


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--identities", default="examples/identities.json")
    ap.add_argument("--documents", default="examples/documents.json")
    ap.add_argument("--expectations", default="examples/expectations.json")
    ap.add_argument("--verbose", action="store_true")
    ap.add_argument("--allow-all-budget", type=int, default=None,
                    help="Fail if more than N documents use an allow-all ACL")
    args = ap.parse_args()

    idx = KnowledgeIndex.load(args.identities, args.documents)

    expectations = {}
    exp_path = pathlib.Path(args.expectations)
    if exp_path.is_file():
        expectations = json.loads(exp_path.read_text())
    else:
        print(f"WARNING: no expectations file at {exp_path}.\n"
              f"         Running the derived layer only, which CANNOT catch an\n"
              f"         authorization logic regression. Write declared pairs.\n")

    print(f"Leak gate — {len(idx.docs)} documents, {len(idx.graph.users)} principals\n")
    f = run(idx, expectations=expectations, verbose=args.verbose)
    if args.verbose:
        print()

    print(f"Layer 1: {f.declared} declared policy assertions")
    print(f"Layer 2: {f.checks} derived negative assertions\n")

    if f.policy_violations:
        print(f"🚫 {len(f.policy_violations)} POLICY VIOLATION(S) — "
              f"the code disagrees with declared access policy\n")
        for v in f.policy_violations:
            print(f"   {v}")
        print()

    if f.leaks:
        print(f"🚫 {len(f.leaks)} LEAK(S)\n")
        for leak in f.leaks:
            print(f"   {leak}")
        print()
    else:
        print("✅ No leaks. Every denied document stayed denied on every surface.\n")

    if f.allow_all:
        print(f"⚠️  {len(f.allow_all)} document(s) use an allow-all ACL — "
              f"each needs sign-off:\n")
        for row in f.allow_all:
            print(f"   {row}")
        print()

    if f.warnings:
        print(f"⚠️  {len(f.warnings)} warning(s) — fail closed, so not leaks, "
              f"but usually bugs:\n")
        for w in f.warnings:
            print(f"   {w}")
        print()

    over_budget = (args.allow_all_budget is not None
                   and len(f.allow_all) > args.allow_all_budget)
    if over_budget:
        print(f"🚫 allow-all budget exceeded: {len(f.allow_all)} > "
              f"{args.allow_all_budget}\n")

    if f.leaks or f.policy_violations or over_budget:
        print("GATE FAILED — do not ship.")
        return 1

    print("GATE PASSED.")
    if f.warnings or f.allow_all:
        print("Warnings above do not block, but a dangling group is the usual")
        print("cause of \"the agent doesn't know about X\" reported weeks later.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
