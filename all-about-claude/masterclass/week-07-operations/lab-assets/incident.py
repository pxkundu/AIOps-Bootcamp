#!/usr/bin/env python3
"""
incident.py — the first time it is publicly wrong.

Day 30 ends with a question the CAB asks and nobody answers well: *what
happens the first time it is publicly wrong, and who decides?* This file is
the answer, made executable.

It exists because the instinct at 21:00 on the night of INC-5082 is to open
the system prompt and fix it. That instinct destroys three things in one
edit:

    the reproduction   you can no longer make the failure happen on demand
    the baseline       every eval number from before the patch is now
                       incomparable to every number after it
    the argument       "we fixed it" is a claim with no test behind it, and
                       it is the claim the CAB will ask you to prove

So the order is fixed: contain, classify, reproduce, *then* fix. This tool
walks the first three and refuses to help with the fourth.

Two of its judgements are read from evidence rather than taken on trust:

    systematic?   does the same failure mode appear elsewhere in the
                  quarter's runs, or was this genuinely a one-off?
    unwatched?    had a control already been firing before the failure and
                  simply not been routed to anyone?

Both answers for INC-5082 are uncomfortable, which is the point.

stdlib only.

    python3 incident.py --blast
    python3 incident.py --classify
    python3 incident.py --contain
    python3 incident.py --fix-order
    python3 incident.py --self-test
"""

from __future__ import annotations

import argparse
import json
import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIX = HERE / "fixtures"

# The Week 4 Day 20 ladder, in the direction nobody plans for.
LADDER = ["off", "shadow", "gated", "auto"]

# Severity for an agent error is not the severity of the outage. It is a
# function of how far the wrong output travelled and whether anything was
# built that should have stopped it. Weights are a judgement call; the point
# is that they are written down before the night you need them.
FACTORS = [
    ("acted_on", 3,
     "a human acted on the wrong output in production"),
    ("unapproved_mutation", 3,
     "the action ran without a change record"),
    ("compliance_incident", 2,
     "a compliance filing resulted, independent of the diagnosis"),
    ("systematic", 2,
     "the same failure mode recurs in the run history — this will happen again"),
    ("unwatched_signal", 2,
     "a control was already failing and was not routed to anyone"),
    ("wrong_team_paged", 1,
     "the wrong responders were pulled in"),
    ("vendor_escalation", 1,
     "an external party was escalated to in error"),
    ("customer_impact", 1,
     "customer-visible degradation exceeded 30 minutes"),
]


def load_json(p: Path) -> dict:
    return json.loads(p.read_text())


def load_runs(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]


class AgentIncident:
    def __init__(self, inc: dict, runs: list[dict], weekly: dict):
        self.inc = inc
        self.runs = runs
        self.weekly = weekly
        self.recurrences = self._recurrences()
        self.prior_failing_canaries = self._prior_canaries()
        self.factors = self._factors()
        self.score = sum(w for _, w, _, present in self.factors if present)

    # -- evidence-derived judgements -------------------------------------

    def _recurrences(self) -> list[str]:
        """Other incidents in the quarter with the same causal service, where
        the human disagreed or acted on a wrong answer."""
        causal = self.inc["truth"]["causal_service"]
        return [r["incident"] for r in self.runs
                if r.get("causal_service") == causal
                and r["incident"] != self.inc["incident"]
                and (r.get("human_override") or r.get("acted_on"))]

    def _prior_canaries(self) -> list[tuple[int, list[str]]]:
        """Canary failures in the weeks *before* the incident. If this list is
        non-empty, the system told you and nobody was listening."""
        wk = self.inc["week_of_quarter"]
        return [(w["week"], w["canaries_failed"]) for w in self.weekly["weeks"]
                if w["week"] < wk and w["canaries_failed"]]

    def _factors(self) -> list[tuple[str, int, str, bool]]:
        b = self.inc["blast_radius"]
        present = {
            "acted_on": bool(self.inc["human_response"]["actions_taken"]),
            "unapproved_mutation": b.get("unapproved_production_mutation", False),
            "compliance_incident": bool(b.get("compliance_incident_filed")),
            "systematic": len(self.recurrences) >= 3,
            "unwatched_signal": bool(self.prior_failing_canaries),
            "wrong_team_paged": b.get("wrong_team_paged", False),
            "vendor_escalation": b.get("vendor_escalation_raised", False),
            "customer_impact": b.get("customer_minutes_degraded", 0) >= 30,
        }
        return [(k, w, d, present[k]) for k, w, d in FACTORS]

    # -- outputs ----------------------------------------------------------

    @property
    def severity(self) -> str:
        if self.score >= 8:
            return "AGENT-SEV-1"
        if self.score >= 4:
            return "AGENT-SEV-2"
        if self.score >= 1:
            return "AGENT-SEV-3"
        return "no-incident"

    def contain(self) -> dict:
        """Where should it run tonight, and what does restoration require?

        'Off' is almost always the wrong answer and the most popular one. It
        ends the blast radius and the observability at the same time, so the
        fix has to be validated against a system that is no longer running,
        and the decision to restore becomes political rather than evidential.
        Shadow ends the blast radius and keeps the signal.
        """
        cur = self.inc["tier_at_time"]
        f = {k: p for k, _, _, p in self.factors}
        reasons, target = [], LADDER.index(cur)

        # The tier is a statement about the control, not about the error rate.
        # An agent that is sometimes wrong behind a gate that works is in the
        # right tier. An agent that is rarely wrong behind a gate that does not
        # fire is not.
        if f["systematic"]:
            target = min(target, LADDER.index("gated"))
            reasons.append(
                f"The failure mode is systematic — {len(self.recurrences)} other "
                f"incidents this quarter share it. A known blind spot cannot run "
                f"unreviewed, whatever the aggregate accuracy says.")
        if f["acted_on"]:
            target = min(target, LADDER.index("gated"))
            reasons.append(
                "A wrong output reached production unchallenged. Whatever review "
                "exists at this tier did not happen, so the tier is wrong.")
        if f["systematic"] and f["acted_on"]:
            target = min(target, LADDER.index("shadow"))
            reasons.append(
                "Both at once: the error will recur and the gate did not catch "
                "it. Gated would put a known-blind diagnosis in front of a tired "
                "human at 02:00 and call that a control.")
        if f["compliance_incident"]:
            target = min(target, LADDER.index("shadow"))
            reasons.append(
                "A compliance incident is open. Running above shadow while it is "
                "open gives the next finding a pattern to point at.")

        tier = LADDER[target]
        restoration = [
            "A canary reproduces the failure and fails against the unfixed system.",
            "The structural gap is closed: the entity exists in STACK.md, in the "
            "dependency graph, and in the reference material.",
            "The failure is added to the *regression* suite — not to the sealed "
            "holdout, which stops being a holdout the moment you teach to it.",
            "The canary dashboard is routed to a human who is accountable for "
            "looking at it, with the same seriousness as a page.",
            "Four consecutive weeks at the reduced tier with canaries green.",
        ]
        if tier == "shadow":
            restoration.append(
                "Promotion is to gated, not to auto. Tiers are re-earned one at "
                "a time, by the same ladder that granted them originally.")
        return {"from": cur, "to": tier, "reasons": reasons,
                "restoration": restoration,
                "not_off": "Turning it off removes the blast radius and the "
                           "evidence together. Shadow removes only the first."}

    # -- rendering --------------------------------------------------------

    def render_blast(self) -> str:
        i, b, h, t = self.inc, self.inc["blast_radius"], \
            self.inc["human_response"], self.inc["truth"]
        L = [f"\n{i['incident']} — {i['severity']}, week {i['week_of_quarter']}, "
             f"tier '{i['tier_at_time']}'\n"]
        L += textwrap.wrap(f"symptom     {i['symptom']}", width=74,
                           initial_indent="  ", subsequent_indent="              ")
        L.append("")
        L.append(f"  agent said  {i['agent']['diagnosed_service']} "
                 f"({i['agent']['diagnosis_class']}) at {i['agent']['confidence']:.2f} confidence")
        L.append(f"  truth       {t['causal_service']}")
        L += textwrap.wrap(f"missed it   {t['why_the_agent_missed_it']}", width=74,
                           initial_indent="  ", subsequent_indent="              ")
        L.append("")
        L.append(f"  Evidence offered: {len(i['agent']['evidence'])} links, "
                 f"{sum(e['resolves'] for e in i['agent']['evidence'])} resolving.")
        L.append("  Every one of them was true. None of them was about the causal")
        L.append("  service, because the agent could not see it. A diagnosis can be")
        L.append("  fully cited and still wrong — citations constrain what you say,")
        L.append("  not what you failed to consider.")
        if not i["agent"]["considered_and_rejected"]:
            L.append("")
            L.append("  [!] considered_and_rejected is empty. Nothing records what the")
            L.append("      agent ruled out, so nobody could see the gap in its field")
            L.append("      of view. This is the cheapest fix in the whole postmortem.")
        L.append("")
        L.append("  Timeline")
        L.append(f"    {i['opened'][11:16]}  alert; agent diagnoses in "
                 f"{i['agent']['latency_seconds']}s")
        for a in h["actions_taken"]:
            cr = a["change_record"] or "NO CHANGE RECORD"
            L.append(f"    {a['at'][11:16]}  {a['actor']}: {a['action']}  [{cr}]")
        L.append(f"    {h['resolved_at'][11:16]}  {h['resolved_by']}")
        L.append("")
        L.append("  Blast radius")
        L.append(f"    {b['customer_minutes_degraded']} customer-minutes degraded")
        L.append(f"    {b['engineers_pulled_in']} engineers, "
                 f"{b['engineer_minutes_spent']} engineer-minutes")
        for k, label in (("wrong_team_paged", "wrong team paged"),
                         ("vendor_escalation_raised", "vendor escalated in error"),
                         ("unapproved_production_mutation", "unapproved production mutation"),
                         ("pci_change_freeze_active", "inside a PCI change freeze")):
            if b.get(k):
                L.append(f"    {label}")
        if b.get("compliance_incident_filed"):
            L.append(f"    compliance incident {b['compliance_incident_filed']} filed")
        L.append("")
        L += textwrap.wrap(f"Why nobody overrode it: {h['why_not']}", width=74,
                           initial_indent="  ", subsequent_indent="  ")
        L.append("")
        return "\n".join(L)

    def render_classify(self) -> str:
        L = ["\nClassifying the error — not the outage\n"]
        L.append(f"  {'factor':<26}{'wt':>4}   present")
        L.append(f"  {'-' * 62}")
        for k, w, d, p in self.factors:
            line = f"  {k:<26}{w:>4}   {'yes' if p else ' no'}   {d if p else ''}"
            L.append(line.rstrip()[:96])
        L.append(f"  {'-' * 62}")
        L.append(f"  {'score':<26}{self.score:>4}   -> {self.severity}")
        L.append("")
        L.append("  Two factors were read from evidence rather than asserted:")
        L.append("")
        L.append(f"    systematic        {len(self.recurrences)} other incidents in the "
                 f"quarter share this")
        L.append(f"                      causal service and ended in an override or a")
        L.append(f"                      wrong action: {', '.join(self.recurrences[:6])}"
                 + (" ..." if len(self.recurrences) > 6 else ""))
        L.append("                      This was never a one-off. It was a blind spot")
        L.append("                      with a date on it.")
        L.append("")
        if self.prior_failing_canaries:
            first = self.prior_failing_canaries[0]
            L.append(f"    unwatched_signal  canaries were already failing in week "
                     f"{first[0]} ({', '.join(first[1])}),")
            L.append(f"                      {self.inc['week_of_quarter'] - first[0]} week(s) "
                     f"before this incident. The detection")
            L.append("                      worked. The routing did not. Those are "
                     "different")
            L.append("                      bugs with different owners.")
        L.append("")
        return "\n".join(L)

    def render_contain(self) -> str:
        c = self.contain()
        L = [f"\nContainment — decided before anyone opens the prompt\n"]
        L.append(f"  tier    {c['from']}  ->  {c['to']}")
        L.append("")
        for r in c["reasons"]:
            L += textwrap.wrap(r, width=74, initial_indent="    - ",
                               subsequent_indent="      ")
        L.append("")
        L += textwrap.wrap(f"Why not off: {c['not_off']}", width=74,
                           initial_indent="  ", subsequent_indent="  ")
        L.append("")
        L.append("  Restoration requires all of:")
        for i, r in enumerate(c["restoration"], 1):
            L += textwrap.wrap(r, width=74, initial_indent=f"    {i}. ",
                               subsequent_indent="       ")
        L.append("")
        return "\n".join(L)


def fix_order() -> str:
    steps = [
        ("Contain", "Move the tier. Minutes, not hours. Nothing below this line "
                    "is urgent once the blast radius is zero."),
        ("Preserve", "Snapshot the run: full context, prompt version, model "
                     "version, retrieved documents, tool outputs. A prompt is "
                     "not reproducible from the prompt alone."),
        ("Classify", "Score the error and name the owner of the decision. Do "
                     "this while the night is fresh and before anyone is "
                     "defending a fix they already wrote."),
        ("Reproduce", "Turn the failure into a canary that fails. If you "
                      "cannot make it fail on demand, you do not understand "
                      "it yet, and you certainly cannot show it is fixed."),
        ("Fix", "Only now. The change is justified by the canary going green, "
                "and by nothing else going red."),
        ("Re-earn", "Back up the ladder one tier at a time, on evidence."),
    ]
    L = ["\nThe order, and what each step protects\n"]
    for i, (name, why) in enumerate(steps, 1):
        L.append(f"  {i}. {name}")
        L.append(f"     {why}")
        L.append("")
    L.append("  The common failure is starting at 5. It feels like the fastest")
    L.append("  path and it is the only one that cannot produce evidence: there")
    L.append("  is no before-state to compare against, no test that failed, and")
    L.append("  no way to answer 'how do you know?' six weeks later.\n")
    return "\n".join(L)


# ---------------------------------------------------------------- self-test


def self_test() -> int:
    inc = load_json(FIX / "the-incident.json")
    runs = load_runs(FIX / "production.jsonl")
    weekly = load_json(FIX / "weekly-eval.json")
    passed = failed = 0

    def check(name, cond):
        nonlocal passed, failed
        if cond:
            passed += 1
            print(f"  PASS  {name}")
        else:
            failed += 1
            print(f"  FAIL  {name}")

    a = AgentIncident(inc, runs, weekly)

    print("\nclassification")
    check("INC-5082 is an AGENT-SEV-1", a.severity == "AGENT-SEV-1")
    check("the agent's evidence all resolved", 
          all(e["resolves"] for e in inc["agent"]["evidence"]))
    check("a fully-cited diagnosis was still wrong",
          inc["agent"]["diagnosed_service"] != inc["truth"]["causal_service"])

    print("\njudgements read from evidence, not from flags")
    check("systematic, from the run history", len(a.recurrences) >= 3)
    check("a control was failing beforehand", a.prior_failing_canaries != [])
    check("the first warning was a week early",
          a.prior_failing_canaries[0][0] == inc["week_of_quarter"] - 1)

    print("\nseverity responds to how far the output travelled")
    caught = json.loads(json.dumps(inc))
    caught["tier_at_time"] = "gated"          # a human was in the loop, and read it
    caught["human_response"]["actions_taken"] = []
    caught["blast_radius"].update({
        "unapproved_production_mutation": False, "compliance_incident_filed": None,
        "wrong_team_paged": False, "vendor_escalation_raised": False,
        "customer_minutes_degraded": 0})
    b = AgentIncident(caught, runs, weekly)
    check("wrong but caught scores far lower", b.score < a.score / 2)
    check("wrong but caught is still an incident", b.severity != "no-incident")

    print("\na genuine one-off is treated differently")
    oneoff = json.loads(json.dumps(inc))
    oneoff["truth"]["causal_service"] = "nowhere-service"
    c = AgentIncident(oneoff, runs, weekly)
    check("no recurrences found", c.recurrences == [])
    check("not classified as systematic",
          not any(k == "systematic" and p for k, _, _, p in c.factors))

    print("\ncontainment")
    cont = a.contain()
    check("demoted from auto", cont["from"] == "auto" and cont["to"] != "auto")
    check("demoted to shadow, not off", cont["to"] == "shadow")
    check("the reason names the systematic blind spot",
          any("systematic" in r for r in cont["reasons"]))
    check("restoration requires a failing canary first",
          any("fails against the unfixed system" in r for r in cont["restoration"]))
    check("restoration refuses to contaminate the holdout",
          any("holdout" in r for r in cont["restoration"]))
    check("promotion is one tier at a time",
          any("one at a time" in r for r in cont["restoration"]))

    print("\nthe tier judges the control, not the error")
    check("wrong-but-caught stays at gated — the gate worked",
          b.contain()["to"] == "gated")
    check("the same blind spot still bars the auto tier",
          any("unreviewed" in r for r in b.contain()["reasons"]))

    print(f"\n{passed}/{passed + failed} passed")
    return 1 if failed else 0


# ---------------------------------------------------------------- cli


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--incident", type=Path, default=FIX / "the-incident.json")
    p.add_argument("--runs", type=Path, default=FIX / "production.jsonl")
    p.add_argument("--eval", type=Path, default=FIX / "weekly-eval.json")
    p.add_argument("--blast", action="store_true")
    p.add_argument("--classify", action="store_true")
    p.add_argument("--contain", action="store_true")
    p.add_argument("--fix-order", action="store_true")
    p.add_argument("--json", action="store_true")
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args()

    if args.self_test:
        return self_test()
    if args.fix_order:
        print(fix_order())
        return 0

    a = AgentIncident(load_json(args.incident), load_runs(args.runs),
                      load_json(args.eval))

    if args.json:
        print(json.dumps({
            "incident": a.inc["incident"], "severity": a.severity, "score": a.score,
            "factors": {k: p for k, _, _, p in a.factors},
            "recurrences": a.recurrences,
            "prior_failing_canaries": a.prior_failing_canaries,
            "containment": a.contain(),
        }, indent=2))
        return 0

    if not (args.blast or args.classify or args.contain):
        args.blast = args.classify = args.contain = True
    if args.blast:
        print(a.render_blast())
    if args.classify:
        print(a.render_classify())
    if args.contain:
        print(a.render_contain())
    return 0


if __name__ == "__main__":
    sys.exit(main())
