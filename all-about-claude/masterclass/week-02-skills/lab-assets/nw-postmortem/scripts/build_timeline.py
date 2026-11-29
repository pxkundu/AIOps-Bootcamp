#!/usr/bin/env python3
"""Merge incident evidence into one ordered timeline.

Timeline assembly is deterministic and ordering errors are the most common
defect in hand-written postmortems. Give it to a script.

Input: newline-delimited JSON, one event per line:
    {"ts": "2026-11-28T13:20:00Z", "event": "config-map apply", "source": "deploys"}

    build_timeline.py deploys.jsonl flags.jsonl --onset 2026-11-28T14:03:00Z
    cat events.jsonl | build_timeline.py --onset 2026-11-28T14:03:00Z
"""
import argparse
import json
import sys
from datetime import datetime, timezone


def parse(ts: str) -> datetime:
    dt = datetime.fromisoformat(ts.replace("Z", "+00:00"))
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*", help="jsonl files; omit to read stdin")
    ap.add_argument("--onset", help="metric onset timestamp; marks the T0 row")
    ap.add_argument("--window-before", type=int, default=120,
                    help="minutes before onset to include (default 120 -- "
                         "INC-4471's cause landed 40 min before the obvious one)")
    ap.add_argument("--window-after", type=int, default=240,
                    help="minutes after onset to include (default 240)")
    args = ap.parse_args()

    events = []
    streams = [open(f) for f in args.files] if args.files else [sys.stdin]
    for stream in streams:
        for lineno, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                print(f"skipping malformed line {lineno}", file=sys.stderr)

    if not events:
        print("No events read. Check the bindings in STACK.md and the query "
              "window.", file=sys.stderr)
        return 1

    events.sort(key=lambda e: parse(e["ts"]))

    onset = parse(args.onset) if args.onset else None
    dropped = 0
    if onset:
        lo = onset.timestamp() - args.window_before * 60
        hi = onset.timestamp() + args.window_after * 60
        kept = [e for e in events if lo <= parse(e["ts"]).timestamp() <= hi]
        dropped = len(events) - len(kept)
        events = kept

    print("| Time (UTC) | Delta to onset | Event | Source |")
    print("|---|---|---|---|")
    for e in events:
        t = parse(e["ts"])
        delta = ""
        if onset:
            mins = (t - onset).total_seconds() / 60
            delta = "**T0**" if abs(mins) < 0.5 else f"{mins:+.0f} min"
        print(f"| {t:%Y-%m-%d %H:%M:%S} | {delta} | {e['event']} | {e.get('source', '')} |")

    if onset:
        print(f"\n_Window: {args.window_before} min before to "
              f"{args.window_after} min after onset ({dropped} events outside). "
              f"Widen it if nothing here explains the symptom -- the cause is "
              f"often older than the most recent change._")
    return 0


if __name__ == "__main__":
    sys.exit(main())
