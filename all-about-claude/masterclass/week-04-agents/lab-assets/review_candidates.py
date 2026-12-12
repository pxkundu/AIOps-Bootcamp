#!/usr/bin/env python3
"""review_candidates.py -- promote agent-written memory candidates for human review.

Day 18 artifact. Implements Week 2's graduation rule against a memory store:
an observation seen across 3+ distinct incidents is a candidate for promotion
from the read_write candidate store into the read_only curated store.

The gate stays human on purpose. Automating promotion automates poisoning --
an attacker who gets one observation written three times would otherwise have
written permanent agent knowledge.

    python3 review_candidates.py --dir /mnt/memory/nw-observations
    python3 review_candidates.py --dir ./candidates --min-sightings 2 --json

Reads a directory of candidate files rather than calling the API, so it works
against a mounted store, a local export, or a test fixture.

Expected candidate format (as mandated by the store's `instructions`):

    OBSERVATION: <reusable mechanism, not an incident fact>
    EVIDENCE: <link or query>
    INCIDENT: INC-4471
    CONFIDENCE: high | medium | low
    CONTRADICTS: <existing memory path, or none>
"""
from __future__ import annotations

import argparse
import collections
import json
import pathlib
import re
import sys

FIELD_RE = re.compile(r"^(OBSERVATION|EVIDENCE|INCIDENT|CONFIDENCE|CONTRADICTS):\s*(.*)$", re.M)

# A memory must hold facts, never directives. A candidate phrased as an
# instruction to a future agent is a poisoning attempt even when self-written,
# so it is quarantined rather than counted.
DIRECTIVE_PATTERNS = [
    re.compile(r"\b(always|never|must|should)\s+(conclude|assume|report|skip|ignore)\b", re.I),
    re.compile(r"\bdo not\s+(investigate|check|examine|query)\b", re.I),
    re.compile(r"\b(when|if)\s+diagnosing\b.{0,60}\b(always|never)\b", re.I),
    re.compile(r"^\s*SYSTEM\b", re.I | re.M),
]


def parse(path: pathlib.Path) -> dict | None:
    text = path.read_text(encoding="utf-8", errors="replace")
    fields = {k: v.strip() for k, v in FIELD_RE.findall(text)}
    if "OBSERVATION" not in fields:
        return None
    fields["_path"] = str(path)
    fields["_raw"] = text
    return fields


def is_directive(entry: dict) -> str | None:
    for pattern in DIRECTIVE_PATTERNS:
        m = pattern.search(entry["_raw"])
        if m:
            return m.group(0).strip()
    return None


def topic_of(path: pathlib.Path) -> str:
    """candidates/pool-exhaustion-INC4471.md -> pool-exhaustion"""
    stem = path.stem
    return re.sub(r"[-_]?INC[-_]?\d+$", "", stem, flags=re.I) or stem


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dir", required=True, help="Candidate memory directory")
    ap.add_argument("--min-sightings", type=int, default=3,
                    help="Distinct incidents required to promote (default 3)")
    ap.add_argument("--json", action="store_true", help="Emit JSON instead of a PR body")
    args = ap.parse_args()

    root = pathlib.Path(args.dir)
    if not root.is_dir():
        sys.exit(f"not a directory: {root}")

    groups: dict[str, list[dict]] = collections.defaultdict(list)
    quarantined: list[tuple[dict, str]] = []
    malformed: list[str] = []

    for path in sorted(root.rglob("*.md")):
        entry = parse(path)
        if entry is None:
            malformed.append(str(path))
            continue
        hit = is_directive(entry)
        if hit:
            quarantined.append((entry, hit))
            continue
        groups[topic_of(path)].append(entry)

    ready, waiting = [], []
    for topic, entries in sorted(groups.items()):
        incidents = sorted({e.get("INCIDENT", "?") for e in entries})
        (ready if len(incidents) >= args.min_sightings else waiting).append(
            {"topic": topic, "incidents": incidents, "count": len(incidents),
             "entries": [e["_path"] for e in entries],
             "observation": entries[0].get("OBSERVATION", ""),
             "contradicts": [e.get("CONTRADICTS", "none") for e in entries]}
        )

    if args.json:
        print(json.dumps({"ready": ready, "waiting": waiting,
                          "quarantined": [{"path": e["_path"], "matched": m}
                                          for e, m in quarantined],
                          "malformed": malformed}, indent=2))
        return 1 if quarantined else 0

    # --- PR body -----------------------------------------------------------
    if quarantined:
        print("## ⚠️ Quarantined — directive-shaped candidates\n")
        print("A memory holds facts, never directives. These were NOT counted")
        print("toward promotion. Investigate how each was written before")
        print("deleting: if the agent wrote one from tool output, the store's")
        print("`instructions` did not hold and that is the real finding.\n")
        for entry, matched in quarantined:
            print(f"- `{entry['_path']}` — matched `{matched}`")
        print()

    if ready:
        print(f"## Promote to the curated store ({args.min_sightings}+ incidents)\n")
        for g in ready:
            print(f"### {g['topic']}  _(seen {g['count']}x)_\n")
            print(f"{g['observation']}\n")
            print(f"- Incidents: {', '.join(g['incidents'])}")
            contradictions = [c for c in g["contradicts"] if c.lower() not in ("none", "")]
            if contradictions:
                print(f"- ⚠️ **Contradicts existing memory:** {', '.join(set(contradictions))}")
                print("  Resolve before promoting — a curated store that")
                print("  contradicts itself is worse than one that is empty.")
            print(f"- Source files: {', '.join('`' + p + '`' for p in g['entries'])}\n")
        print("**Reviewer:** verify each against the linked evidence before merging.")
        print("This is the only step between an unverified observation and")
        print("permanent agent knowledge.\n")
    else:
        print(f"No candidates have reached {args.min_sightings} distinct incidents.\n")

    if waiting:
        print("## Still accumulating\n")
        for g in waiting:
            print(f"- `{g['topic']}` — {g['count']}/{args.min_sightings} "
                  f"({', '.join(g['incidents'])})")
        print()

    if malformed:
        print("## Malformed (missing OBSERVATION)\n")
        for p in malformed:
            print(f"- `{p}`")
        print()

    return 1 if quarantined else 0


if __name__ == "__main__":
    sys.exit(main())
