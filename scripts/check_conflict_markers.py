"""Fail if any text file still contains a git merge-conflict marker. Standard library only.

This is the mistake the workflow's "merge main into your branch" step can leave behind when a conflict is resolved carelessly.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", "dist", "build"}


def scan(root: Path) -> list[tuple[str, int]]:
    out: list[tuple[str, int]] = []
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            p = Path(dirpath) / name
            try:
                lines = p.read_text(encoding="utf-8").splitlines()
            except (UnicodeDecodeError, OSError):
                continue
            starts = {i for i, l in enumerate(lines) if l.startswith("<<<<<<< ")}
            ends = {i for i, l in enumerate(lines) if l.startswith(">>>>>>> ")}
            if starts and ends:  # a real conflict has an opening and a closing marker; a lone '=======' (e.g. a markdown rule) is fine
                out += [(str(p.relative_to(root)).replace("\\", "/"), i + 1) for i in sorted(starts | ends)]
    return out


def main(argv: list[str]) -> int:
    found = scan(Path(argv[1]) if len(argv) > 1 else Path("."))
    for path, line in found:
        print(f"{path}:{line}: merge-conflict marker")
    print(f"{len(found)} conflict marker(s) found" if found else "no conflict markers")
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
