#!/usr/bin/env python3
"""validate_agent.py -- the publishing gate for declaratively-authored agents.

An agent spec is what a business user produces in the builder. This validator
is what stands between that spec and production, and it checks governance
properties that a schema cannot:

  1. IDENTITY.      An agent runs as the INVOKING user unless an exception is
                    argued and approved. This is the single property that
                    stops "publish an agent" from becoming a privilege-
                    escalation primitive.

  2. TOOL ACCESS.   Every tool exists in the registry, and the agent's owner
                    is inside that tool's access scope. Builders compose from
                    a reviewed catalogue; they do not invent capability.

  3. WRITE SAFETY.  Write tools require confirmation unless the registry
                    entry argues otherwise in `rationale`.

  4. KNOWLEDGE.     Scopes name real connectors. `all-connectors` is allowed
                    for user-identity agents (the ACL layer bounds them) and
                    forbidden for service-identity agents (nothing does).

  5. PUBLISHING.    A published agent has an owner, a description and a
                    review date. An unowned agent in production is a thing
                    nobody will turn off when it goes wrong.

    python3 validate_agent.py examples/*.agent.yaml
    python3 validate_agent.py examples/ticket-deflection.agent.yaml --strict
"""
from __future__ import annotations

import argparse
import datetime as dt
import pathlib
import sys

try:
    import yaml
except ImportError:
    sys.exit("PyYAML required: pip install pyyaml")

MODES = {"auto", "workflow"}
TRIGGERS = {"chat", "form", "schedule", "content"}
IDENTITIES = {"invoking_user", "service_account"}
# Ordered so "weaker than" is a numeric comparison. An agent may move UP this
# scale from whatever the registry declares; moving down is a policy override
# from inside the artifact being governed, which defeats the registry.
STRICTNESS = {"never": 0, "risk_based": 1, "always": 2}
REQUIRED = ["name", "description", "owner", "mode", "trigger", "instructions", "runs_as"]


class Result:
    def __init__(self, path: str) -> None:
        self.path = path
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)

    @property
    def ok(self) -> bool:
        return not self.errors


def load_registry(path: pathlib.Path) -> dict:
    reg = yaml.safe_load(path.read_text())
    return {
        "tools": {t["name"]: t for t in reg.get("tools", [])},
        "policy": reg.get("policy", {}),
    }


def validate(spec: dict, registry: dict, result: Result, strict: bool = False) -> None:
    tools = registry["tools"]
    policy = registry["policy"]

    # ---- required fields -------------------------------------------------
    for field in REQUIRED:
        if not spec.get(field):
            result.error(f"missing required field: {field}")
    if result.errors:
        return

    # ---- mode / trigger --------------------------------------------------
    if spec["mode"] not in MODES:
        result.error(f"mode must be one of {sorted(MODES)}, got {spec['mode']!r}")

    trigger = spec["trigger"]
    ttype = trigger.get("type") if isinstance(trigger, dict) else trigger
    if ttype not in TRIGGERS:
        result.error(f"trigger.type must be one of {sorted(TRIGGERS)}, got {ttype!r}")

    if spec["mode"] == "workflow" and not spec.get("steps"):
        result.error("workflow mode requires `steps`")
    if spec["mode"] == "auto" and spec.get("steps"):
        result.warn("auto mode ignores `steps` — the agent plans its own path. "
                    "If the sequence is fixed, use workflow mode and mean it.")

    # ---- 1. IDENTITY -----------------------------------------------------
    runs_as = spec["runs_as"]
    if runs_as not in IDENTITIES:
        result.error(f"runs_as must be one of {sorted(IDENTITIES)}, got {runs_as!r}")
    elif runs_as == "service_account":
        # A scheduled or content-triggered agent has no invoking user, so this
        # is sometimes unavoidable. It is never casual.
        for requirement in policy.get("service_account_requires", []):
            if requirement == "named_owner" and not spec.get("owner"):
                result.error("service_account requires a named owner")
            elif requirement == "security_review" and not spec.get("security_review"):
                result.error("service_account requires `security_review` "
                             "(reviewer and date)")
            elif requirement == "review_date" and not spec.get("review_date"):
                result.error("service_account requires a `review_date`")
            elif requirement == "explicit_knowledge_scope":
                scopes = spec.get("knowledge", {}).get("scopes", [])
                if "all-connectors" in scopes:
                    result.error(
                        "service_account may NOT use the `all-connectors` scope. "
                        "A user-identity agent is bounded by the invoking user's "
                        "ACLs; a service identity has no such bound, so the scope "
                        "is the only limit and it must be explicit.")
                if not scopes:
                    result.error("service_account requires an explicit knowledge scope")
        if ttype == "chat":
            result.error("a chat-triggered agent HAS an invoking user — "
                         "runs_as must be invoking_user")

    # ---- 2 & 3. TOOLS ----------------------------------------------------
    owner_groups = set(spec.get("owner_groups", []))
    for name in spec.get("tools", []):
        tool = tools.get(name)
        if tool is None:
            result.error(f"unknown tool {name!r} — not in the registry")
            continue

        available = set(tool.get("available_to", []))
        if not available:
            result.error(f"tool {name!r} is listed in the registry but granted to "
                         f"nobody ({tool.get('rationale','no rationale').strip()[:80]})")
        elif "everyone" not in available and owner_groups and not (owner_groups & available):
            result.error(f"owner is not in the access scope for {name!r} "
                         f"(needs one of {sorted(available)})")
        elif "everyone" not in available and not owner_groups:
            result.warn(f"cannot verify access scope for {name!r} — "
                        f"spec declares no `owner_groups`")

        if tool.get("access") == "write":
            registry_policy = tool.get("confirmation", "always")
            declared = spec.get("confirmations", {}).get(name, registry_policy)

            if declared not in STRICTNESS:
                result.error(f"unknown confirmation {declared!r} for {name!r}")
                continue

            # Check WEAKENING first. Ordering matters here: an earlier version
            # tested `declared == "never"` before comparing against the
            # registry, so an agent overriding `always` down to `never` fell
            # into the never-branch and only warned. The registry comparison
            # has to happen regardless of which value was declared.
            if STRICTNESS[declared] < STRICTNESS[registry_policy]:
                result.error(f"agent WEAKENS confirmation for {name!r}: registry "
                             f"says {registry_policy!r}, agent says {declared!r}. "
                             f"Agents may tighten a policy, never loosen it — "
                             f"change the registry entry under review instead.")
                continue

            if STRICTNESS[declared] > STRICTNESS[registry_policy]:
                result.warn(f"agent tightens confirmation for {name!r} "
                            f"({registry_policy!r} → {declared!r}) — allowed")

            if declared == "never":
                if not tool.get("rationale"):
                    result.error(f"write tool {name!r} has confirmation=never with "
                                 f"no rationale in the registry")
                elif tool.get("reversible") is False:
                    result.error(f"write tool {name!r} is IRREVERSIBLE and cannot "
                                 f"use confirmation=never")
                else:
                    result.warn(f"write tool {name!r} runs without confirmation — "
                                f"verify the rationale still holds")

    # ---- 4. KNOWLEDGE ----------------------------------------------------
    scopes = spec.get("knowledge", {}).get("scopes", [])
    if not scopes:
        result.warn("no knowledge scopes — the agent has no grounding and will "
                    "answer from the model's prior alone")
    if spec.get("knowledge", {}).get("bypass_permissions"):
        result.error("`bypass_permissions` is not a supported option and never "
                     "will be. If an agent needs broader reach, widen the "
                     "invoking user's access in the SOURCE system where it is "
                     "audited, not here.")

    # ---- 5. PUBLISHING ---------------------------------------------------
    if spec.get("status") == "published":
        if not spec.get("review_date"):
            result.error("published agents require a `review_date`")
        else:
            try:
                due = dt.date.fromisoformat(str(spec["review_date"]))
                if due < dt.date.today():
                    result.warn(f"review date {due} has passed — re-review before "
                                f"this agent keeps running")
            except ValueError:
                result.error(f"review_date is not an ISO date: {spec['review_date']!r}")
        if len(spec.get("description", "")) < 30:
            result.warn("description is thin — it is how users decide whether to "
                        "trust this agent in the library")

    if strict and result.warnings:
        result.errors.extend(f"(strict) {w}" for w in result.warnings)
        result.warnings.clear()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("specs", nargs="+")
    ap.add_argument("--registry", default="tool-registry.yaml")
    ap.add_argument("--strict", action="store_true",
                    help="Treat warnings as errors (use in CI for published agents)")
    args = ap.parse_args()

    registry = load_registry(pathlib.Path(args.registry))
    results: list[Result] = []

    for raw in args.specs:
        path = pathlib.Path(raw)
        r = Result(str(path))
        try:
            spec = yaml.safe_load(path.read_text())
            if not isinstance(spec, dict):
                r.error("spec is not a YAML mapping")
            else:
                validate(spec, registry, r, strict=args.strict)
        except FileNotFoundError:
            r.error("file not found")
        except yaml.YAMLError as exc:
            r.error(f"invalid YAML: {exc}")
        results.append(r)

    for r in results:
        status = "✅ PASS" if r.ok else "🚫 FAIL"
        print(f"{status}  {r.path}")
        for e in r.errors:
            print(f"    error:   {e}")
        for w in r.warnings:
            print(f"    warning: {w}")
        print()

    failed = sum(1 for r in results if not r.ok)
    print(f"{len(results) - failed}/{len(results)} specs passed")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
