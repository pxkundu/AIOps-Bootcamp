#!/usr/bin/env python3
"""
qbr.py — the quarter is over and the budget was approved for one quarter.

SCENARIO.md said $4,000 a month, approved for three months. This is the
conversation at the end of the third month, and it is a different genre from
the Day 30 change advisory board. The CAB asked whether it was safe. The
quarterly review asks whether it was worth it, and the honest answer here is
not the one on the slide.

The flattering number is 72x. It is the quarter's benefit divided by the
model bill for incident runs, which is $356 — about four engineer-hours.
Every exclusion that produces it is defensible in isolation and the result
is off by a factor of eighty-six. `--launch` builds it in front of you,
one omission at a time.

The number that survives contact with a CFO sorts benefits by how hard they
would be to argue with:

    measured      diagnosis time, from the run log, against a baseline that
                  was on the VP's slide before any of this started
    arguable      postmortem time saved — but only on the postmortems that
                  would have been written anyway, which was 31% of them
    claimed       repeat incidents down 14 points, which may be the agent or
                  may be the platform maturing

and it counts the costs that are not on the invoice. The largest line in the
quarter is 208 hours of platform maintenance: 0.4 FTE keeping skills,
references and STACK.md true. That is 56x the incident model spend, and it
is the line nobody forecasts.

On strictly defensible numbers the first quarter does not pay for itself.
That is not a failure, and `--verdict` explains why — but it has to be said
first, out loud, by you, before someone else finds it.

stdlib only.

    python3 qbr.py --costs
    python3 qbr.py --benefits
    python3 qbr.py --verdict
    python3 qbr.py --launch
    python3 qbr.py --self-test
"""

from __future__ import annotations

import argparse
import json
import sys
import textwrap
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIX = HERE / "fixtures"

PRICES = {"haiku": (0.80, 4.00), "sonnet": (3.00, 15.00), "opus": (15.00, 75.00)}

# Next quarter, if the structural fixes from Day 31 and Day 32 hold. The
# maintenance figure is the whole argument: the quarter's 0.4 FTE included
# building canary routing, closing the search-service gap and recovering from
# week 8. None of that recurs. Some of it had better not.
FORWARD = {
    "platform_maintenance": 104.0,     # 0.2 FTE
    "eval_harness_upkeep": 30.0,
    "agent_oncall": 31.0,
}


def load_runs(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]


def run_cost(r: dict) -> float:
    pin, pout = PRICES[r.get("model", "sonnet")]
    return r["input_tokens"] / 1e6 * pin + r["output_tokens"] / 1e6 * pout


class QBR:
    def __init__(self, runs: list[dict], oh: dict):
        self.runs = runs
        self.oh = oh
        self.n = len(runs)
        self.rate = oh["rates"]["engineer_hourly_usd"]
        base, obs = oh["baseline"], oh["observed"]

        # ---- costs. The model bill is recomputed from tokens; a cost field
        # in a log is a number someone else calculated.
        #
        # Scope matters as much as arithmetic. The $8,980 of interactive usage
        # is 180 engineers using Claude Code for code review, tests and docs.
        # It lands on the same invoice and the same budget line, and it is not
        # this programme's cost — charging it here while counting none of its
        # benefit is the same error as --launch, pointed the other way.
        ms = oh["model_spend_usd"]
        self.model_incidents = sum(run_cost(r) for r in runs)
        self.model_in_scope = self.model_incidents + ms["evals_and_canaries"]
        self.model_interactive = ms["interactive_usage"]
        self.model_invoice = self.model_in_scope + self.model_interactive

        self.hours = {k: v for k, v in oh["engineer_time_hours"].items()
                      if not k.startswith("_")}
        self.people_cost = sum(self.hours.values()) * self.rate
        self.total_cost = self.model_in_scope + self.people_cost

        b = oh["budget_usd"]
        self.budget = b["monthly"] * b["approved_months"]

        # ---- benefits, sorted by how hard they are to argue with.
        saved_min = sum(max(0, base["diagnosis_minutes"] - r["human_minutes"])
                        for r in runs)
        self.diagnosis_hours = saved_min / 60
        self.diagnosis_value = self.diagnosis_hours * self.rate

        # Only the postmortems that would have been written anyway are a
        # saving. The rest are new work, and new work is a cost.
        would_have = self.n * base["postmortem_completion_rate"]
        self.pm_hours = would_have * (base["postmortem_hours"] - obs["postmortem_hours"])
        self.pm_value = self.pm_hours * self.rate

        extra_pm = self.n * (obs["postmortem_completion_rate"]
                             - base["postmortem_completion_rate"])
        self.extra_postmortems = extra_pm
        self.extra_pm_hours = extra_pm * obs["postmortem_hours"]
        self.extra_pm_cost = self.extra_pm_hours * self.rate

        avoided = self.n * (base["repeat_incident_rate"] - obs["repeat_incident_rate"])
        self.avoided_incidents = avoided
        # A repeat incident costs its diagnosis plus the response around it.
        self.avoided_value = avoided * 3.8 * self.rate

        self.strict = self.diagnosis_value + self.pm_value
        self.full = self.strict + self.avoided_value - self.extra_pm_cost

    # -- verdict ----------------------------------------------------------

    @property
    def strict_net(self) -> float:
        return self.strict - self.total_cost

    @property
    def full_net(self) -> float:
        return self.full - self.total_cost

    def forward(self) -> dict:
        hours = sum(FORWARD.values())
        cost = self.model_in_scope + hours * self.rate
        return {"hours": hours, "cost": cost, "benefit": self.full,
                "net": self.full - cost,
                "ratio": self.full / cost if cost else 0.0}

    def verdict(self, adoption_recovering: bool = True) -> dict:
        fwd = self.forward()
        reasons = []
        if self.strict_net > 0:
            call = "EXPAND"
            reasons.append("The quarter paid for itself on measured benefits alone.")
        elif fwd["net"] > 0 and adoption_recovering:
            call = "RENEW, NARROWED"
            reasons.append(
                f"On strictly measured benefits the quarter lost "
                f"${abs(self.strict_net):,.0f}. Say this first.")
            reasons.append(
                f"The loss is dominated by {self.hours['platform_maintenance']:.0f} "
                f"hours of platform maintenance, most of which was building "
                f"things that now exist: canary routing, the dependency graph, "
                f"the week-8 recovery.")
            reasons.append(
                f"At steady-state maintenance ({FORWARD['platform_maintenance']:.0f} "
                f"hours, 0.2 FTE) the same benefits return "
                f"${fwd['net']:,.0f} — a {fwd['ratio']:.1f}x quarter, not a 72x one.")
            reasons.append(
                "Renewal is therefore a bet on that maintenance figure, and it "
                "should be written as one.")
        else:
            call = "KILL"
            reasons.append(
                "Neither the measured quarter nor the forward case clears cost.")
        return {"call": call, "reasons": reasons, "forward": fwd,
                "conditions": [
                    f"Platform maintenance under {FORWARD['platform_maintenance']:.0f} "
                    f"hours next quarter, reported monthly, not at the next review.",
                    "Canary pass rate reported weekly to a named owner — the control "
                    "that would have caught INC-5082 a week early.",
                    "Weekly-active engineers above the week-5 peak by quarter end, or "
                    "the capability is real and the product is not.",
                    "No AGENT-SEV-1. One is a lesson; two in two quarters is a "
                    "pattern and the answer changes.",
                ],
                "kill_criteria": [
                    "A second unapproved production mutation traceable to a "
                    "diagnosis. Not negotiable, and written down now rather than "
                    "argued about then.",
                    "Steady-state maintenance above 0.4 FTE for two consecutive "
                    "quarters — at that point you have hired someone to maintain a "
                    "tool that saves less than they cost.",
                    "Weekly-active below 25% for a full quarter.",
                ]}

    # -- rendering --------------------------------------------------------

    def render_costs(self) -> str:
        ms = self.oh["model_spend_usd"]
        L = ["\nWhat the quarter cost\n"]
        L.append("  Model spend, in scope")
        L.append(f"    incident runs ({self.n} incidents)      "
                 f"${self.model_incidents:>10,.0f}   recomputed from tokens")
        L.append(f"    evals and canaries                 "
                 f"${ms['evals_and_canaries']:>10,.0f}")
        L.append(f"    {'':<34}{'-' * 11}")
        L.append(f"    {'subtotal':<34}${self.model_in_scope:>10,.0f}")
        L.append("")
        L.append(f"  Engineer time, at ${self.rate:.0f}/h")
        for k, v in sorted(self.hours.items(), key=lambda kv: -kv[1]):
            L.append(f"    {k.replace('_', ' '):<34}${v * self.rate:>10,.0f}"
                     f"   {v:>6.1f} h")
        L.append(f"    {'':<34}{'-' * 11}")
        L.append(f"    {'subtotal':<34}${self.people_cost:>10,.0f}")
        L.append("")
        L.append(f"  {'TOTAL, this programme':<36}${self.total_cost:>10,.0f}")
        L.append("")
        ratio = self.people_cost / self.model_incidents
        L.append(f"  Engineer time is {ratio:.0f}x the incident model spend. The budget")
        L.append(f"  conversation was about tokens; the quarter was about "
                 f"${self.people_cost:,.0f} of")
        L.append("  people. Nobody approved that line, because nobody put it on a slide.")
        L.append("")
        L.append("  Not charged here, and on the same invoice")
        L.append(f"    interactive usage (180 engineers)  "
                 f"${self.model_interactive:>10,.0f}")
        L.append("")
        L.append("    This is Claude Code for code review, tests and docs. It shares")
        L.append("    the budget line and it is a different programme with benefits")
        L.append("    nobody measured. Charging it to the incident commander while")
        L.append("    counting none of its return would be the --launch trick run")
        L.append("    backwards, and it would be just as wrong.")
        L.append("")
        L.append(f"    Against the budget: ${self.model_invoice:,.0f} of "
                 f"${self.budget:,.0f} approved "
                 f"({self.model_invoice / self.budget:.0%}).")
        L.append("    The budget was never the binding constraint. The people were.")
        L.append("")
        return "\n".join(L)

    def render_benefits(self) -> str:
        b, o = self.oh["baseline"], self.oh["observed"]
        L = ["\nWhat the quarter returned, sorted by how hard it is to argue with\n"]
        L.append("  MEASURED — from the run log, against a pre-existing baseline")
        L.append(f"    diagnosis time   {self.n} incidents, "
                 f"{b['diagnosis_minutes']} min -> "
                 f"{sum(r['human_minutes'] for r in self.runs) / self.n:.0f} min")
        L.append(f"                     {self.diagnosis_hours:>8.0f} h   "
                 f"${self.diagnosis_value:>9,.0f}")
        L.append("")
        L.append("  ARGUABLE — real, but the denominator is a choice")
        L.append(f"    postmortems      {b['postmortem_hours']:.1f} h -> "
                 f"{o['postmortem_hours']:.2f} h each, counted only on the")
        L.append(f"                     {b['postmortem_completion_rate']:.0%} that were "
                 f"being written before")
        L.append(f"                     {self.pm_hours:>8.0f} h   ${self.pm_value:>9,.0f}")
        L.append("")
        L.append(f"    The other {self.extra_postmortems:.0f} postmortems are now written and were")
        L.append(f"    not before. That is worth having and it is not a saving —")
        L.append(f"    it is {self.extra_pm_hours:.0f} hours of new work, ${self.extra_pm_cost:,.0f}, and it")
        L.append(f"    belongs in the cost column. Completion going up is a quality")
        L.append(f"    outcome that costs money. Both halves are true.")
        L.append("")
        L.append("  CLAIMED — plausible, attributable to several things at once")
        L.append(f"    repeat incidents {b['repeat_incident_rate']:.0%} -> "
                 f"{o['repeat_incident_rate']:.0%}, "
                 f"~{self.avoided_incidents:.0f} avoided")
        L.append(f"                     {self.avoided_incidents * 3.8:>8.0f} h   "
                 f"${self.avoided_value:>9,.0f}")
        L.append("    The quarter also included a platform migration and two new")
        L.append("    runbooks. Offer this number, then say what else could explain it.")
        L.append("")
        L.append(f"  {'strict (measured + arguable)':<34}${self.strict:>10,.0f}")
        L.append(f"  {'full (net of the new postmortems)':<34}${self.full:>10,.0f}")
        L.append("")
        return "\n".join(L)

    def render_verdict(self) -> str:
        v = self.verdict()
        f = v["forward"]
        L = ["\nThe recommendation\n"]
        L.append(f"  {'strict benefits':<26}${self.strict:>10,.0f}")
        L.append(f"  {'full benefits':<26}${self.full:>10,.0f}")
        L.append(f"  {'cost':<26}${self.total_cost:>10,.0f}")
        L.append(f"  {'-' * 38}")
        L.append(f"  {'net, strict':<26}${self.strict_net:>10,.0f}   "
                 f"{self.strict / self.total_cost:.2f}x")
        L.append(f"  {'net, full':<26}${self.full_net:>10,.0f}   "
                 f"{self.full / self.total_cost:.2f}x")
        L.append("")
        L.append(f"  Next quarter at steady-state maintenance ({f['hours']:.0f} h)")
        L.append(f"  {'projected cost':<26}${f['cost']:>10,.0f}")
        L.append(f"  {'projected net':<26}${f['net']:>10,.0f}   {f['ratio']:.2f}x")
        L.append("")
        L.append(f"  >>> {v['call']}")
        L.append("")
        for r in v["reasons"]:
            L += textwrap.wrap(r, width=74, initial_indent="    - ",
                               subsequent_indent="      ")
        L.append("")
        L.append("  Conditions, each one a number with a date:")
        for i, c in enumerate(v["conditions"], 1):
            L += textwrap.wrap(c, width=74, initial_indent=f"    {i}. ",
                               subsequent_indent="       ")
        L.append("")
        L.append("  Kill criteria, written now because they are unwritable later:")
        for i, c in enumerate(v["kill_criteria"], 1):
            L += textwrap.wrap(c, width=74, initial_indent=f"    {i}. ",
                               subsequent_indent="       ")
        L.append("")
        return "\n".join(L)

    def render_launch(self) -> str:
        """How the number on the slide is manufactured."""
        ms = self.oh["model_spend_usd"]
        headline = self.full / self.model_incidents
        rows = [
            ("incident model spend", self.model_incidents,
             "the line the budget named"),
            ("+ evals and canaries", ms["evals_and_canaries"],
             "the cost of knowing it works"),
            ("+ agent on-call", self.hours["agent_oncall"] * self.rate,
             "someone carries this pager"),
            ("+ the week-7 incident", (self.hours["incident_5082_response"]
                                       + self.hours["incident_5082_followup"]) * self.rate,
             "a cost of the system, not an accident"),
            ("+ eval harness upkeep", self.hours["eval_harness_upkeep"] * self.rate,
             "the harness does not maintain itself"),
            ("+ platform maintenance", self.hours["platform_maintenance"] * self.rate,
             "0.4 FTE keeping it true"),
        ]
        L = [f"\nHow the {headline:.0f}x is built\n"]
        L.append(f"  Same quarter, same ${self.full:,.0f} of benefit, every line below")
        L.append("  a real cost that someone chose not to subtract.")
        L.append("")
        running = 0.0
        for label, amt, note in rows:
            running += amt
            L.append(f"  {label:<26}${running:>9,.0f}{self.full / running:>8.1f}x"
                     f"   {note}")
        L.append("")
        L.append("  Each exclusion is defensible on its own. The budget line really")
        L.append("  did say model spend. The incident really was unusual. Together")
        L.append(f"  they move the answer by a factor of {headline / (self.full / self.total_cost):.0f}, "
                 f"and the person quoting")
        L.append("  the top row is not lying — they stopped counting at the point the")
        L.append("  answer got good.")
        L.append("")
        L.append("  Note which line does the damage. Everything above platform")
        L.append("  maintenance still leaves a 2.4x quarter. The programme is not")
        L.append("  sunk by model spend, by the incident, or by the on-call rota —")
        L.append("  it is sunk by somebody spending two days a week keeping the")
        L.append("  reference material true, which is the one line that never")
        L.append("  appeared in any proposal.")
        L.append("")
        return "\n".join(L)


# ---------------------------------------------------------------- self-test


def self_test() -> int:
    runs = load_runs(FIX / "production.jsonl")
    oh = json.loads((FIX / "overheads.json").read_text())
    q = QBR(runs, oh)
    passed = failed = 0

    def check(name, cond):
        nonlocal passed, failed
        if cond:
            passed += 1
            print(f"  PASS  {name}")
        else:
            failed += 1
            print(f"  FAIL  {name}")

    print("\ncosts")
    check("incident model spend is under the Week 6 budget",
          q.model_incidents / q.n < 3.00)
    check("the whole invoice stays inside the approved budget",
          q.model_invoice < q.budget)
    check("interactive usage is not charged to this programme",
          q.total_cost < q.model_invoice + q.people_cost)
    check("engineer time dwarfs incident model spend",
          q.people_cost > q.model_incidents * 40)
    check("maintenance is the largest single line",
          max(q.hours, key=q.hours.get) == "platform_maintenance")

    print("\nbenefits are graded by defensibility")
    check("diagnosis saving is positive", q.diagnosis_value > 0)
    check("postmortem saving counts only the pre-existing 31%",
          q.pm_hours < q.n * oh["baseline"]["postmortem_hours"])
    check("the extra postmortems are counted as a cost", q.extra_pm_cost > 0)
    check("full benefit is reduced by that cost", q.full < q.strict + q.avoided_value)

    print("\nthe honest quarter does not pay for itself")
    check("strict net is negative", q.strict_net < 0)
    check("full net is negative too", q.full_net < 0)
    check("but the gap is not catastrophic", q.strict / q.total_cost > 0.4)

    print("\nthe forward case is what renewal actually rests on")
    f = q.forward()
    check("steady-state maintenance is half the quarter's",
          FORWARD["platform_maintenance"] < q.hours["platform_maintenance"] * 0.6)
    check("next quarter clears cost", f["net"] > 0)
    check("and it is a thin margin, not a windfall", f["ratio"] < 1.6)

    print("\nthe verdict follows the arithmetic")
    v = q.verdict()
    check("renew rather than expand", v["call"] == "RENEW, NARROWED")
    check("the loss is stated first",
          "lost" in v["reasons"][0])
    check("conditions are numeric", any("hours" in c for c in v["conditions"]))
    check("kill criteria exist before they are needed",
          len(v["kill_criteria"]) >= 3)

    print("\nthe verdict changes when the arithmetic does")
    rich = QBR(runs, json.loads(json.dumps(oh)))
    rich.strict = rich.total_cost * 1.5
    check("a profitable quarter expands", rich.verdict()["call"] == "EXPAND")
    poor = QBR(runs, json.loads(json.dumps(oh)))
    poor.full = 0.0
    check("a hopeless forward case kills", poor.verdict()["call"] == "KILL")

    print("\nthe flattering number is reachable from the same data")
    naive = q.full / q.model_incidents
    check("counting only incident model spend gives a 50x+ number", naive > 50)
    check("counting everything gives under 1x", q.full / q.total_cost < 1.0)

    print(f"\n{passed}/{passed + failed} passed")
    return 1 if failed else 0


# ---------------------------------------------------------------- cli


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--runs", type=Path, default=FIX / "production.jsonl")
    p.add_argument("--overheads", type=Path, default=FIX / "overheads.json")
    p.add_argument("--costs", action="store_true")
    p.add_argument("--benefits", action="store_true")
    p.add_argument("--verdict", action="store_true")
    p.add_argument("--launch", action="store_true",
                   help="show how the flattering number is constructed")
    p.add_argument("--json", action="store_true")
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args()

    if args.self_test:
        return self_test()

    q = QBR(load_runs(args.runs), json.loads(args.overheads.read_text()))
    if args.json:
        v = q.verdict()
        print(json.dumps({
            "cost": {"model": round(q.model_total, 2),
                     "people": round(q.people_cost, 2),
                     "total": round(q.total_cost, 2), "budget": q.budget},
            "benefit": {"strict": round(q.strict, 2), "full": round(q.full, 2)},
            "net": {"strict": round(q.strict_net, 2), "full": round(q.full_net, 2)},
            "forward": {k: round(v2, 2) for k, v2 in v["forward"].items()},
            "call": v["call"], "conditions": v["conditions"],
            "kill_criteria": v["kill_criteria"],
        }, indent=2))
        return 0

    if not (args.costs or args.benefits or args.verdict or args.launch):
        args.costs = args.benefits = args.verdict = True
    if args.launch:
        print(q.render_launch())
    if args.costs:
        print(q.render_costs())
    if args.benefits:
        print(q.render_benefits())
    if args.verdict:
        print(q.render_verdict())
    return 0


if __name__ == "__main__":
    sys.exit(main())
