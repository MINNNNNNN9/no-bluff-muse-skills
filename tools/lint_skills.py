#!/usr/bin/env python3
"""Validate skill folders against the Muse skill format.

Checks each ``skills/<name>/`` folder for a well-formed ``skill.yaml``
(name matches folder, required fields present) and a ``SKILL.md`` that
starts with a title, uses bullet instructions, contains no placeholder
text, and contains nothing that looks like a secret.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
REQUIRED_FIELDS = ("name", "title", "description", "category", "include_in_prompt")
SECRET_RE = re.compile(
    r"(AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9_]{30,}|sk-[A-Za-z0-9]{32,}"
    r"|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----)"
)


def parse_simple_yaml(text: str) -> dict[str, str]:
    fields = {}
    for line in text.splitlines():
        match = re.match(r"^([a-z_]+):\s*(.*)$", line.strip())
        if match:
            fields[match.group(1)] = match.group(2).strip().strip('"')
    return fields


LOCALE_RE = re.compile(r"^[a-z]{2,3}(?:-[A-Za-z0-9]{2,8})*$")


def _lint_skill_markdown(label: str, body: str, require_english_connectors: bool) -> list[str]:
    problems = []
    if not body.startswith("# "):
        problems.append(f"{label}: SKILL.md must start with a '# Title'")
    if body.count("\n# ") or (body.startswith("# ") and "\n# " in body[2:]):
        problems.append(f"{label}: SKILL.md must contain exactly one top-level title")
    if "<" in body and ">" in body and re.search(r"<[A-Z][^>]*>", body):
        problems.append(f"{label}: SKILL.md still contains placeholder text")
    if require_english_connectors and "## Available connectors" not in body:
        problems.append(f"{label}: SKILL.md missing 'Available connectors' section")
    bullets = [line for line in body.splitlines() if line.startswith("- ")]
    if len(bullets) < 5:
        problems.append(f"{label}: SKILL.md has too few instruction bullets")
    if SECRET_RE.search(body):
        problems.append(f"{label}: SKILL.md appears to contain a secret")
    return problems


def lint_translations(folder: Path) -> list[str]:
    translations_dir = folder / "translations"
    if not translations_dir.exists():
        return []
    if not translations_dir.is_dir():
        return [f"{folder.name}: translations must be a directory"]
    problems: list[str] = []
    for locale_dir in sorted(translations_dir.iterdir()):
        if not locale_dir.is_dir():
            problems.append(
                f"{folder.name}/translations/{locale_dir.name}: expected locale directory"
            )
            continue
        label = f"{folder.name}/translations/{locale_dir.name}"
        if not LOCALE_RE.fullmatch(locale_dir.name):
            problems.append(f"{label}: invalid BCP-47 locale folder name")
        md_path = locale_dir / "SKILL.md"
        if not md_path.exists():
            problems.append(f"{label}: missing SKILL.md")
            continue
        body = md_path.read_text(encoding="utf-8")
        problems.extend(_lint_skill_markdown(label, body, require_english_connectors=False))
    return problems


def lint_skill(folder: Path) -> list[str]:
    problems = []
    yaml_path = folder / "skill.yaml"
    md_path = folder / "SKILL.md"
    if not yaml_path.exists():
        return [f"{folder.name}: missing skill.yaml"]
    if not md_path.exists():
        return [f"{folder.name}: missing SKILL.md"]

    fields = parse_simple_yaml(yaml_path.read_text(encoding="utf-8"))
    for field in REQUIRED_FIELDS:
        if not fields.get(field):
            problems.append(f"{folder.name}: skill.yaml missing field {field}")
    if fields.get("name") != folder.name:
        problems.append(
            f"{folder.name}: skill.yaml name {fields.get('name')!r} != folder name")
    if not re.fullmatch(r"[a-z0-9_]+", folder.name):
        problems.append(f"{folder.name}: folder name must be snake_case")

    body = md_path.read_text(encoding="utf-8")
    problems.extend(_lint_skill_markdown(folder.name, body, require_english_connectors=True))
    problems.extend(lint_translations(folder))
    return problems


def main() -> int:
    skills_dir = REPO_ROOT / "skills"
    folders = sorted(path for path in skills_dir.iterdir() if path.is_dir())
    if not folders:
        print("no skills found", file=sys.stderr)
        return 1
    problems: list[str] = []
    for folder in folders:
        problems.extend(lint_skill(folder))
    if problems:
        print("\n".join(problems))
        return 1
    print(f"OK: {len(folders)} skill(s) valid: {', '.join(f.name for f in folders)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
