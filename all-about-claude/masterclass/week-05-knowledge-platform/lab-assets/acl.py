#!/usr/bin/env python3
"""acl.py -- the permission model. This is the security core of the platform.

Mirrors the model Glean's indexing SDK exposes, because it is the right shape
and because the constraints it enforces are the ones that matter:

    allowed_users                 any listed user
    allowed_groups                any member of any listed group
    allowed_group_intersections   member of EVERY group in one entry;
                                  multiple entries are alternatives (OR of ANDs)

A principal is allowed if ANY clause matches. There is no explicit deny -- see
`docs` in day-21 for why, and what you give up.

Three rules this module enforces structurally, because all three are ways real
systems leak:

1. FAIL CLOSED. An ACL naming a group the identity graph has never heard of
   matches nobody. Not everybody.

2. NEVER FLATTEN GROUPS INTO USERS. Group membership changes constantly; a
   flattened ACL is stale the moment someone joins a team. Store the group
   reference and resolve at query time.

3. ALLOW-ALL IS A DECISION, NOT A DEFAULT. `allow_anonymous` and
   `allow_all_datasource_users` exist because some corpora really are public,
   but they are opt-in, loud, and reported by the leak gate.

    python3 acl.py --self-test
"""
from __future__ import annotations

import argparse
import dataclasses
import json
import sys
from collections.abc import Iterable


# --------------------------------------------------------------------------
# Identity graph
# --------------------------------------------------------------------------

class IdentityGraph:
    """Users, groups, and memberships mirrored from source systems.

    Groups may contain groups. Membership is resolved transitively, with cycle
    protection -- a group loop in a source directory is a configuration bug,
    not a reason to hang or crash.
    """

    def __init__(self) -> None:
        self._users: dict[str, dict] = {}
        self._group_members: dict[str, set[str]] = {}   # group -> users
        self._group_subgroups: dict[str, set[str]] = {}  # group -> groups
        self._cache: dict[str, frozenset[str]] = {}

    # -- construction ------------------------------------------------------

    def add_user(self, user_id: str, **attrs) -> None:
        self._users[user_id] = attrs
        self._cache.clear()

    def add_group(self, group: str) -> None:
        self._group_members.setdefault(group, set())
        self._group_subgroups.setdefault(group, set())
        self._cache.clear()

    def add_membership(self, group: str, user_id: str) -> None:
        self.add_group(group)
        self._group_members[group].add(user_id)
        self._cache.clear()

    def add_subgroup(self, parent: str, child: str) -> None:
        self.add_group(parent)
        self.add_group(child)
        self._group_subgroups[parent].add(child)
        self._cache.clear()

    @classmethod
    def from_dict(cls, data: dict) -> IdentityGraph:
        g = cls()
        for u in data.get("users", []):
            g.add_user(u["id"], **{k: v for k, v in u.items() if k != "id"})
        for grp in data.get("groups", []):
            g.add_group(grp["name"] if isinstance(grp, dict) else grp)
        for m in data.get("memberships", []):
            if "user" in m:
                g.add_membership(m["group"], m["user"])
            elif "subgroup" in m:
                g.add_subgroup(m["group"], m["subgroup"])
        return g

    # -- queries -----------------------------------------------------------

    @property
    def users(self) -> list[str]:
        return sorted(self._users)

    @property
    def groups(self) -> set[str]:
        return set(self._group_members) | set(self._group_subgroups)

    def knows_group(self, group: str) -> bool:
        """A group we have no membership data for can never match anyone.

        This is the fail-closed property. It is safe, and it is also a silent
        way for an agent to return nothing -- so the leak gate reports
        dangling references as a WARNING rather than letting them pass
        unnoticed.
        """
        return group in self._group_members or group in self._group_subgroups

    def groups_of(self, user_id: str) -> frozenset[str]:
        """All groups a user belongs to, directly or through nesting."""
        if user_id in self._cache:
            return self._cache[user_id]

        direct = {g for g, members in self._group_members.items() if user_id in members}

        # Walk upward: if X is a subgroup of Y, members of X are members of Y.
        parents: dict[str, set[str]] = {}
        for parent, children in self._group_subgroups.items():
            for child in children:
                parents.setdefault(child, set()).add(parent)

        resolved, frontier, seen = set(direct), list(direct), set(direct)
        while frontier:
            g = frontier.pop()
            for parent in parents.get(g, ()):
                if parent not in seen:          # cycle protection
                    seen.add(parent)
                    resolved.add(parent)
                    frontier.append(parent)

        result = frozenset(resolved)
        self._cache[user_id] = result
        return result

    def principal(self, user_id: str) -> Principal:
        return Principal(user_id=user_id, groups=self.groups_of(user_id))


@dataclasses.dataclass(frozen=True)
class Principal:
    """The resolved identity a query is evaluated against."""
    user_id: str
    groups: frozenset[str] = frozenset()

    def __str__(self) -> str:
        return f"{self.user_id} ({len(self.groups)} groups)"


# --------------------------------------------------------------------------
# Permissions
# --------------------------------------------------------------------------

@dataclasses.dataclass(frozen=True)
class Permissions:
    allowed_users: frozenset[str] = frozenset()
    allowed_groups: frozenset[str] = frozenset()
    # OR of ANDs: member of every group in one entry.
    allowed_group_intersections: tuple[frozenset[str], ...] = ()
    allow_anonymous: bool = False
    allow_all_datasource_users: bool = False

    @classmethod
    def from_dict(cls, d: dict | None) -> Permissions:
        d = d or {}
        return cls(
            allowed_users=frozenset(d.get("allowed_users", [])),
            allowed_groups=frozenset(d.get("allowed_groups", [])),
            allowed_group_intersections=tuple(
                frozenset(e.get("required_groups", e) if isinstance(e, dict) else e)
                for e in d.get("allowed_group_intersections", [])
            ),
            allow_anonymous=bool(d.get("allow_anonymous", False)),
            allow_all_datasource_users=bool(d.get("allow_all_datasource_users", False)),
        )

    @property
    def is_allow_all(self) -> bool:
        return self.allow_anonymous or self.allow_all_datasource_users

    @property
    def is_empty(self) -> bool:
        """No clause at all. Matches nobody -- which is safe but usually a bug."""
        return not (self.allowed_users or self.allowed_groups
                    or self.allowed_group_intersections or self.is_allow_all)

    def referenced_groups(self) -> set[str]:
        out = set(self.allowed_groups)
        for entry in self.allowed_group_intersections:
            out |= set(entry)
        return out

    def referenced_users(self) -> set[str]:
        return set(self.allowed_users)


def _matching_clause(principal: Principal, perms: Permissions) -> str | None:
    """The ONE place an authorization decision is made.

    Returns a human-readable reason when access is granted, else None.

    `can_access` and `explain` both route through here deliberately. Two
    copies of an authorization rule will drift -- and when they do, the
    audit log confidently reports a decision the enforcement path did not
    make, which is a worse failure than either copy being wrong alone.
    """
    if perms.allow_anonymous:
        return "allow_anonymous"
    if perms.allow_all_datasource_users:
        return "allow_all_datasource_users"
    if principal.user_id in perms.allowed_users:
        return f"{principal.user_id} in allowed_users"
    hit = principal.groups & perms.allowed_groups
    if hit:
        return f"member of {sorted(hit)}"
    for required in perms.allowed_group_intersections:
        # An empty intersection would match everyone; treat it as no clause.
        if required and required <= principal.groups:
            return f"member of all of {sorted(required)}"
    return None


def can_access(principal: Principal, perms: Permissions) -> bool:
    """The authorization decision. Every retrieval path calls this."""
    return _matching_clause(principal, perms) is not None


def explain(principal: Principal, perms: Permissions) -> str:
    """Why a decision went the way it did. Used by the leak gate's output."""
    reason = _matching_clause(principal, perms)
    if reason is not None:
        return f"ALLOW: {reason}"
    if perms.is_empty:
        return "DENY: permissions are empty (matches nobody)"
    return "DENY: no matching clause"


def dangling_references(
    perms_list: Iterable[Permissions], graph: IdentityGraph
) -> dict[str, set[str]]:
    """ACL references the identity graph cannot resolve.

    These fail closed -- they match nobody -- so they are not a leak. They are
    the opposite: content silently invisible to the people who should see it,
    which gets reported as "the agent does not know about X" and is debugged
    for days at the wrong layer.
    """
    missing_groups, missing_users = set(), set()
    known_users = set(graph.users)
    for p in perms_list:
        missing_groups |= {g for g in p.referenced_groups() if not graph.knows_group(g)}
        missing_users |= {u for u in p.referenced_users() if u not in known_users}
    return {"groups": missing_groups, "users": missing_users}


# --------------------------------------------------------------------------
# Self-test
# --------------------------------------------------------------------------

def _self_test() -> int:
    g = IdentityGraph()
    for u in ["ana@nw.com", "ben@nw.com", "cara@nw.com", "dan@nw.com"]:
        g.add_user(u)
    g.add_membership("engineering", "ana@nw.com")
    g.add_membership("engineering", "ben@nw.com")
    g.add_membership("payments-team", "ana@nw.com")
    g.add_membership("hr", "cara@nw.com")
    # Nested: everyone in engineering is in employees.
    g.add_subgroup("employees", "engineering")
    g.add_membership("employees", "dan@nw.com")
    # A deliberate cycle; must not hang.
    g.add_subgroup("a", "b")
    g.add_subgroup("b", "a")

    ana, ben, cara, dan = (g.principal(u) for u in
                           ["ana@nw.com", "ben@nw.com", "cara@nw.com", "dan@nw.com"])

    checks: list[tuple[str, bool]] = []

    def check(label: str, got, want) -> None:
        checks.append((label, got == want))

    # Transitive membership
    check("ana inherits employees via engineering", "employees" in ana.groups, True)
    check("cara does not inherit employees", "employees" in cara.groups, False)
    check("dan is a direct member of employees", "employees" in dan.groups, True)

    # allowed_users
    p = Permissions(allowed_users=frozenset({"ana@nw.com"}))
    check("allowed_users hit", can_access(ana, p), True)
    check("allowed_users miss", can_access(ben, p), False)

    # allowed_groups
    p = Permissions(allowed_groups=frozenset({"engineering"}))
    check("group hit", can_access(ben, p), True)
    check("group miss", can_access(cara, p), False)

    # Nested group grants access
    p = Permissions(allowed_groups=frozenset({"employees"}))
    check("nested group grants", can_access(ana, p), True)
    check("non-member denied by nested group", can_access(cara, p), False)

    # Intersections: must be in ALL groups of one entry
    p = Permissions(allowed_group_intersections=(
        frozenset({"engineering", "payments-team"}),))
    check("intersection: ana in both", can_access(ana, p), True)
    check("intersection: ben in only one", can_access(ben, p), False)

    # Multiple intersections are alternatives
    p = Permissions(allowed_group_intersections=(
        frozenset({"engineering", "payments-team"}), frozenset({"hr"})))
    check("alternative intersection matches", can_access(cara, p), True)

    # Fail closed
    p = Permissions(allowed_groups=frozenset({"group-that-does-not-exist"}))
    check("unknown group matches nobody", any(can_access(x, p) for x in
                                              [ana, ben, cara, dan]), False)
    check("empty permissions match nobody", can_access(ana, Permissions()), False)

    # Empty intersection must not become allow-all
    p = Permissions(allowed_group_intersections=(frozenset(),))
    check("empty intersection is not allow-all", can_access(cara, p), False)

    # Allow-all flags
    check("allow_anonymous grants", can_access(cara, Permissions(allow_anonymous=True)), True)

    # Dangling references
    d = dangling_references([Permissions(allowed_groups=frozenset({"ghost"}),
                                         allowed_users=frozenset({"nobody@nw.com"}))], g)
    check("dangling group detected", d["groups"], {"ghost"})
    check("dangling user detected", d["users"], {"nobody@nw.com"})

    failed = [label for label, ok in checks if not ok]
    for label, ok in checks:
        print(f"  {'PASS' if ok else 'FAIL'}  {label}")
    print(f"\n{len(checks) - len(failed)}/{len(checks)} passed")
    return 1 if failed else 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--explain", nargs=2, metavar=("IDENTITIES.json", "DOC.json"),
                    help="Explain the decision for every user against one document")
    args = ap.parse_args()

    if args.self_test:
        return _self_test()

    if args.explain:
        graph = IdentityGraph.from_dict(json.loads(open(args.explain[0]).read()))
        doc = json.loads(open(args.explain[1]).read())
        perms = Permissions.from_dict(doc.get("permissions"))
        print(f"{doc.get('title', doc.get('id'))}\n")
        for user in graph.users:
            print(f"  {user:<22} {explain(graph.principal(user), perms)}")
        return 0

    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
