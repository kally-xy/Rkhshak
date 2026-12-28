#!/usr/bin/env python3
"""Validate every skill in skills/: frontmatter, links, references, listings.

Errors fail the run. Warnings print but do not fail, so a contributor can
fix structure first and polish after. Run: python3 scripts/validate_skills.py
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SECRET = re.compile(
    r"(ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{30,}|sk-[A-Za-z0-9]{30,}"
    r"|AKIA[0-9A-Z]{16}|-----BEGIN [A-Z ]*PRIVATE KEY-----)"
)


def check_skill(skill_dir, readme, agents):
    errors, warnings = [], []
    path = skill_dir / "SKILL.md"
    if not path.exists():
        return [f"{skill_dir.name}: SKILL.md missing"], warnings
    text = path.read_text(errors="replace")

    fm = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not fm:
        errors.append(f"{skill_dir.name}: frontmatter block missing")
    else:
        name = re.search(r"^name:\s*(\S+)\s*$", fm.group(1), re.M)
        desc = re.search(r"^description:\s*(.+)$", fm.group(1), re.M)
        if not name:
            errors.append(f"{skill_dir.name}: frontmatter name missing")
        elif name.group(1) != skill_dir.name:
            errors.append(
                f"{skill_dir.name}: frontmatter name '{name.group(1)}' != folder name"
            )
        if not desc:
            errors.append(f"{skill_dir.name}: frontmatter description missing")
        else:
            body = desc.group(1).strip().strip('"')
            if len(body) < 80:
                errors.append(
                    f"{skill_dir.name}: description too short ({len(body)} chars, "
                    "min 80) - say what it does and when to use it"
                )
            if len(body) > 1024:
                errors.append(f"{skill_dir.name}: description over 1024 chars")
            if "use" not in body.lower():
                warnings.append(
                    f"{skill_dir.name}: description has no 'use when' trigger"
                )

    for link in re.findall(r"\]\(([^)#\s]+)(?:#[^)]*)?\)", text):
        if link.startswith(("http://", "https://", "mailto:")):
            continue
        if not (skill_dir / link).exists():
            errors.append(f"{skill_dir.name}: broken link {link}")

    refs = skill_dir / "references"
    if refs.is_dir():
        for ref in sorted(refs.iterdir()):
            if ref.is_file() and ref.name not in text:
                errors.append(
                    f"{skill_dir.name}: references/{ref.name} never mentioned "
                    "in SKILL.md - link it or delete it"
                )

    # Duplicate step numbers inside one section usually mean a bad merge.
    section, seen = "", {}
    for line in text.splitlines():
        if line.startswith("## "):
            section, seen = line, {}
        step = re.match(r"^(\d+)\. \*\*", line)
        if step:
            n = int(step.group(1))
            if n in seen:
                errors.append(
                    f"{skill_dir.name}: step {n} appears twice in '{section}'"
                )
            seen[n] = True

    if f"`{skill_dir.name}`" not in readme:
        errors.append(f"{skill_dir.name}: not listed in README.md skills table")
    if f"`{skill_dir.name}`" not in agents:
        errors.append(f"{skill_dir.name}: not listed in AGENTS.md skills table")
    if "example" not in text.lower():
        warnings.append(f"{skill_dir.name}: no worked example")
    if "when not" not in text.lower():
        warnings.append(f"{skill_dir.name}: no 'when NOT to use' guidance")
    if SECRET.search(text):
        errors.append(f"{skill_dir.name}: possible secret in SKILL.md")
    return errors, warnings


def main():
    readme = (ROOT / "README.md").read_text(errors="replace")
    agents = (ROOT / "AGENTS.md").read_text(errors="replace")
    skills = sorted(p for p in (ROOT / "skills").iterdir() if p.is_dir())
    errors, warnings = [], []
    for skill in skills:
        e, w = check_skill(skill, readme, agents)
        errors += e
        warnings += w
    for w in warnings:
        print(f"warning: {w}")
    for e in errors:
        print(f"error: {e}")
    print(f"{len(skills)} skills checked, {len(errors)} errors, "
          f"{len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
