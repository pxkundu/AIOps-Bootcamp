#!/usr/bin/env python3
"""
adoption.py — installed is not used, and used is not trusted.

The number that reaches the VP's slide is 94%. That is the share of 180
engineers with the plugin installed, and it is true, and it is the least
informative true number available. Installation happened because Week 3 made
it a one-command install and someone put it in the onboarding checklist.

Three other numbers describe the same quarter:

    94%   installed            a decision someone made once
    40%   active in a week     a decision they make every week
    88%   of invocations accepted   a decision they make every time

Each stage loses more than half the previous one, and the losses have
different causes and different fixes. Only the third has anything to do with
whether the agent is any good.

Two things this file is built to surface, because an average hides both:

  The trust curve is asymmetric. Weekly active peaked at 53% in week 5,
  fell to 26% the week after INC-5082, and finished the quarter at 40% —
  recovering most of the drop and none of the peak. Trust falls faster than
  it returns, and it does not return all the way. That asymmetry is the real
  cost of the week-7 failure, and it does not appear in the incident's blast
  radius because it is not an incident.

  One team left entirely. The platform team went from 8 weekly-active
  engineers to zero and stayed there. In the quarter-wide average they are
  a rounding error. They are also the team that filed the compliance
  incident, which makes them the most informed users in the company.

stdlib only.

    python3 adoption.py --funnel
    python3 adoption.py --curve
    python3 adoption.py --teams
    python3 adoption.py --self-test
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIX = HERE / "fixtures"

HEADCOUNT = 180
INCIDENT_WEEK = 7          # INC-5082
PRE = [5, 6, 7]
POST = [11, 12, 13]


def load_usage(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]


def by_week(rows: list[dict]) -> dict[int, dict]:
    out: dict[int, dict] = {}
    for w in sorted({r["week"] for r in rows}):
        rs = [r for r in rows if r["week"] == w]
        inv = sum(r["invocations"] for r in rs)
        out[w] = {
            "installed": sum(r["installed"] for r in rs),
            "active": sum(r["active"] for r in rs),
            "invocations": inv,
            "accepted": sum(r["accepted"] for r in rs),
            "acceptance": (sum(r["accepted"] for r in rs) / inv) if inv else 0.0,
            "active_rate": sum(r["active"] for r in rs) / HEADCOUNT,
        }
    return out


class Adoption:
    def __init__(self, rows: list[dict]):
        self.rows = rows
        self.weeks = by_week(rows)
        self.last = max(self.weeks)
        self.peak_week = max(self.weeks, key=lambda w: self.weeks[w]["active"])
        self.trough_week = min(
            (w for w in self.weeks if w > self.peak_week),
            key=lambda w: self.weeks[w]["active"], default=self.last)
        self.peak = self.weeks[self.peak_week]["active"]
        self.trough = self.weeks[self.trough_week]["active"]
        self.final = self.weeks[self.last]["active"]

    # -- the funnel -------------------------------------------------------

    def funnel(self) -> list[dict]:
        w = self.weeks[self.last]
        return [
            {"stage": "engineers", "n": HEADCOUNT,
             "note": "the denominator the budget is set against"},
            {"stage": "installed", "n": w["installed"],
             "note": "a decision made once, usually by onboarding"},
            {"stage": "active this week", "n": w["active"],
             "note": "a decision made every week"},
            {"stage": "invocations accepted", "n": w["accepted"],
             "of": w["invocations"],
             "note": "a decision made every time — the only one about quality"},
        ]

    # -- the curve --------------------------------------------------------

    @property
    def recovery_gap(self) -> int:
        """Weekly-active engineers never recovered. This is that number."""
        return self.peak - self.final

    @property
    def recovered_share(self) -> float:
        """How much of the drop came back."""
        drop = self.peak - self.trough
        return (self.final - self.trough) / drop if drop else 1.0

    # -- cohorts ----------------------------------------------------------

    def teams(self) -> list[dict]:
        out = []
        for team in sorted({r["team"] for r in self.rows}):
            rs = [r for r in self.rows if r["team"] == team]
            size = rs[0]["team_size"]
            pre = sum(r["active"] for r in rs if r["week"] in PRE) / len(PRE)
            post = sum(r["active"] for r in rs if r["week"] in POST) / len(POST)
            peak = max(r["active"] for r in rs)
            out.append({
                "team": team, "size": size, "pre": pre, "post": post,
                "peak_rate": peak / size,
                "post_rate": post / size,
                "retained": (post / pre) if pre else 0.0,
            })
        return sorted(out, key=lambda t: t["post_rate"], reverse=True)

    def walkouts(self, threshold: float = 0.25) -> list[dict]:
        """Teams that were using it and stopped. A reversible decision, and
        the one worth a conversation."""
        return [t for t in self.teams()
                if t["pre"] >= 2 and t["retained"] < threshold]

    def never_adopted(self, threshold: float = 0.25) -> list[dict]:
        """Teams that never got going. Often not a problem to be fixed: the
        PCI boundary makes payments and security structurally cautious, and
        a mandate converts a considered position into a compliance risk."""
        return [t for t in self.teams()
                if t["peak_rate"] < threshold and t not in self.walkouts()]

    # -- rendering --------------------------------------------------------

    def render_funnel(self) -> str:
        L = [f"\nAdoption funnel — week {self.last}\n"]
        prev = None
        for s in self.funnel():
            n, denom = s["n"], s.get("of", HEADCOUNT)
            drop = f"{n / prev - 1:+.0%}" if prev else ""
            L.append(f"  {s['stage']:<22}{n:>6}  {n / denom:>6.0%}   {drop:>6}")
            L.append(f"  {'':<22}{s['note']}")
            L.append("")
            prev = n
        L.append("  The first number is the one that gets reported and the last is the")
        L.append("  one the ROI claim rests on. They differ by a factor of four.")
        L.append("")
        return "\n".join(L)

    def render_curve(self) -> str:
        L = ["\nWeekly active engineers\n"]
        width = 44
        top = max(w["active"] for w in self.weeks.values())
        for w in sorted(self.weeks):
            a = self.weeks[w]["active"]
            bar = "#" * round(a / top * width)
            mark = ""
            if w == INCIDENT_WEEK:
                mark = "  <- INC-5082"
            elif w == self.peak_week:
                mark = "  <- peak"
            elif w == self.trough_week:
                mark = "  <- trough"
            L.append(f"  w{w:<3}{a:>4} {self.weeks[w]['active_rate']:>5.0%}  "
                     f"{bar}{mark}")
        L.append("")
        L.append(f"  peak      week {self.peak_week}: {self.peak} engineers "
                 f"({self.peak / HEADCOUNT:.0%})")
        L.append(f"  trough    week {self.trough_week}: {self.trough} engineers "
                 f"({self.trough / HEADCOUNT:.0%}) — the week after the failure")
        L.append(f"  recovered week {self.last}: {self.final} engineers "
                 f"({self.final / HEADCOUNT:.0%})")
        L.append("")
        L.append(f"  {self.recovered_share:.0%} of the drop came back. The peak did not: "
                 f"{self.recovery_gap} engineers")
        L.append("  who were using it weekly before week 7 were not using it weekly at")
        L.append("  the end of the quarter, and nothing in the incident record counts")
        L.append("  them. Six weeks of recovery bought back half of a one-week fall.")
        L.append("")
        return "\n".join(L)

    def render_teams(self) -> str:
        ts = self.teams()
        avg = self.final / HEADCOUNT
        L = ["\nBy team\n"]
        L.append(f"  {'team':<12}{'size':>5}{'peak':>8}{'now':>8}{'retained':>11}")
        L.append(f"  {'-' * 50}")
        for t in ts:
            L.append(f"  {t['team']:<12}{t['size']:>5}{t['peak_rate']:>8.0%}"
                     f"{t['post_rate']:>8.0%}{t['retained']:>11.0%}")
        L.append("")
        L.append(f"  Company mean {avg:.0%}; range {ts[-1]['post_rate']:.0%} to "
                 f"{ts[0]['post_rate']:.0%}. Half the teams sit")
        L.append("  within five points of the mean and tell you nothing. Everything")
        L.append("  worth acting on is in the two tails.")
        L.append("")
        wo = self.walkouts()
        if wo:
            L.append("  Walked out — used it, then stopped:")
            for t in wo:
                L.append(f"    {t['team']:<12} {t['pre']:.0f} -> {t['post']:.0f} "
                         f"weekly-active engineers")
            L.append("")
            L.append("    This is a decision, not a drop-off, and decisions can be")
            L.append("    asked about. The platform team filed SEC-2291 after INC-5082;")
            L.append("    they are the best-informed users in the company and they are")
            L.append("    the ones who left. Interview them before changing anything.")
            L.append("")
        na = self.never_adopted()
        if na:
            L.append("  Never adopted:")
            for t in na:
                L.append(f"    {t['team']:<12} peaked at {t['peak_rate']:.0%}")
            L.append("")
            L.append("    Not automatically a problem. Security and payments sit on the")
            L.append("    PCI boundary from Day 4, where the cost of being wrong is not")
            L.append("    symmetric with the benefit of being fast. A usage mandate here")
            L.append("    converts a considered position into a compliance exposure, and")
            L.append("    buys a number rather than a user.")
            L.append("")
        return "\n".join(L)


# ---------------------------------------------------------------- self-test


def self_test() -> int:
    rows = load_usage(FIX / "usage.jsonl")
    a = Adoption(rows)
    passed = failed = 0

    def check(name, cond):
        nonlocal passed, failed
        if cond:
            passed += 1
            print(f"  PASS  {name}")
        else:
            failed += 1
            print(f"  FAIL  {name}")

    print("\nthe funnel loses more than half at every stage")
    f = {s["stage"]: s for s in a.funnel()}
    check("nearly everyone installed it",
          f["installed"]["n"] / HEADCOUNT > 0.90)
    check("fewer than half use it in a given week",
          f["active this week"]["n"] / HEADCOUNT < 0.50)
    check("the gap between installed and active is large",
          f["installed"]["n"] > f["active this week"]["n"] * 2)

    print("\nthe trust curve is asymmetric")
    check("the peak precedes the incident", a.peak_week < INCIDENT_WEEK + 1)
    check("the trough is the week after the incident",
          a.trough_week == INCIDENT_WEEK + 1)
    check("usage roughly halved in one week", a.trough < a.peak * 0.6)
    check("about half the drop came back", 0.4 < a.recovered_share < 0.7)
    check("the peak did not", a.final < a.peak)
    check("the unrecovered gap is material", a.recovery_gap >= 15)

    print("\nthe average hides a walkout")
    wo = {t["team"] for t in a.walkouts()}
    check("the platform team is detected as a walkout", "platform" in wo)
    plat = [t for t in a.teams() if t["team"] == "platform"][0]
    check("they went to zero", plat["post"] == 0)
    check("they were heavy users beforehand", plat["pre"] >= 5)
    check("only one team walked out", len(wo) == 1)

    print("\nstructural caution is not the same as a walkout")
    na = {t["team"] for t in a.never_adopted()}
    check("security never adopted", "security" in na)
    check("security is not counted as a walkout", "security" not in wo)
    check("the two categories do not overlap", not (na & wo))

    print("\nthe mean is real and uninformative")
    ts = a.teams()
    avg = a.final / HEADCOUNT
    spread = ts[0]["post_rate"] - ts[-1]["post_rate"]
    check("the range spans more than half the workforce", spread > 0.50)
    check("the mean sits inside a crowded middle",
          sum(abs(t["post_rate"] - avg) < 0.05 for t in ts) >= 5)
    check("and the tails are where the decisions are",
          ts[0]["team"] == "sre" and ts[-1]["team"] == "platform")

    print(f"\n{passed}/{passed + failed} passed")
    return 1 if failed else 0


# ---------------------------------------------------------------- cli


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--usage", type=Path, default=FIX / "usage.jsonl")
    p.add_argument("--funnel", action="store_true")
    p.add_argument("--curve", action="store_true")
    p.add_argument("--teams", action="store_true")
    p.add_argument("--json", action="store_true")
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args()

    if args.self_test:
        return self_test()

    a = Adoption(load_usage(args.usage))
    if args.json:
        print(json.dumps({
            "funnel": a.funnel(),
            "peak_week": a.peak_week, "trough_week": a.trough_week,
            "peak": a.peak, "trough": a.trough, "final": a.final,
            "recovery_gap": a.recovery_gap,
            "recovered_share": round(a.recovered_share, 3),
            "walkouts": [t["team"] for t in a.walkouts()],
            "never_adopted": [t["team"] for t in a.never_adopted()],
            "teams": a.teams(),
        }, indent=2))
        return 0

    if not (args.funnel or args.curve or args.teams):
        args.funnel = args.curve = args.teams = True
    if args.funnel:
        print(a.render_funnel())
    if args.curve:
        print(a.render_curve())
    if args.teams:
        print(a.render_teams())
    return 0


if __name__ == "__main__":
    sys.exit(main())
