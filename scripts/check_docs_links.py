#!/usr/bin/env python3
"""Check relative Markdown links in public documentation pages."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from urllib.parse import unquote

LINK = re.compile(r'!?\[[^\]]*\]\(([^)\s]+)(?:\s+"[^"]*")?\)')
FENCE = re.compile(r"```.*?```", re.DOTALL)
INLINE_CODE = re.compile(r"`[^`\n]*`")
ROOT = Path(__file__).resolve().parents[1]


def public_pages(root: Path) -> list[Path]:
    """Return the public authoring pages checked by this repository."""
    pages = [
        root / name
        for name in ("README.md", "AGENTS.md", "TODO.md", "CONTRIBUTING.md", "CHANGELOG.md")
    ]
    pages.extend(sorted((root / "docs").glob("*.md")))
    pages.extend(sorted((root / "docs" / "guides").glob("*.md")))
    pages.extend(
        root / name
        for name in (
            ".agents/skills/template-autopoiesis/SKILL.md",
            "docs/manuscript/03_results.md",
            "docs/manuscript/resolved/03_results.md",
            "output/manuscript/03_results.md",
        )
    )
    return [page for page in pages if page.is_file()]


def broken_links(root: Path) -> list[str]:
    """Return descriptions of relative links that escape or miss repository files."""
    root = root.resolve()
    problems: list[str] = []
    for page in public_pages(root):
        text = INLINE_CODE.sub("", FENCE.sub("", page.read_text(encoding="utf-8")))
        for line_no, line in enumerate(text.splitlines(), 1):
            for match in LINK.finditer(line):
                target = match.group(1).split("#", 1)[0].split("?", 1)[0]
                if not target or target.startswith(
                    ("http:", "https:", "mailto:", "data:", "tel:", "#")
                ):
                    continue
                if target.startswith("/") or any(
                    marker in target for marker in ("{{", "${", "<", "*")
                ):
                    continue
                destination = (page.parent / unquote(target)).resolve()
                label = f"{page.relative_to(root)}:{line_no} -> {match.group(1)}"
                try:
                    destination.relative_to(root)
                except ValueError:
                    problems.append(f"{label}: link escapes repository")
                    continue
                if not destination.exists():
                    problems.append(f"{label}: missing target")
    return problems


def main(argv: list[str] | None = None) -> int:
    """Validate public documentation links and return a shell status."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, default=ROOT)
    args = parser.parse_args(argv)
    problems = broken_links(args.root)
    if problems:
        for problem in problems:
            print(problem, file=sys.stderr)
        return 1
    print(f"OK: checked public documentation links in {len(public_pages(args.root.resolve()))} files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
