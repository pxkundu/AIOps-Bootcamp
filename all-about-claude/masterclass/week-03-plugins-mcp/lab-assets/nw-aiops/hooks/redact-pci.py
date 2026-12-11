#!/usr/bin/env python3
"""redact-pci.py -- strip cardholder data from tool output before Claude sees it.

PostToolUse hook. Reads the hook JSON payload on stdin.

Design notes:
  - Uses `updatedToolOutput`, which REPLACES the tool result. `additionalContext`
    only appends a note -- Claude still sees the original output, so it is the
    wrong field for redaction and a common mistake.
  - FAILS CLOSED. If redaction cannot run, the output is replaced with a notice
    rather than passed through. Suppressing output costs a turn; leaking a PAN
    costs an audit finding.
  - Uses a Luhn check before redacting number-shaped strings. Without it, order
    IDs, trace IDs and durations all become <REDACTED:PAN>, the output becomes
    unreadable, and somebody turns the hook off -- at which point it protects
    nothing. Precision is a survival property, not a nicety.
  - Network: none.
"""
import json
import re
import sys

# Trailing separator is not consumed, so "4111 1111 1111 1111 declined" keeps
# its space and the surrounding text stays readable.
PAN_RE = re.compile(r"\b\d(?:[ -]?\d){12,18}\b")

SECONDARY = [
    (re.compile(r"\bcvv2?[\"':=\s]+\d{3,4}\b", re.I), "<REDACTED:CVV>"),
    (re.compile(r"\btrack[_-]?[12][\"':=\s]+[^\s\"',]+", re.I), "<REDACTED:TRACK>"),
    (re.compile(
        r'"(card_number|cardholder_name|pan|track_data|security_code)"\s*:\s*"[^"]*"',
        re.I,
    ), r'"\1": "<REDACTED>"'),
]


def luhn(value: str) -> bool:
    """True if the digit string passes the Luhn checksum (plausible PAN)."""
    digits = [int(c) for c in value if c.isdigit()]
    if not 13 <= len(digits) <= 19:
        return False
    total = 0
    for i, n in enumerate(reversed(digits)):
        if i % 2:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def redact(text: str) -> tuple[str, int]:
    count = 0

    def pan_sub(match: re.Match) -> str:
        nonlocal count
        if luhn(match.group(0)):
            count += 1
            return "<REDACTED:PAN>"
        return match.group(0)

    text = PAN_RE.sub(pan_sub, text)
    for pattern, repl in SECONDARY:
        text, n = pattern.subn(repl, text)
        count += n
    return text, count


def emit(**fields) -> None:
    """Hook JSON output must be ONE object on stdout with nothing around it."""
    print(json.dumps({
        "hookSpecificOutput": {"hookEventName": "PostToolUse", **fields}
    }))


SUPPRESSED = (
    "[PCI redaction failed -- tool output withheld] "
    "Re-run against a non-PCI service, or ask a human to pull this log "
    "directly. Failing closed is intentional (STACK.md, access posture)."
)


def main() -> int:
    try:
        payload = json.load(sys.stdin)
        original = payload.get("tool_response", "")

        if isinstance(original, str):
            cleaned, found = redact(original)
        else:
            # Redact the serialised form, then restore the original shape.
            # `updatedToolOutput` must match the tool's output shape.
            serialised = json.dumps(original)
            redacted, found = redact(serialised)
            cleaned = json.loads(redacted) if found else original
    except Exception as exc:
        emit(updatedToolOutput=f"{SUPPRESSED} ({type(exc).__name__})")
        return 0

    if found:
        emit(
            updatedToolOutput=cleaned,
            additionalContext=(
                f"[{found} cardholder-data field(s) redacted before this output "
                "entered context -- PCI boundary, see STACK.md. The unredacted "
                "values are not retrievable; do not attempt to work around this.]"
            ),
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
