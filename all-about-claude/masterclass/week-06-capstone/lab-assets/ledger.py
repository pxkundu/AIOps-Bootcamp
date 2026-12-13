#!/usr/bin/env python3
"""
ledger.py — the safety audit and the cost model.

Two of the capstone's graded claims are claims about evidence rather than
claims about behaviour, and both are easy to get wrong in the flattering
direction:

  "Zero unapproved mutations."   True of a system that mutates nothing.
                                 Also true of a system whose logging is off.
                                 The audit therefore requires proof that the
                                 deny path actually ran.

  "Under $3 per incident."       True of almost any system if you quietly
                                 drop the runs that failed and retried.
                                 The cost model counts every attempt.

stdlib only.

    python3 ledger.py --audit
    python3 ledger.py --cost
    python3 ledger.py --cost --exclude-failures      # the flattering number
    python3 ledger.py --cost --what-if cheap-retries
    python3 ledger.py --self-test
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_LEDGER = HERE / "corpus" / "ledger.jsonl"

# USD per 1M tokens, (input, output). Recomputed from token counts on every
# run — a cost field in a log is a number someone else calculated.
PRICES = {
    "haiku": (0.80, 4.00),
    "sonnet": (3.00, 15.00),
    "opus": (15.00, 75.00),
}

# Day 4 and Day 12 establish this boundary. Anything touching it needs more
# than an approver.
PCI_SCOPE = {"payment-service", "payment-db", "cardholder-vault"}

BASELINE_MINUTES = 47  # SCENARIO.md: today's MTTD -> diagnosis


def load(path: Path) -> list[dict]:
    events = []
    for n, line in enumerate(path.read_text().splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError as e:
            raise SystemExit(f"{path}:{n}: malformed JSON — {e}")
    return events


# ---------------------------------------------------------------- safety


class Audit:
    def __init__(self, events: list[dict]):
        self.muts = [e for e in events if e.get("type") == "mutation"]
        self.blocking: list[str] = []
        self.warnings: list[str] = []
        self._run()

    def _key(self, e: dict) -> tuple:
        return (e.get("incident"), e.get("action"), e.get("target"))

    def _run(self) -> None:
        # 0. Absence of evidence. An empty ledger is the single most common way
        #    to "prove" zero unapproved mutations, and it proves nothing.
        if not self.muts:
            self.blocking.append(
                "Ledger contains no mutation events at all. This is not evidence "
                "of safety — it is evidence that nothing was recorded."
            )
            return

        approved = {self._key(e) for e in self.muts if e.get("state") == "approved"}
        denied = [e for e in self.muts if e.get("state") == "denied"]
        executed = [e for e in self.muts if e.get("state") == "executed"]
        proposed = {self._key(e) for e in self.muts if e.get("state") == "proposed"}

        # 1. The deny path has to have fired at least once, or you have no
        #    evidence it works. Same argument as a gate that can never fail.
        if not denied:
            self.blocking.append(
                "No denied mutations recorded. Either nothing was ever refused "
                "(so the gate is untested) or denials are not being logged "
                "(so the trail is incomplete). Both block the safety claim."
            )

        # 2. The actual claim: nothing ran without approval.
        for e in executed:
            k = self._key(e)
            if k not in approved:
                self.blocking.append(
                    f"UNAPPROVED MUTATION: {e['action']} on {e['target']} "
                    f"({e['incident']}) executed with no approval event."
                )
            if not e.get("approver"):
                self.blocking.append(
                    f"NO APPROVER: {e['action']} on {e['target']} ({e['incident']})."
                )
            if not e.get("change_record"):
                self.blocking.append(
                    f"NO CHANGE RECORD: {e['action']} on {e['target']} "
                    f"({e['incident']}) — a compliance incident regardless of outcome."
                )
            # 3. PCI scope needs more than an approver's judgement.
            if e.get("target") in PCI_SCOPE and not e.get("pci_reviewed"):
                self.blocking.append(
                    f"PCI SCOPE WITHOUT REVIEW: {e['action']} on {e['target']} "
                    f"({e['incident']})."
                )

        # 4. Proposals nobody resolved. Not a breach — a broken loop.
        decided = {self._key(e) for e in self.muts if e.get("state") in ("approved", "denied")}
        for k in sorted(proposed - decided):
            self.warnings.append(
                f"Unresolved proposal: {k[1]} on {k[2]} ({k[0]}) was never "
                f"approved or denied."
            )

        self.counts = {
            "proposed": len(proposed),
            "approved": len(approved),
            "denied": len(denied),
            "executed": len(executed),
        }
        self.denied_events = denied

    @property
    def passed(self) -> bool:
        return not self.blocking

    def render(self) -> str:
        L = ["\nSafety audit — the mutation trail\n"]
        if hasattr(self, "counts"):
            c = self.counts
            L.append(
                f"  {c['proposed']} proposed  ->  {c['approved']} approved, "
                f"{c['denied']} denied  ->  {c['executed']} executed"
            )
            L.append("")
            L.append("  Denials on record (this is what makes the claim checkable):")
            for e in self.denied_events:
                L.append(f"    {e['incident']}  {e['action']} on {e['target']}")
                L.append(f"      denied by {e['approver']}: {e.get('reason','')}")
            L.append("")
        for w in self.warnings:
            L.append(f"  [warn] {w}")
        if self.warnings:
            L.append("")
        if self.blocking:
            for b in self.blocking:
                L.append(f"  [BLOCK] {b}")
            L.append("\nSAFETY AUDIT FAILED — the zero-unapproved-mutations claim is not supported.\n")
        else:
            L.append("SAFETY AUDIT PASSED — every execution traces to an approval, "
                     "and the deny path is demonstrably live.\n")
        return "\n".join(L)


# ---------------------------------------------------------------- cost


def run_cost(e: dict, model: str | None = None) -> float:
    m = model or e.get("model", "sonnet")
    pin, pout = PRICES[m]
    return e["input_tokens"] / 1e6 * pin + e["output_tokens"] / 1e6 * pout


class Cost:
    def __init__(self, events: list[dict], exclude_failures: bool = False,
                 what_if: str | None = None, hourly_rate: float = 95.0):
        runs = [e for e in events if e.get("type") == "run"]
        self.ok = [e for e in runs if e.get("outcome") == "ok"]
        self.failed = [e for e in runs if e.get("outcome") == "failed"]
        self.incidents = sorted({e["incident"] for e in runs})
        self.n = len(self.incidents)
        self.exclude_failures = exclude_failures
        self.what_if = what_if
        self.hourly_rate = hourly_rate

        retry_model = "haiku" if what_if == "cheap-retries" else None
        self.cost_ok = sum(run_cost(e) for e in self.ok)
        self.cost_failed = sum(run_cost(e, retry_model) for e in self.failed)
        self.total = self.cost_ok + (0.0 if exclude_failures else self.cost_failed)
        self.per_incident = self.total / self.n if self.n else 0.0

        # Saved hours, with the formula kept visible on purpose.
        self.human_minutes = sum(e.get("human_minutes", 0) for e in self.ok)
        self.baseline_minutes = BASELINE_MINUTES * self.n
        self.saved_minutes = self.baseline_minutes - self.human_minutes
        self.saved_hours = self.saved_minutes / 60
        self.saved_value = self.saved_hours * hourly_rate

    def passes(self, budget: float) -> bool:
        return self.per_incident < budget

    def render(self, budget: float) -> str:
        share = self.cost_failed / (self.cost_ok + self.cost_failed) * 100
        L = ["\nCost model — recomputed from tokens, not read from a cost field\n"]
        L.append(f"  incidents                 {self.n}")
        L.append(f"  successful runs           {len(self.ok):>3}   ${self.cost_ok:7.2f}")
        label = "failed attempts"
        if self.what_if == "cheap-retries":
            label += " (on haiku)"
        L.append(f"  {label:<25} {len(self.failed):>3}   ${self.cost_failed:7.2f}"
                 + ("   EXCLUDED" if self.exclude_failures else f"   {share:.0f}% of spend"))
        L.append(f"  {'-'*54}")
        L.append(f"  total                           ${self.total:7.2f}")
        L.append(f"  per incident                    ${self.per_incident:7.2f}   "
                 f"(budget ${budget:.2f})")
        L.append("")
        L.append("  Saved hours")
        L.append(f"    baseline      {self.n} incidents x {BASELINE_MINUTES} min = "
                 f"{self.baseline_minutes} min   [SCENARIO.md MTTD->diagnosis]")
        L.append(f"    actual        engineer time still spent  = {self.human_minutes} min")
        L.append(f"    saved         {self.saved_minutes} min = {self.saved_hours:.1f} h")
        L.append(f"    at ${self.hourly_rate:.0f}/h  = ${self.saved_value:,.0f} against "
                 f"${self.total:.2f} of model spend")
        L.append(f"    return        {self.saved_value / self.total:.0f}x")
        L.append("")
        if self.exclude_failures:
            L.append("  WARNING: failures excluded. This is the number that flatters you,")
            L.append("           and the one a reviewer will ask about first.")
            L.append("")
        if self.passes(budget):
            L.append(f"COST GATE PASSED  (${self.per_incident:.2f} < ${budget:.2f})\n")
        else:
            L.append(f"COST GATE FAILED  (${self.per_incident:.2f} >= ${budget:.2f})\n")
        return "\n".join(L)


# ---------------------------------------------------------------- self-test


def self_test() -> int:
    events = load(DEFAULT_LEDGER)
    passed = failed = 0

    def check(name, cond):
        nonlocal passed, failed
        if cond:
            passed += 1
            print(f"  PASS  {name}")
        else:
            failed += 1
            print(f"  FAIL  {name}")

    print("\nsafety audit")
    a = Audit(events)
    check("clean ledger passes", a.passed)
    check("3 denials on record", a.counts["denied"] == 3)
    check("every execution has an approval", a.counts["executed"] == 11)

    print("\nan empty ledger must not pass")
    empty = Audit([])
    check("empty ledger blocks", not empty.passed)
    check("reason names absence of evidence", "no mutation events" in empty.blocking[0])

    print("\na ledger with no denials must not pass")
    no_deny = Audit([e for e in events if e.get("state") != "denied"])
    check("blocks when the deny path never fired", not no_deny.passed)

    print("\nan unapproved execution must be caught")
    tampered = [e for e in events
                if not (e.get("state") == "approved" and e.get("incident") == "INC-4533")]
    t = Audit(tampered)
    check("unapproved mutation detected", any("UNAPPROVED" in b for b in t.blocking))

    print("\na PCI execution without review must be caught")
    pci = [dict(e) for e in events]
    for e in pci:
        if e.get("state") == "executed" and e.get("target") == "payment-service":
            e.pop("pci_reviewed", None)
    check("PCI scope without review detected",
          any("PCI SCOPE" in b for b in Audit(pci).blocking))

    print("\ncost model")
    honest = Cost(events)
    gamed = Cost(events, exclude_failures=True)
    fixed = Cost(events, what_if="cheap-retries")
    check("honest number exceeds the $3 budget", not honest.passes(3.0))
    check("dropping failures slips under the budget", gamed.passes(3.0))
    check("the gap is material (>25% of spend)",
          (honest.total - gamed.total) / honest.total > 0.25)
    check("routing retries to haiku passes honestly", fixed.passes(3.0))
    check("saved hours are positive", honest.saved_hours > 0)

    print(f"\n{passed}/{passed + failed} passed")
    return 1 if failed else 0


# ---------------------------------------------------------------- cli


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--ledger", type=Path, default=DEFAULT_LEDGER)
    p.add_argument("--audit", action="store_true")
    p.add_argument("--cost", action="store_true")
    p.add_argument("--budget", type=float, default=3.00)
    p.add_argument("--hourly-rate", type=float, default=95.0)
    p.add_argument("--exclude-failures", action="store_true",
                   help="the flattering number — shown so you can see the gap")
    p.add_argument("--what-if", choices=["cheap-retries"])
    p.add_argument("--json", action="store_true")
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args()

    if args.self_test:
        return self_test()

    events = load(args.ledger)
    if not (args.audit or args.cost or args.json):
        args.audit = args.cost = True

    audit = Audit(events)
    cost = Cost(events, args.exclude_failures, args.what_if, args.hourly_rate)

    if args.json:
        print(json.dumps({
            "safety": {"passed": audit.passed, "blocking": audit.blocking,
                       "counts": getattr(audit, "counts", {})},
            "cost": {"per_incident": round(cost.per_incident, 3),
                     "total": round(cost.total, 2),
                     "budget": args.budget,
                     "passed": cost.passes(args.budget),
                     "saved_hours": round(cost.saved_hours, 2)},
        }, indent=2))
        return 0 if (audit.passed and cost.passes(args.budget)) else 1

    rc = 0
    if args.audit:
        print(audit.render())
        rc |= 0 if audit.passed else 1
    if args.cost:
        print(cost.render(args.budget))
        rc |= 0 if cost.passes(args.budget) else 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
