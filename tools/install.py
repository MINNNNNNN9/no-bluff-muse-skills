#!/usr/bin/env python3
"""Install the NoBluff skills into a Muse custom-skills directory.

Default target is ``~/workspace/custom-skills`` (where Muse loads
learned/custom skills from). Use ``--target`` for another location,
``--dry-run`` to preview, and ``--force`` to overwrite existing copies.
"""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / "skills"


def discover_skills() -> list[Path]:
    return sorted(
        path for path in SKILLS_DIR.iterdir()
        if path.is_dir() and (path / "SKILL.md").exists() and (path / "skill.yaml").exists()
    )


def install(
    target: Path,
    dry_run: bool = False,
    force: bool = False,
    lang: str | None = None,
) -> list[str]:
    installed = []
    for skill in discover_skills():
        destination = target / skill.name
        if destination.exists() and not force:
            print(f"skip {skill.name}: already exists at {destination} (use --force)")
            continue
        translated_md = (
            skill / "translations" / lang / "SKILL.md" if lang else None
        )
        using_translation = bool(translated_md and translated_md.exists())
        suffix = ""
        if lang:
            suffix = f" [lang={lang}]" if using_translation else f" [fallback=en, no {lang} translation]"
        print(f"{'would install' if dry_run else 'install'} {skill.name} -> {destination}{suffix}")
        if not dry_run:
            if destination.exists():
                shutil.rmtree(destination)
            shutil.copytree(
                skill, destination,
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "translations"),
            )
            if using_translation and translated_md is not None:
                shutil.copy2(translated_md, destination / "SKILL.md")
        installed.append(skill.name)
    return installed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", default=str(Path.home() / "workspace" / "custom-skills"),
                        help="custom-skills directory (default: ~/workspace/custom-skills)")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--force", action="store_true", help="overwrite existing skills")
    parser.add_argument("--lang", default=None,
                        help="optional BCP-47 locale (e.g. zh-TW, es) to install translated SKILL.md when available")
    args = parser.parse_args(argv)

    target = Path(args.target).expanduser()
    if not args.dry_run:
        target.mkdir(parents=True, exist_ok=True)
    installed = install(target, dry_run=args.dry_run, force=args.force, lang=args.lang)
    if installed and not args.dry_run:
        print(f"\nInstalled {len(installed)} skill(s). Start a new Muse "
              "conversation so the skill list refreshes.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
