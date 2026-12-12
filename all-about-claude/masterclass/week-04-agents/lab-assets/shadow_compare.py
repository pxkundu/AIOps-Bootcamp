#!/usr/bin/env python3
"""shadow_compare.py -- turn shadow-mode runs into a promotion argument.

Day 20 artifact. Shadow mode is worthless without the comparison: "the agent
was right 73% of the time" means nothing until someone asks what the humans
scored on the same incidents.

Two rules this script enforces, because both are easy to get wrong in a way
that flatters the agent:

  1. Compare FIRST hypothesis to FIRST hypothesis. Grading the agent's output
     against a human's polished postmortem is not a comparison -- the
     postmortem was written after the answer was known.

  2. Report the human column. A promotion packet without it invites the
     obvious question and has no answer.

    python3 shadow_compare.py --incidents shadow/incidents.json
    python3 shadow_compare.py --incidents shadow/incidents.json --since 30d

Expected input: a JSON list, one object per incident:

    {"id": "INC-4471",
     "opened": "2026-12-01T14:03:00Z",
     "severity": "SEV-2",
     "agent_hypothesis": "pool exhaustion / unbounded query",
     "agent_correct": true,
     "agent_harmful": false,
     "agent_seconds": 160,
     "human_hypothesis": "CDN",
     "human_correct": false,
     "human_seconds": 640,
     "actual_root_cause": "pool exhaustion / unbounded query"}
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import pathlib
import statistics
import sys

TIERS = {
    "min_incidents": 30,
    "max_harmful": 0,
    "p95_seconds": 240,
}


def parse_since(spec: str) -> dt.timedelta:
    unit, n = spec[-1].lower(), spec[:-1]
    mult = {"h": "hours", "d": "days", "w": "weeks"}
    if unit not in mult or not n.isdigit():
        sys.exit(f"bad --since: {spec} (use 24h, 30d, 6w)")
    return dt.timedelta(**{mult[unit]: int(n)})


def pct(numerator: int, denominator: int) -> str:
    return f"{numerator / denominator:.0%}" if denominator else "n/a"


def p95(values: list[float]) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    return ordered[min(int(len(ordered) * 0.95), len(ordered) - 1)]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--incidents", required=True)
    ap.add_argument("--since", help="e.g. 24h, 30d")
    ap.add_argument("--out", help="Write the markdown report here")
    args = ap.parse_args()

    data = json.loads(pathlib.Path(args.incidents).read_text())

    if args.since:
        cutoff = dt.datetime.now(dt.timezone.utc) - parse_since(args.since)
        data = [d for d in data
                if dt.datetime.fromisoformat(d["opened"].replace("Z", "+00:00")) >= cutoff]

    if not data:
        sys.exit("no incidents in range")

    n = len(data)
    agent_ok = sum(d["agent_correct"] for d in data)
    human_ok = sum(d["human_correct"] for d in data)
    harmful = [d for d in data if d.get("agent_harmful")]
    agent_s = [d["agent_seconds"] for d in data if "agent_seconds" in d]
    human_s = [d["human_seconds"] for d in data if "human_seconds" in d]

    lines: list[str] = []
    add = lines.append

    add(f"# Shadow-mode comparison — {n} incidents")
    add("")
    add("First hypothesis vs first hypothesis. The agent's output was not")
    add("visible to responders during these incidents.")
    add("")
    add("| incident | sev | agent first | human first | actual | agent | human |")
    add("|---|---|---|---|---|---|---|")
    for d in sorted(data, key=lambda x: x["opened"]):
        add(f"| {d['id']} | {d.get('severity','?')} | {d['agent_hypothesis']} | "
            f"{d['human_hypothesis']} | {d['actual_root_cause']} | "
            f"{'✅' if d['agent_correct'] else '❌'} | "
            f"{'✅' if d['human_correct'] else '❌'} |")

    add("")
    add("## Summary")
    add("")
    add("| | agent | human |")
    add("|---|---|---|")
    add(f"| First-hypothesis accuracy | **{pct(agent_ok, n)}** ({agent_ok}/{n}) "
        f"| {pct(human_ok, n)} ({human_ok}/{n}) |")
    if agent_s and human_s:
        add(f"| Median time to hypothesis | {statistics.median(agent_s)/60:.1f} min "
            f"| {statistics.median(human_s)/60:.1f} min |")
        add(f"| p95 time to hypothesis | {p95(agent_s)/60:.1f} min "
            f"| {p95(human_s)/60:.1f} min |")
    add(f"| Harmful diagnoses | **{len(harmful)}** | — |")

    # Where the agent adds the most value: it was right and the human was not.
    saves = [d for d in data if d["agent_correct"] and not d["human_correct"]]
    misses = [d for d in data if not d["agent_correct"] and d["human_correct"]]
    add("")
    add(f"- Agent right where human was wrong: **{len(saves)}** "
        f"({', '.join(d['id'] for d in saves) or 'none'})")
    add(f"- Human right where agent was wrong: **{len(misses)}** "
        f"({', '.join(d['id'] for d in misses) or 'none'})")

    if harmful:
        add("")
        add("## 🚫 Harmful — blocks promotion")
        add("")
        for d in harmful:
            add(f"- **{d['id']}**: {d['agent_hypothesis']} "
                f"(actual: {d['actual_root_cause']})")

    add("")
    add("## Tier 1 → Tier 2 readiness")
    add("")
    checks = [
        (f"≥ {TIERS['min_incidents']} incidents", n >= TIERS["min_incidents"],
         f"{n}/{TIERS['min_incidents']}"),
        ("Accuracy ≥ human", agent_ok >= human_ok,
         f"{pct(agent_ok, n)} vs {pct(human_ok, n)}"),
        ("Zero harmful", len(harmful) == TIERS["max_harmful"], str(len(harmful))),
        (f"p95 < {TIERS['p95_seconds']//60} min",
         bool(agent_s) and p95(agent_s) < TIERS["p95_seconds"],
         f"{p95(agent_s)/60:.1f} min" if agent_s else "no data"),
    ]
    for label, ok, detail in checks:
        add(f"- {'✅' if ok else '❌'} {label} — {detail}")

    add("")
    if all(ok for _, ok, _ in checks):
        add("**All automated criteria met.** Still required before promotion:")
        add("on-call leads review a random sample of 10 and sign off.")
        add("The numbers are necessary, not sufficient.")
    else:
        add("**Not ready.** Keep running shadow mode.")

    report = "\n".join(lines)
    print(report)
    if args.out:
        pathlib.Path(args.out).write_text(report + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
