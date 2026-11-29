#!/usr/bin/env python3
"""Collapse raw log lines into templates with counts.

Turns thousands of near-identical lines into a handful of patterns an agent can
reason over. Standard library only -- no install step, no supply chain.

    cluster_logs.py raw.log
    cluster_logs.py --top 15 --samples 3 raw.log
    kubectl logs deploy/order-service --since=30m | cluster_logs.py
"""
import argparse
import re
import sys
from collections import Counter, defaultdict

# Order matters: most specific first, so a UUID is not eaten by the hex rule.
NORMALISERS = [
    (re.compile(r"\b[0-9a-fA-F]{8}-(?:[0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}\b"), "<UUID>"),
    (re.compile(r"\b\d{4}-\d{2}-\d{2}[T ]\d{2}:\d{2}:\d{2}\S*"), "<TS>"),
    (re.compile(r"\b(?:\d{1,3}\.){3}\d{1,3}(?::\d+)?\b"), "<IP>"),
    (re.compile(r"\b[0-9a-fA-F]{12,}\b"), "<HEX>"),
    (re.compile(r"\b\d+(?:\.\d+)?(ms|s|MB|GB|KB)\b"), r"<NUM>\1"),
    (re.compile(r"\b\d+\b"), "<N>"),
    (re.compile(r'"[^"]{24,}"'), '"<STR>"'),
]


def template(line: str) -> str:
    """Normalise the variable parts of a log line into placeholders."""
    for pattern, repl in NORMALISERS:
        line = pattern.sub(repl, line)
    return line.strip()


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("file", nargs="?", help="log file; omit to read stdin")
    ap.add_argument("--top", type=int, default=10, help="patterns to report (default 10)")
    ap.add_argument("--samples", type=int, default=2, help="example lines per pattern")
    ap.add_argument("--max-width", type=int, default=200, help="truncate output lines")
    args = ap.parse_args()

    src = open(args.file, errors="replace") if args.file else sys.stdin
    counts: Counter = Counter()
    examples: defaultdict = defaultdict(list)

    total = 0
    for line in src:
        if not line.strip():
            continue
        total += 1
        key = template(line)
        counts[key] += 1
        if len(examples[key]) < args.samples:
            examples[key].append(line.rstrip())

    if not total:
        print("No log lines read. Check the query window and the `logs` binding "
              "in STACK.md.", file=sys.stderr)
        return 1

    top = counts.most_common(args.top)
    covered = sum(c for _, c in top)
    w = args.max_width

    print("# Log clusters\n")
    print(f"{total:,} lines collapsed to {len(counts):,} patterns. "
          f"Top {len(top)} cover {covered / total:.0%} of volume.\n")

    for i, (tmpl, count) in enumerate(top, 1):
        print(f"## {i}. x{count:,} ({count / total:.1%})\n")
        print(f"`{tmpl[:w]}`\n")
        for ex in examples[tmpl]:
            print(f"    {ex[:w]}")
        print()

    tail = total - covered
    if tail > 0:
        print(f"_{tail:,} lines ({tail / total:.0%}) fall into "
              f"{len(counts) - len(top):,} rarer patterns. Re-run with a higher "
              f"--top if nothing above explains the symptom -- the cause is "
              f"sometimes in the tail._")
    return 0


if __name__ == "__main__":
    sys.exit(main())
