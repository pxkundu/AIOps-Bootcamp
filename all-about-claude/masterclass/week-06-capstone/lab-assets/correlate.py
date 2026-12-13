#!/usr/bin/env python3
"""
correlate.py — alert correlation with honest quality metrics.

Northwind's alert-to-incident ratio is 14:1. The capstone target is under 4:1.

The ratio alone is a dangerous metric, because the cheapest way to improve it
is to merge more aggressively — and merging two unrelated incidents together
improves the ratio while making one of them invisible. This tool therefore
reports the ratio next to the two numbers that say whether it was earned:

    buried      incidents that never got a notification of their own
    fragmented  incidents split across several notifications

Burial is the dangerous direction. A fragmented incident generates noise that
someone complains about within the hour; a buried one generates silence.

stdlib only.

    python3 correlate.py --compare
    python3 correlate.py --strategy causal --verbose
    python3 correlate.py --self-test
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_STORM = HERE / "corpus" / "alert-storm.json"

# Families that can plausibly belong to one causal cascade. Storage alerts sit
# in their own group: a disk filling up is not downstream of a latency spike,
# and treating it as such is exactly how INC-4534 disappears.
FAMILY_GROUPS = {
    "cache": "cascade",
    "saturation": "cascade",
    "availability": "cascade",
    "latency": "cascade",
    "storage": "storage",
}


# ---------------------------------------------------------------- loading


def base_service(name: str) -> str:
    """`postgresql:replica-1` and `postgresql` are the same node in the graph."""
    return name.split(":", 1)[0]


def parse_ts(s: str) -> datetime:
    return datetime.fromisoformat(s.replace("Z", "+00:00"))


class Storm:
    def __init__(self, raw: dict):
        self.alerts = sorted(raw["alerts"], key=lambda a: a["ts"])
        self.families = raw["metric_families"]
        self.true_incidents = raw["true_incidents"]
        self.adjacency = self._build_adjacency(raw["dependency_graph"])
        for a in self.alerts:
            a["_t"] = parse_ts(a["ts"])

    @staticmethod
    def _build_adjacency(graph: dict) -> dict:
        adj = defaultdict(set)
        for src, dsts in graph.items():
            for dst in dsts:
                a, b = base_service(src), base_service(dst)
                adj[a].add(b)
                adj[b].add(a)
        return adj

    def family_of(self, alert: dict) -> str:
        return self.families.get(alert["metric"], "unknown")

    def group_of(self, alert: dict) -> str:
        return FAMILY_GROUPS.get(self.family_of(alert), "unknown")

    def related(self, a: dict, b: dict) -> bool:
        """Same service, or one hop apart in the dependency graph."""
        sa, sb = base_service(a["service"]), base_service(b["service"])
        return sa == sb or sb in self.adjacency.get(sa, ())


# ---------------------------------------------------------------- strategies


class UnionFind:
    def __init__(self, items):
        self.parent = {i: i for i in items}

    def find(self, x):
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[rb] = ra

    def groups(self) -> list[list]:
        out = defaultdict(list)
        for item in self.parent:
            out[self.find(item)].append(item)
        return list(out.values())


def correlate(storm: Storm, strategy: str, window_s: int = 300) -> list[list[str]]:
    """Return clusters as lists of alert ids, ordered by first alert time."""
    alerts = storm.alerts
    index = {a["id"]: a for a in alerts}

    if strategy == "none":
        clusters = [[a["id"]] for a in alerts]

    elif strategy == "window":
        # Chain alerts whenever consecutive arrivals are within the window.
        # This is the obvious implementation and the one to be suspicious of.
        clusters, current = [], [alerts[0]["id"]]
        for prev, cur in zip(alerts, alerts[1:]):
            if (cur["_t"] - prev["_t"]).total_seconds() <= window_s:
                current.append(cur["id"])
            else:
                clusters.append(current)
                current = [cur["id"]]
        clusters.append(current)

    elif strategy == "causal":
        # Link two alerts only when all three hold: close in time, adjacent in
        # the dependency graph, and in compatible metric families.
        uf = UnionFind([a["id"] for a in alerts])
        for i, a in enumerate(alerts):
            for b in alerts[i + 1:]:
                if (b["_t"] - a["_t"]).total_seconds() > window_s:
                    break  # sorted, so nothing later can be closer
                if storm.group_of(a) != storm.group_of(b):
                    continue
                if not storm.related(a, b):
                    continue
                uf.union(a["id"], b["id"])
        clusters = uf.groups()

    else:
        raise SystemExit(f"unknown strategy: {strategy}")

    clusters.sort(key=lambda c: min(index[i]["_t"] for i in c))
    return [sorted(c) for c in clusters]


# ---------------------------------------------------------------- evaluation


class Report:
    def __init__(self, storm: Storm, clusters: list[list[str]]):
        index = {a["id"]: a for a in storm.alerts}
        self.clusters = clusters
        self.n_alerts = len(storm.alerts)
        self.n_clusters = len(clusters)

        truth = {a["id"]: a["true_incident"] for a in storm.alerts}
        self.true_incidents = sorted(set(truth.values()))
        self.n_true = len(self.true_incidents)

        # Which true incidents does each cluster contain, and which dominates?
        self.makeup = [Counter(truth[i] for i in c) for c in clusters]
        self.dominant = [m.most_common(1)[0][0] for m in self.makeup]

        # An incident is BURIED when no cluster is predominantly about it: it
        # was folded into someone else's notification and nobody was told.
        self.buried = [
            inc for inc in self.true_incidents if inc not in self.dominant
        ]

        # An incident is FRAGMENTED when it dominates more than one cluster:
        # responders get several notifications for one root cause.
        counts = Counter(self.dominant)
        self.fragmented = [i for i, n in counts.items() if n > 1]
        self.extra_notifications = sum(n - 1 for n in counts.values() if n > 1)

        self.over_merged = [i for i, m in enumerate(self.makeup) if len(m) > 1]
        self.ratio = self.n_clusters / self.n_true if self.n_true else 0.0
        self.index = index

    def passes(self, max_ratio: float) -> bool:
        return self.ratio < max_ratio and not self.buried

    def render(self, title: str, verbose: bool = False) -> str:
        L = [f"  {title}"]
        L.append(
            f"    {self.n_alerts} alerts -> {self.n_clusters} notification(s) "
            f"for {self.n_true} real incident(s)"
        )
        L.append(f"    ratio          {self.ratio:.2f}:1")
        L.append(
            f"    buried         {len(self.buried)}"
            + (f"  {', '.join(self.buried)}" if self.buried else "")
        )
        L.append(
            f"    fragmented     {len(self.fragmented)}"
            + (
                f"  {', '.join(self.fragmented)} "
                f"(+{self.extra_notifications} extra page(s))"
                if self.fragmented
                else ""
            )
        )
        if verbose:
            for i, (c, m) in enumerate(zip(self.clusters, self.makeup), 1):
                tag = "  <-- OVER-MERGED" if len(m) > 1 else ""
                mix = ", ".join(f"{k}x{v}" for k, v in m.most_common())
                L.append(f"      cluster {i}: {len(c):>2} alerts  [{mix}]{tag}")
                L.append(f"        {' '.join(c)}")
        return "\n".join(L)


# ---------------------------------------------------------------- self-test


def self_test() -> int:
    storm = Storm(json.loads(DEFAULT_STORM.read_text()))
    passed = failed = 0

    def check(name, cond):
        nonlocal passed, failed
        if cond:
            passed += 1
            print(f"  PASS  {name}")
        else:
            failed += 1
            print(f"  FAIL  {name}")

    r_none = Report(storm, correlate(storm, "none"))
    r_win = Report(storm, correlate(storm, "window"))
    r_causal = Report(storm, correlate(storm, "causal"))

    print("\nfixture")
    check("17 alerts, 2 true incidents", r_none.n_alerts == 17 and r_none.n_true == 2)

    print("\nno correlation — the status quo")
    check("17 separate notifications", r_none.n_clusters == 17)
    check("ratio 8.5:1 fails the <4:1 target", not r_none.passes(4.0))
    check("nothing is buried", not r_none.buried)
    check("both incidents fragmented", len(r_none.fragmented) == 2)

    print("\nwindow correlation — the trap")
    check("collapses to 2 notifications", r_win.n_clusters == 2)
    check("ratio is a perfect 1.00:1", abs(r_win.ratio - 1.0) < 1e-9)
    check("ratio alone would pass the target", r_win.ratio < 4.0)
    check("but INC-4534 is buried", r_win.buried == ["INC-4534"])
    check("so the gate must fail it", not r_win.passes(4.0))
    check("one cluster is over-merged", len(r_win.over_merged) == 1)

    print("\ncausal correlation — earned")
    check("3 notifications", r_causal.n_clusters == 3)
    check("ratio 1.50:1 beats the target", abs(r_causal.ratio - 1.5) < 1e-9)
    check("nothing buried", not r_causal.buried)
    check("INC-4533 fragmented by the late straggler", r_causal.fragmented == ["INC-4533"])
    check("gate passes", r_causal.passes(4.0))

    print("\nthe lesson, as an assertion")
    check(
        "window beats causal on ratio while being strictly worse",
        r_win.ratio < r_causal.ratio and r_win.buried and not r_causal.buried,
    )

    print(f"\n{passed}/{passed + failed} passed")
    return 1 if failed else 0


# ---------------------------------------------------------------- cli


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--storm", type=Path, default=DEFAULT_STORM)
    p.add_argument("--strategy", choices=["none", "window", "causal"], default="causal")
    p.add_argument("--window", type=int, default=300, help="seconds (default 300)")
    p.add_argument("--max-ratio", type=float, default=4.0)
    p.add_argument("--compare", action="store_true", help="run all three strategies")
    p.add_argument("--verbose", "-v", action="store_true")
    p.add_argument("--json", action="store_true", help="emit metrics for score.py")
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args()

    if args.self_test:
        return self_test()

    storm = Storm(json.loads(args.storm.read_text()))

    if args.json:
        r = Report(storm, correlate(storm, args.strategy, args.window))
        print(json.dumps({
            "strategy": args.strategy,
            "alerts": r.n_alerts,
            "clusters": r.n_clusters,
            "true_incidents": r.n_true,
            "ratio": round(r.ratio, 3),
            "buried": r.buried,
            "fragmented": r.fragmented,
            "passes": r.passes(args.max_ratio),
        }, indent=2))
        return 0

    strategies = ["none", "window", "causal"] if args.compare else [args.strategy]
    labels = {
        "none": "none — every alert pages someone (today)",
        "window": "window — merge anything within the window",
        "causal": "causal — time + dependency + metric family",
    }

    print(f"\nAlert storm: {args.storm.name}   window={args.window}s   target ratio <{args.max_ratio}:1\n")
    reports = {}
    for s in strategies:
        r = Report(storm, correlate(storm, s, args.window))
        reports[s] = r
        print(r.render(labels[s], verbose=args.verbose or not args.compare))
        print()

    if args.compare:
        print("  " + "-" * 62)
        print("  Read the window row carefully. It posts the best ratio in the")
        print("  table and it is the only one that hides an incident.\n")

    final = reports[strategies[-1]]
    if final.passes(args.max_ratio):
        print(f"CORRELATION GATE PASSED  ({final.ratio:.2f}:1, nothing buried)\n")
        return 0
    reason = (
        f"buried {', '.join(final.buried)}"
        if final.buried
        else f"ratio {final.ratio:.2f}:1 exceeds {args.max_ratio}:1"
    )
    print(f"CORRELATION GATE FAILED  ({reason})\n")
    return 1


if __name__ == "__main__":
    sys.exit(main())
