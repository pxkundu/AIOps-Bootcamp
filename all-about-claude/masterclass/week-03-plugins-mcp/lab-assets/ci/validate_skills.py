#!/usr/bin/env python3
"""validate_skills.py -- structural gate for a skill pack.

Enforces what Week 2 taught, mechanically:
  - frontmatter `name` matches the directory name (the skill will not load otherwise)
  - `description` is within the spec's 1024-character limit
  - SKILL.md is under 500 lines
  - reference files over 300 lines have a table of contents
  - the classification table in SKILL.md matches the files in references/

That last check catches a silent failure: a reference file that exists but is
never routed to is dead weight nobody notices, because nothing errors.

    validate_skills.py                      # defaults to ./plugins/*/skills
    validate_skills.py path/to/skills ...
"""
import pathlib
import re
import sys

MAX_DESC = 1024
MAX_SKILL_LINES = 500
MAX_REF_LINES = 300
NAME_RE = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")


class Report:
    def __init__(self) -> None:
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def error(self, msg: str) -> None:
        self.errors.append(msg)

    def warn(self, msg: str) -> None:
        self.warnings.append(msg)


def frontmatter(text: str) -> str | None:
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---", 4)
    return text[4:end] if end != -1 else None


def check_skill(skill_dir: pathlib.Path, r: Report) -> None:
    md = skill_dir / "SKILL.md"
    if not md.is_file():
        r.error(f"{skill_dir}: no SKILL.md")
        return

    text = md.read_text(encoding="utf-8")
    fm = frontmatter(text)
    if fm is None:
        r.error(f"{md}: missing YAML frontmatter")
        return

    # name
    m = re.search(r"^name:\s*(\S+)", fm, re.M)
    if not m:
        r.error(f"{md}: frontmatter has no `name`")
    else:
        name = m.group(1).strip("\"'")
        if name != skill_dir.name:
            r.error(f"{md}: name '{name}' != directory '{skill_dir.name}' — skill will not load")
        if not NAME_RE.match(name):
            r.error(f"{md}: name '{name}' must be lowercase alphanumeric with single hyphens")

    # description
    block = re.search(r"^description:\s*>?\s*\n((?:[ \t]+.*\n)+)", fm, re.M)
    inline = re.search(r"^description:\s*(.+)$", fm, re.M)
    desc = " ".join(block.group(1).split()) if block else (inline.group(1).strip() if inline else "")
    if not desc:
        r.error(f"{md}: frontmatter has no `description`")
    elif len(desc) > MAX_DESC:
        r.error(f"{md}: description is {len(desc)} chars (limit {MAX_DESC})")

    # body size
    lines = len(text.splitlines())
    if lines > MAX_SKILL_LINES:
        r.error(f"{md}: {lines} lines (limit {MAX_SKILL_LINES}) — move detail into references/")
    elif lines > MAX_SKILL_LINES * 0.8:
        r.warn(f"{md}: {lines} lines — approaching the {MAX_SKILL_LINES} limit")

    check_references(skill_dir, text, r)


def check_references(skill_dir: pathlib.Path, skill_text: str, r: Report) -> None:
    refs_dir = skill_dir / "references"
    if not refs_dir.is_dir():
        return

    on_disk = {p.name for p in refs_dir.glob("*.md")}
    referenced = set(re.findall(r"references/([A-Za-z0-9._-]+\.md)", skill_text))

    for orphan in sorted(on_disk - referenced):
        r.error(
            f"{refs_dir / orphan}: on disk but never referenced from SKILL.md — "
            "it will never load. Add it to the classification table or delete it."
        )
    for missing in sorted(referenced - on_disk):
        r.error(f"{skill_dir / 'SKILL.md'}: routes to references/{missing}, which does not exist")

    for ref in sorted(refs_dir.glob("*.md")):
        n = len(ref.read_text(encoding="utf-8").splitlines())
        if n > MAX_REF_LINES and not re.search(
            r"^#{1,3}\s*(table of contents|contents)", ref.read_text(encoding="utf-8"), re.I | re.M
        ):
            r.warn(f"{ref}: {n} lines (>{MAX_REF_LINES}) — add a table of contents")


def main(argv: list[str]) -> int:
    roots = [pathlib.Path(a) for a in argv[1:]]
    if not roots:
        roots = sorted(pathlib.Path(".").glob("plugins/*/skills")) or [pathlib.Path(".claude/skills")]

    r = Report()
    found = 0
    for root in roots:
        if not root.is_dir():
            continue
        for skill_dir in sorted(p for p in root.iterdir() if p.is_dir()):
            found += 1
            check_skill(skill_dir, r)

    if not found:
        print(f"No skills found under: {', '.join(str(p) for p in roots)}", file=sys.stderr)
        return 1

    for w in r.warnings:
        print(f"⚠ {w}")
    for e in r.errors:
        print(f"✗ {e}")

    if r.errors:
        print(f"\n{found} skill(s) checked — {len(r.errors)} error(s), {len(r.warnings)} warning(s)")
        return 1

    print(f"✓ {found} skill(s) valid ({len(r.warnings)} warning(s))")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
