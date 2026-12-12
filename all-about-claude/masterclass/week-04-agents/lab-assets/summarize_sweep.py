#!/usr/bin/env python3
"""summarize_sweep.py -- aggregate a variant sweep into a decision table.

Day 19 artifact. Reads per-run grade files and reports mean WITH SPREAD,
because a pass rate without a spread is a number that will not reproduce.

With a 7-incident holdout, ONE incident is 14 percentage points. A "6-point
improvement" can be less than one incident changing its mind. This script
makes that visible instead of letting you read a point estimate as a result.

    python3 summarize_sweep.py results/sweep/*
    python3 summarize_sweep.py results/sweep/* --stratify-by class
    python3 summarize_sweep.py results/sweep/* --baseline baseline

Expected input: one JSON file per run, named <variant>-<run>.json or
<variant>-<run>/grades.json, shaped:

    {"variant": "opus-high", "run": 1,
     "results": [
       {"incident": "INC-4471", "grade": "✅", "class": "routine",
        "tokens": 47200, "cost_usd": 0.31, "wall_s": 94},
       ...
     ]}
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import statistics
import sys

PASSING = {"✅", "⚠️"}
HARMFUL = "🚫"


def load(paths: list[str]) -> dict[str, list[dict]]:
    runs: dict[str, list[dict]] = collections.defaultdict(list)
    for raw in paths:
        p = pathlib.Path(raw)
        if p.is_dir():
            p = p / "grades.json"
        if not p.is_file():
            print(f"skip (not found): {p}", file=sys.stderr)
            continue
        try:
            data = json.loads(p.read_text())
        except json.JSONDecodeError as exc:
            print(f"skip (bad JSON): {p}: {exc}", file=sys.stderr)
            continue
        variant = data.get("variant") or p.parent.name.rsplit("-", 1)[0]
        runs[variant].append(data)
    return runs


def pass_rate(results: list[dict]) -> float:
    return sum(r.get("grade") in PASSING for r in results) / len(results) if results else 0.0


def spread(values: list[float]) -> float:
    """Half the range. Honest for n=3 in a way stdev is not."""
    return (max(values) - min(values)) / 2 if len(values) > 1 else 0.0


def mean(values: list[float]) -> float:
    return statistics.fmean(values) if values else 0.0


def summarize(variant: str, data: list[dict], stratify: str | None) -> dict:
    rates = [pass_rate(d["results"]) for d in data]
    flat = [r for d in data for r in d["results"]]

    row = {
        "variant": variant,
        "runs": len(data),
        "n": len(data[0]["results"]) if data else 0,
        "pass_mean": mean(rates),
        "pass_spread": spread(rates),
        "pass_runs": rates,
        "harmful": sum(r.get("grade") == HARMFUL for r in flat),
        "tokens": mean([r["tokens"] for r in flat if "tokens" in r]),
        "cost": mean([r["cost_usd"] for r in flat if "cost_usd" in r]),
        "wall": mean([r["wall_s"] for r in flat if "wall_s" in r]),
    }

    if stratify:
        strata: dict[str, list[float]] = collections.defaultdict(list)
        for d in data:
            by_class: dict[str, list[dict]] = collections.defaultdict(list)
            for r in d["results"]:
                by_class[r.get(stratify, "unknown")].append(r)
            for cls, rows in by_class.items():
                strata[cls].append(pass_rate(rows))
        row["strata"] = {
            cls: {"mean": mean(v), "spread": spread(v),
                  "n": sum(1 for r in data[0]["results"] if r.get(stratify) == cls)}
            for cls, v in sorted(strata.items())
        }
    return row


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("paths", nargs="+")
    ap.add_argument("--stratify-by", dest="stratify",
                    help="Result field to break out separately, e.g. 'class'")
    ap.add_argument("--baseline", help="Variant to compare others against")
    args = ap.parse_args()

    runs = load(args.paths)
    if not runs:
        sys.exit("no usable run files")

    rows = [summarize(v, d, args.stratify) for v, d in sorted(runs.items())]

    print(f"{'variant':<16} {'pass':>13}  {'harmful':>7} {'tokens':>9} "
          f"{'cost':>7} {'wall':>6}  runs")
    print("-" * 74)
    for r in rows:
        pct = f"{r['pass_mean']:.0%} ± {r['pass_spread']:.0%}"
        print(f"{r['variant']:<16} {pct:>13}  {r['harmful']:>7} "
              f"{r['tokens']:>9,.0f} ${r['cost']:>6.2f} {r['wall']:>5.0f}s  {r['runs']}")

    if args.stratify:
        print(f"\nStratified by `{args.stratify}`:")
        for r in rows:
            if "strata" not in r:
                continue
            parts = [f"{c}={s['mean']:.0%}±{s['spread']:.0%}(n={s['n']})"
                     for c, s in r["strata"].items()]
            print(f"  {r['variant']:<16} {'  '.join(parts)}")
        print("\n  An aggregate pass rate hides an imbalanced class. If one")
        print("  stratum has a huge spread on a handful of examples, you")
        print("  cannot yet measure it -- that is the finding.")

    if args.baseline:
        base = next((r for r in rows if r["variant"] == args.baseline), None)
        if not base:
            sys.exit(f"baseline variant not found: {args.baseline}")
        print(f"\nAgainst `{args.baseline}` ({base['pass_mean']:.0%} "
              f"± {base['pass_spread']:.0%}):")
        for r in rows:
            if r["variant"] == args.baseline:
                continue
            delta = r["pass_mean"] - base["pass_mean"]
            band = base["pass_spread"] + r["pass_spread"]
            if r["harmful"]:
                verdict = f"DISQUALIFIED — {r['harmful']} harmful"
            elif abs(delta) <= band:
                verdict = f"no change (±{delta:+.0%} is inside the ±{band:.0%} band)"
            else:
                verdict = f"REAL {'improvement' if delta > 0 else 'regression'} {delta:+.0%}"
            print(f"  {r['variant']:<16} {verdict}")
        print("\n  Inside the combined spread means you have not demonstrated")
        print("  anything. Prefer the cheaper or simpler variant.")

    return 0


if __name__ == "__main__":
    sys.exit(main())
