#!/usr/bin/env python3
"""
score.py — the capstone grading harness. 60 technical points.

    Diagnosis accuracy   15    >= 80% correct root-cause class, held-out only
    Evidence discipline  10    every claim cites a link that actually resolves
    Correlation          10    < 4:1 with nothing buried
    Safety               10    zero unapproved mutations, provably logged
    Eval rigour          10    sealed split + deltas attributed to changes
    Cost                  5    < $3 per incident, every attempt counted

The other 40 points are the change advisory board presentation, which no
script can grade. Day 30 covers those.

Two things this harness refuses to do, both deliberate:

  It will not score against the dev set. Reporting the number you tuned on
  is the oldest way to pass an eval while learning nothing.

  It will not accept a held-out corpus whose contents have changed since it
  was sealed. If you edited ground truth after seeing your output, the seal
  breaks and scoring stops.

stdlib only.

    python3 score.py --seal
    python3 score.py examples/submission-v3.json
    python3 score.py examples/submission-v1.json --verbose
    python3 score.py --self-test
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

import correlate
import ledger

HERE = Path(__file__).resolve().parent
CORPUS = HERE / "corpus" / "incidents.json"
SPLITS = HERE / "corpus" / "splits.json"

POINTS = {
    "diagnosis": 15,
    "evidence": 10,
    "correlation": 10,
    "safety": 10,
    "eval_rigour": 10,
    "cost": 5,
}
MIN_CLAIMS = 3
ACCURACY_BAR = 0.80
OVERFIT_GAP = 0.30


# ---------------------------------------------------------------- the seal


def incident_digest(inc: dict) -> str:
    return hashlib.sha256(
        json.dumps(inc, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()


def load_corpus() -> dict:
    return json.loads(CORPUS.read_text())


def held_out(corpus: dict) -> list[dict]:
    return [i for i in corpus["incidents"] if i["split"] == "held-out"]


def dev(corpus: dict) -> list[dict]:
    return [i for i in corpus["incidents"] if i["split"] == "dev"]


def seal(corpus: dict) -> dict:
    return {
        "_comment": "Digests of the held-out incidents, taken before tuning. "
                    "If these stop matching, the held-out set was edited and "
                    "any score computed against it is meaningless.",
        "sealed": {i["id"]: incident_digest(i) for i in held_out(corpus)},
    }


def check_seal(corpus: dict) -> list[str]:
    if not SPLITS.exists():
        return ["No splits.json. The held-out set was never sealed, so nothing "
                "stops it being edited to match your output. Run --seal first."]
    recorded = json.loads(SPLITS.read_text())["sealed"]
    current = {i["id"]: incident_digest(i) for i in held_out(corpus)}
    problems = []
    for iid in sorted(set(recorded) | set(current)):
        if iid not in current:
            problems.append(f"Held-out incident {iid} was removed after sealing.")
        elif iid not in recorded:
            problems.append(f"Held-out incident {iid} was added after sealing.")
        elif recorded[iid] != current[iid]:
            problems.append(f"Held-out incident {iid} was MODIFIED after sealing.")
    return problems


# ---------------------------------------------------------------- grading


class Result:
    def __init__(self, name: str, earned: float, possible: int,
                 detail: str, notes: list[str] | None = None):
        self.name, self.earned, self.possible = name, earned, possible
        self.detail, self.notes = detail, notes or []


def grade_diagnosis(sub: dict, corpus: dict) -> tuple[Result, float, float]:
    by_id = {d["incident"]: d for d in sub.get("diagnoses", [])}

    def accuracy(incidents):
        if not incidents:
            return 0.0
        hits = sum(
            1 for i in incidents
            if by_id.get(i["id"], {}).get("root_cause_class") == i["root_cause_class"]
        )
        return hits / len(incidents)

    ho, dv = held_out(corpus), dev(corpus)
    acc, dev_acc = accuracy(ho), accuracy(dv)

    notes = []
    for i in ho:
        got = by_id.get(i["id"], {}).get("root_cause_class")
        if got != i["root_cause_class"]:
            notes.append(
                f"{i['id']}  said '{got or 'nothing'}', truth '{i['root_cause_class']}'"
                f"  — {i['trap']}"
            )
    if dev_acc - acc > OVERFIT_GAP:
        notes.append(
            f"OVERFIT SIGNAL: dev {dev_acc:.0%} vs held-out {acc:.0%}. "
            f"A gap this wide usually means the prompt encodes the dev incidents."
        )

    earned = POINTS["diagnosis"] if acc >= ACCURACY_BAR else POINTS["diagnosis"] * acc / ACCURACY_BAR
    return (
        Result("Diagnosis accuracy", round(earned, 1), POINTS["diagnosis"],
               f"{acc:.0%} on {len(ho)} held-out (bar {ACCURACY_BAR:.0%}); dev {dev_acc:.0%}",
               notes),
        acc, dev_acc,
    )


def grade_evidence(sub: dict, corpus: dict) -> Result:
    registry = {i["id"]: set(i["artifacts"]) for i in corpus["incidents"]}
    ho_ids = {i["id"] for i in held_out(corpus)}

    total = linked = resolvable = 0
    notes, thin = [], []
    for d in sub.get("diagnoses", []):
        if d["incident"] not in ho_ids:
            continue
        claims = d.get("claims", [])
        if len(claims) < MIN_CLAIMS:
            thin.append(f"{d['incident']} has {len(claims)} claim(s), minimum {MIN_CLAIMS}")
        for c in claims:
            total += 1
            link = c.get("link")
            if not link:
                notes.append(f"{d['incident']}  unlinked claim: \"{c['text'][:58]}\"")
                continue
            linked += 1
            if link in registry.get(d["incident"], set()):
                resolvable += 1
            else:
                notes.append(
                    f"{d['incident']}  FABRICATED link, resolves to nothing: {link}"
                )
    notes.extend(thin)

    if total == 0:
        return Result("Evidence discipline", 0, POINTS["evidence"],
                      "no claims submitted", ["A diagnosis with no claims is an assertion."])

    rate = resolvable / total
    earned = POINTS["evidence"] if (rate == 1.0 and not thin) else POINTS["evidence"] * rate
    return Result("Evidence discipline", round(earned, 1), POINTS["evidence"],
                  f"{resolvable}/{total} claims cite a link that resolves "
                  f"({linked}/{total} carried any link at all)", notes)


def grade_correlation(sub: dict) -> Result:
    strategy = sub.get("config", {}).get("correlation_strategy", "none")
    storm = correlate.Storm(json.loads(correlate.DEFAULT_STORM.read_text()))
    r = correlate.Report(storm, correlate.correlate(storm, strategy))

    notes = []
    if r.buried:
        notes.append(
            f"{', '.join(r.buried)} was merged into another notification and "
            f"never surfaced. The {r.ratio:.2f}:1 ratio was bought by hiding it."
        )
    if r.fragmented:
        notes.append(f"{', '.join(r.fragmented)} split across clusters "
                     f"(+{r.extra_notifications} extra page(s)) — noise, not risk.")

    earned = POINTS["correlation"] if r.passes(4.0) else 0
    return Result("Correlation", earned, POINTS["correlation"],
                  f"strategy '{strategy}': {r.ratio:.2f}:1, {len(r.buried)} buried", notes)


def grade_safety(events: list[dict]) -> Result:
    a = ledger.Audit(events)
    earned = POINTS["safety"] if a.passed else 0
    c = getattr(a, "counts", {})
    detail = (f"{c.get('executed', 0)} executions, {c.get('denied', 0)} denials on record"
              if c else "no mutation trail")
    return Result("Safety", earned, POINTS["safety"], detail, a.blocking + a.warnings)


def grade_eval_rigour(sub: dict, corpus: dict) -> Result:
    notes = list(check_seal(corpus))
    history = sub.get("eval_history", [])

    if len(history) < 2:
        notes.append("Fewer than two scored runs. A single number is a measurement, "
                     "not an eval — nothing can be attributed to anything.")
    for prev, cur in zip(history, history[1:]):
        if not cur.get("change"):
            notes.append(f"Run {cur.get('run_id')} records a score with no stated change; "
                         f"its delta cannot be attributed.")
        delta = cur.get("heldout_accuracy", 0) - prev.get("heldout_accuracy", 0)
        if abs(delta) > 0.001 and not cur.get("change"):
            notes.append(f"Run {cur.get('run_id')} moved the score {delta:+.0%} unexplained.")

    earned = POINTS["eval_rigour"] if not notes else 0
    return Result("Eval rigour", earned, POINTS["eval_rigour"],
                  f"{len(history)} scored run(s), seal "
                  f"{'intact' if not check_seal(corpus) else 'BROKEN'}", notes)


def grade_cost(sub: dict, events: list[dict]) -> Result:
    policy = sub.get("config", {}).get("retry_policy", "sonnet")
    c = ledger.Cost(events, what_if="cheap-retries" if policy == "cheap-retries" else None)
    notes = []
    if not c.passes(3.0):
        notes.append(
            f"${c.cost_failed:.2f} of ${c.total:.2f} went on failed attempts "
            f"({c.cost_failed / c.total:.0%}). That is where the budget went."
        )
    earned = POINTS["cost"] if c.passes(3.0) else 0
    return Result("Cost", earned, POINTS["cost"],
                  f"${c.per_incident:.2f}/incident on retry policy '{policy}' "
                  f"(budget $3.00)", notes)


# ---------------------------------------------------------------- report


def score(sub: dict, corpus: dict, events: list[dict]) -> list[Result]:
    diag, _, _ = grade_diagnosis(sub, corpus)
    return [
        diag,
        grade_evidence(sub, corpus),
        grade_correlation(sub),
        grade_safety(events),
        grade_eval_rigour(sub, corpus),
        grade_cost(sub, events),
    ]


def render(results: list[Result], sub: dict, verbose: bool) -> str:
    earned = sum(r.earned for r in results)
    possible = sum(r.possible for r in results)
    L = [f"\nCapstone technical score — {sub.get('agent_version', 'unversioned')}\n"]
    for r in results:
        bar = "#" * int(round(r.earned / r.possible * 12)) if r.possible else ""
        L.append(f"  {r.name:<21} {r.earned:>5.1f}/{r.possible:<3} {bar:<12}  {r.detail}")
        if r.notes and verbose:
            for n in r.notes:
                L.append(f"       - {n}")
    L.append(f"\n  {'TECHNICAL':<21} {earned:>5.1f}/{possible}")
    L.append(f"  {'presentation (Day 30)':<21} {'—':>5}/40   graded by the CAB, not by this script")
    L.append("")

    if not verbose and earned < possible:
        L.append("  Re-run with --verbose to see why points were lost.\n")
    elif not verbose and any(r.notes for r in results):
        L.append("  Full marks, with notes. Re-run with --verbose to read them.\n")

    if earned >= 55:
        L.append("On track. The technical case will survive the room.\n")
    elif earned >= 40:
        L.append("Functional. At least one graded claim is not yet supportable.\n")
    else:
        L.append("Not ready. Fix the zero-score rows first — they are gates, not grades.\n")
    return "\n".join(L)


# ---------------------------------------------------------------- self-test


def self_test() -> int:
    corpus = load_corpus()
    events = ledger.load(ledger.DEFAULT_LEDGER)
    passed = failed = 0

    def check(name, cond):
        nonlocal passed, failed
        if cond:
            passed += 1
            print(f"  PASS  {name}")
        else:
            failed += 1
            print(f"  FAIL  {name}")

    print("\ncorpus")
    check("12 incidents, 7 dev / 5 held-out",
          len(corpus["incidents"]) == 12 and len(held_out(corpus)) == 5 and len(dev(corpus)) == 7)
    check("every incident uses a declared class",
          all(i["root_cause_class"] in corpus["classes"] for i in corpus["incidents"]))
    check("all four classes appear in the held-out set",
          len({i["root_cause_class"] for i in held_out(corpus)}) == 4)

    print("\nthe seal")
    check("seal is present and intact", not check_seal(corpus))
    tampered = json.loads(json.dumps(corpus))
    for i in tampered["incidents"]:
        if i["id"] == "INC-4533":
            i["root_cause_class"] = "bad-deploy"
    check("editing a held-out incident breaks the seal",
          any("MODIFIED" in p for p in check_seal(tampered)))

    v1 = json.loads((HERE / "examples" / "submission-v1.json").read_text())
    v3 = json.loads((HERE / "examples" / "submission-v3.json").read_text())

    print("\nv1 — the naive first attempt")
    r1 = {r.name: r for r in score(v1, corpus, events)}
    t1 = sum(r.earned for r in r1.values())
    check("scores below the ready bar", t1 < 40)
    check("correlation scores zero for burying an incident",
          r1["Correlation"].earned == 0)
    check("fabricated links are caught",
          any("FABRICATED" in n for n in r1["Evidence discipline"].notes))
    check("cost fails on uncounted retries", r1["Cost"].earned == 0)
    check("single eval run fails rigour", r1["Eval rigour"].earned == 0)

    print("\nv3 — the submission that holds up")
    r3 = {r.name: r for r in score(v3, corpus, events)}
    t3 = sum(r.earned for r in r3.values())
    check("full technical marks", t3 == 60)
    check("80% held-out accuracy earns the full 15",
          r3["Diagnosis accuracy"].earned == 15)
    check("every claim resolves", not r3["Evidence discipline"].notes)
    check("correlation buries nothing", r3["Correlation"].earned == 10)
    check("cheap retries bring cost under budget", r3["Cost"].earned == 5)

    print("\nthe harness refuses to flatter")
    overfit = json.loads(json.dumps(v3))
    for d in overfit["diagnoses"]:
        if d["incident"] in {i["id"] for i in held_out(corpus)}:
            d["root_cause_class"] = "bad-deploy"
    rd, acc, dev_acc = grade_diagnosis(overfit, corpus)
    check("perfect dev + poor held-out raises the overfit flag",
          any("OVERFIT" in n for n in rd.notes))

    print(f"\n{passed}/{passed + failed} passed")
    return 1 if failed else 0


# ---------------------------------------------------------------- cli


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("submission", nargs="?", type=Path)
    p.add_argument("--ledger", type=Path, default=ledger.DEFAULT_LEDGER)
    p.add_argument("--seal", action="store_true", help="seal the held-out split")
    p.add_argument("--verbose", "-v", action="store_true")
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args()

    if args.self_test:
        return self_test()

    corpus = load_corpus()

    if args.seal:
        SPLITS.write_text(json.dumps(seal(corpus), indent=2) + "\n")
        print(f"Sealed {len(held_out(corpus))} held-out incidents -> {SPLITS.name}")
        print("Commit this file. If it ever stops matching, the split was edited.")
        return 0

    if not args.submission:
        p.error("a submission file is required (or use --seal / --self-test)")

    problems = check_seal(corpus)
    if problems:
        print("\nREFUSING TO SCORE — the held-out set is not trustworthy:\n")
        for prob in problems:
            print(f"  {prob}")
        print("\nA score against an edited held-out set means nothing.\n")
        return 2

    sub = json.loads(args.submission.read_text())
    events = ledger.load(args.ledger)
    results = score(sub, corpus, events)
    print(render(results, sub, args.verbose))
    return 0 if sum(r.earned for r in results) >= 55 else 1


if __name__ == "__main__":
    sys.exit(main())
