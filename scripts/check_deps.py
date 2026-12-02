"""Fail the build if a dependency is not pinned to an exact version, or comes from a URL or a VCS ref. Standard library only.

Checks `requirements*.txt` and the `dependencies` of `pyproject.toml`. Unpinned or URL-based dependencies make builds unrepeatable
and are the usual way a poisoned package gets in. A project with no dependencies passes.
"""

from __future__ import annotations

import re
import sys
import tomllib
from pathlib import Path

PIN = re.compile(r"^[A-Za-z0-9_.\-]+(\[[A-Za-z0-9_,.\- ]+\])?\s*==\s*[A-Za-z0-9_.!+*\-]+(\s*;.*)?$")
URLISH = re.compile(r"(?i)(git\+|https?://|file:|@\s*\w+://)")


def check_spec(spec: str) -> str | None:
    spec = spec.split("#", 1)[0].strip()
    if not spec or spec.startswith(("-r ", "-c ", "--")):
        return None
    if spec.startswith("-e ") and not URLISH.search(spec):
        return None  # an editable install of a local path has no version to pin
    if URLISH.search(spec):
        return f"{spec!r}: comes from a URL or VCS ref"
    if not PIN.match(spec):
        return f"{spec!r}: not pinned to an exact version (use name==version)"
    return None


def check_tree(root: Path) -> list[str]:
    problems: list[str] = []
    for f in sorted(root.glob("requirements*.txt")):
        for n, line in enumerate(f.read_text(encoding="utf-8").splitlines(), 1):
            if (msg := check_spec(line)):
                problems.append(f"{f.name}:{n}: {msg}")
    py = root / "pyproject.toml"
    if py.exists():
        data = tomllib.loads(py.read_text(encoding="utf-8"))
        specs = list(data.get("project", {}).get("dependencies", []))
        for group in data.get("project", {}).get("optional-dependencies", {}).values():
            specs += group
        for group in data.get("dependency-groups", {}).values():
            specs += [s for s in group if isinstance(s, str)]
        for s in specs:
            if (msg := check_spec(s)):
                problems.append(f"pyproject.toml: {msg}")
    return problems


def main(argv: list[str]) -> int:
    problems = check_tree(Path(argv[1]) if len(argv) > 1 else Path("."))
    for p in problems:
        print(p)
    print(f"{len(problems)} dependency problem(s)" if problems else "dependencies are pinned")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
