#!/usr/bin/env python3
"""
drift.py — detecting decay when you have no labels.

Day 27 sealed a corpus so that a score could not be awarded by the person
being scored. That seal is also the problem this file exists to solve:

    A sealed set measures a world that stopped existing on the day you
    sealed it.

Run it weekly for a quarter and it reports the same number every week, with
complete confidence, while production moves underneath it. Northwind shipped
a sixth service in week 6; the sealed set has never heard of it and never
will, so its accuracy stays at 0.80 through a failure that put the wrong team
on a vendor bridge.

In production you have no labels — nobody tells you the diagnosis was wrong,
and the incidents you get wrong are precisely the ones nobody corrects. So
you watch proxies that move when accuracy moves:

    override rate        a human disagreed and said so
    evidence resolution  the citations still point at something real
    time to first action  how long the human took to believe it
    escalation rate      how often the diagnosis failed to settle the question

and you replay canaries: known incidents with known answers, run against the
live system every week, which is the only labelled signal you get for free.

stdlib only.

    python3 drift.py --report
    python3 drift.py --proxies
    python3 drift.py --canaries
    python3 drift.py --baseline 1-4 --json
    python3 drift.py --self-test
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIX = HERE / "fixtures"

# A proxy is worth watching only if you can say, in advance, which direction
# counts as bad and how much movement is noise. Both columns are judgement
# calls you should expect to defend; they are not derived from anything.
PROXIES = {
    "override_rate": {
        "label": "override rate",
        "worse": "up",
        "tolerance": 0.05,
        "fmt": "{:.1%}",
        "means": "a human read the diagnosis and disagreed",
    },
    "evidence_resolution": {
        "label": "evidence resolution",
        "worse": "down",
        "tolerance": 0.04,
        "fmt": "{:.1%}",
        "means": "citations still resolve to something real",
    },
    "time_to_action": {
        "label": "time to first action",
        "worse": "up",
        "tolerance": 0.25,
        "fmt": "{:.1f} min",
        "means": "how long before the human acted on it",
    },
    "escalation_rate": {
        "label": "escalation rate",
        "worse": "up",
        "tolerance": 0.06,
        "fmt": "{:.1%}",
        "means": "the diagnosis did not settle the question",
    },
}


def load_runs(path: Path) -> list[dict]:
    rows = []
    for n, line in enumerate(path.read_text().splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as e:
            raise SystemExit(f"{path}:{n}: malformed JSON — {e}")
    return rows


def weekly(runs: list[dict]) -> dict[int, dict]:
    """Collapse runs into the four proxies, per week."""
    out: dict[int, dict] = {}
    weeks = sorted({r["week"] for r in runs})
    for w in weeks:
        rs = [r for r in runs if r["week"] == w]
        links = sum(r["evidence_links"] for r in rs)
        resolved = sum(r["evidence_resolved"] for r in rs)
        out[w] = {
            "n": len(rs),
            "override_rate": sum(bool(r["human_override"]) for r in rs) / len(rs),
            "evidence_resolution": (resolved / links) if links else 1.0,
            "time_to_action": sum(r["time_to_action_min"] for r in rs) / len(rs),
            "escalation_rate": sum(bool(r.get("escalated")) for r in rs) / len(rs),
        }
    return out


def mean_over(stats: dict[int, dict], weeks: list[int], key: str) -> float:
    vals = [stats[w][key] for w in weeks if w in stats]
    return sum(vals) / len(vals) if vals else 0.0


class Drift:
    """Compare a recent window against a baseline window, proxy by proxy."""

    def __init__(self, runs: list[dict], baseline: list[int], recent: list[int]):
        self.stats = weekly(runs)
        self.baseline_weeks = baseline
        self.recent_weeks = recent
        self.findings: list[dict] = []
        for key, cfg in PROXIES.items():
            b = mean_over(self.stats, baseline, key)
            r = mean_over(self.stats, recent, key)
            delta = r - b
            # Relative tolerance for a duration, absolute for a rate.
            if cfg["fmt"].endswith("min"):
                moved = abs(delta) > b * cfg["tolerance"]
            else:
                moved = abs(delta) > cfg["tolerance"]
            worse = (delta > 0) if cfg["worse"] == "up" else (delta < 0)
            self.findings.append({
                "proxy": key, "label": cfg["label"], "baseline": b, "recent": r,
                "delta": delta, "drifted": moved, "worse": moved and worse,
                "fmt": cfg["fmt"], "means": cfg["means"],
            })

    @property
    def alarming(self) -> list[dict]:
        return [f for f in self.findings if f["worse"]]

    def render(self) -> str:
        bw, rw = self.baseline_weeks, self.recent_weeks
        L = [f"\nDrift — weeks {rw[0]}-{rw[-1]} against baseline weeks {bw[0]}-{bw[-1]}\n"]
        L.append(f"  {'proxy':<22}{'baseline':>12}{'recent':>12}{'':>4}")
        L.append(f"  {'-' * 50}")
        for f in self.findings:
            fmt = f["fmt"].format
            flag = "  DRIFT" if f["worse"] else ("  (better)" if f["drifted"] else "")
            L.append(f"  {f['label']:<22}{fmt(f['baseline']):>12}{fmt(f['recent']):>12}{flag}")
        L.append("")
        for f in self.alarming:
            L.append(f"  [DRIFT] {f['label']} — {f['means']}")
        if not self.alarming:
            L.append("  No proxy moved beyond tolerance.")
        L.append("")
        return "\n".join(L)


class Canaries:
    """Known incidents with known answers, replayed against the live system.

    The only labelled signal available without waiting for someone to notice.
    """

    def __init__(self, evalfile: dict):
        self.names = evalfile["canaries"]
        self.weeks = evalfile["weeks"]

    def first_failure(self) -> tuple[int | None, list[str]]:
        for w in self.weeks:
            if w["canaries_failed"]:
                return w["week"], w["canaries_failed"]
        return None, []

    def sealed_is_flat(self) -> bool:
        vals = {w["sealed_set_accuracy"] for w in self.weeks}
        return len(vals) == 1

    def render(self) -> str:
        L = ["\nSealed set vs canaries, week by week\n"]
        L.append(f"  {'wk':>3}{'sealed set':>13}{'canaries':>11}   failing")
        L.append(f"  {'-' * 56}")
        for w in self.weeks:
            fails = ",".join(w["canaries_failed"]) or "-"
            L.append(f"  {w['week']:>3}{w['sealed_set_accuracy']:>13.2f}"
                     f"{w['canaries_run'] - len(w['canaries_failed']):>8}/8   {fails}")
        L.append("")
        if self.sealed_is_flat():
            L.append("  The sealed set reported the same number every week of the quarter.")
            L.append("  That is not stability. It is a frozen corpus describing a frozen world.")
        wk, which = self.first_failure()
        if wk:
            L.append("")
            L.append(f"  First canary failure: week {wk} ({', '.join(which)})")
            for c in which:
                L.append(f"    {c}: {self.names[c]}")
        L.append("")
        return "\n".join(L)


def unseen_entities(runs: list[dict], baseline: list[int]) -> dict[str, int]:
    """Services that appear in production but not in the baseline window.

    A new entity is the cheapest drift signal there is, and the one that
    explains the most failures: the agent cannot reason about a service it
    has never been told exists.
    """
    known = {r["causal_service"] for r in runs if r["week"] in baseline}
    out: dict[str, int] = {}
    for r in runs:
        s = r["causal_service"]
        if s not in known:
            out[s] = out.get(s, 0) + 1
    return out


# ---------------------------------------------------------------- self-test


def self_test() -> int:
    runs = load_runs(FIX / "production.jsonl")
    ev = json.loads((FIX / "weekly-eval.json").read_text())
    passed = failed = 0

    def check(name, cond):
        nonlocal passed, failed
        if cond:
            passed += 1
            print(f"  PASS  {name}")
        else:
            failed += 1
            print(f"  FAIL  {name}")

    print("\nthe sealed set cannot see the drift")
    c = Canaries(ev)
    check("sealed-set accuracy is identical every week", c.sealed_is_flat())
    wk, which = c.first_failure()
    check("canaries fail before the public failure in week 7", wk == 6)
    check("the first failing canary is the search path", which == ["c7"])

    print("\nproxies move when the sealed set does not")
    d = Drift(runs, [1, 2, 3, 4], [6, 7, 8])
    check("drift is detected", bool(d.alarming))
    check("override rate is flagged",
          any(f["proxy"] == "override_rate" for f in d.alarming))
    ov = [f for f in d.findings if f["proxy"] == "override_rate"][0]
    check("override rate roughly doubles", ov["recent"] > ov["baseline"] * 1.8)

    print("\na quiet quarter must not raise an alarm")
    quiet = Drift(runs, [1, 2], [3, 4])
    check("no drift between two early windows", not quiet.alarming)

    print("\nindependent drift signals have independent timing")
    late = Drift(runs, [1, 2, 3, 4], [9, 10, 11])
    check("evidence resolution degrades later, not in week 6",
          any(f["proxy"] == "evidence_resolution" for f in late.alarming))
    early = Drift(runs, [1, 2, 3, 4], [6, 7])
    check("evidence resolution is still clean in weeks 6-7",
          not any(f["proxy"] == "evidence_resolution" for f in early.alarming))

    print("\na service nobody told the agent about")
    unseen = unseen_entities(runs, [1, 2, 3, 4])
    check("search-service is detected as unseen", "search-service" in unseen)
    check("it accounts for a material share of runs", unseen["search-service"] >= 10)

    print("\ndirection matters: improvement is not drift")
    recov = Drift(runs, [8], [13])
    ovr = [f for f in recov.findings if f["proxy"] == "override_rate"][0]
    check("falling override rate is not flagged as worse", not ovr["worse"])
    check("but it is still reported as movement", ovr["drifted"])

    print(f"\n{passed}/{passed + failed} passed")
    return 1 if failed else 0


# ---------------------------------------------------------------- cli


def parse_weeks(s: str) -> list[int]:
    if "-" in s:
        a, b = s.split("-", 1)
        return list(range(int(a), int(b) + 1))
    return [int(x) for x in s.split(",")]


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--runs", type=Path, default=FIX / "production.jsonl")
    p.add_argument("--eval", type=Path, default=FIX / "weekly-eval.json")
    p.add_argument("--baseline", default="1-4", help="baseline weeks, e.g. 1-4")
    p.add_argument("--recent", default="6-8", help="recent weeks, e.g. 11-13")
    p.add_argument("--report", action="store_true")
    p.add_argument("--proxies", action="store_true")
    p.add_argument("--canaries", action="store_true")
    p.add_argument("--json", action="store_true")
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args()

    if args.self_test:
        return self_test()

    runs = load_runs(args.runs)
    ev = json.loads(args.eval.read_text())
    base, recent = parse_weeks(args.baseline), parse_weeks(args.recent)
    drift = Drift(runs, base, recent)
    canaries = Canaries(ev)

    if args.json:
        print(json.dumps({
            "baseline_weeks": base, "recent_weeks": recent,
            "findings": [{k: v for k, v in f.items() if k not in ("fmt", "means")}
                         for f in drift.findings],
            "drifted": [f["proxy"] for f in drift.alarming],
            "sealed_set_flat": canaries.sealed_is_flat(),
            "first_canary_failure": canaries.first_failure()[0],
            "unseen_services": unseen_entities(runs, base),
        }, indent=2))
        return 1 if drift.alarming else 0

    if not (args.report or args.proxies or args.canaries):
        args.report = True

    if args.report or args.proxies:
        print(drift.render())
    if args.report or args.canaries:
        print(canaries.render())
    if args.report:
        unseen = unseen_entities(runs, base)
        if unseen:
            print("Entities absent from the baseline window\n")
            for s, n in sorted(unseen.items(), key=lambda kv: -kv[1]):
                print(f"  {s:<24}{n:>4} incidents")
            print("\n  The agent has no reference material, no dependency edge and no")
            print("  corpus entry for these. Every diagnosis involving them is a guess.\n")
    return 1 if drift.alarming else 0


if __name__ == "__main__":
    sys.exit(main())
