"""Check a pull request against the delivery workflow in CLAUDE.md, mechanically. Standard library only.

Two rules, because they are the two a hurried change skips:
  1. A change to production code (`src/`) comes with a change to the documentation (`docs/`, `README.md` or `CLAUDE.md`).
  2. The pull request description has a non-empty `## Self-review` section (what was checked, fixed, and not fixed).

Platform upgrade branches (`platform/...`) are exempt. This proves the steps were recorded, not that they were done well: a human
still reviews and merges. Inputs come from the environment so the pull request text is never put into a shell command:
PR_BODY, BASE_SHA (the commit the pull request branches from) and HEAD_REF (the branch name).
"""

from __future__ import annotations

import os
import re
import subprocess
import sys

SELF_REVIEW = re.compile(r"(?im)^#{2,4}[ \t]*self-review[ \t]*$")
NEXT_HEADING = re.compile(r"(?m)^#{1,6}[ \t]")
EXEMPT_PREFIXES = ("platform/",)


def is_doc(path: str) -> bool:
    return path.startswith("docs/") or path in ("README.md", "CLAUDE.md")


def is_code(path: str) -> bool:
    return path.startswith("src/")


def self_review_text(body: str) -> str:
    m = SELF_REVIEW.search(body or "")
    if not m:
        return ""
    rest = body[m.end():]
    nxt = NEXT_HEADING.search(rest)
    return (rest[: nxt.start()] if nxt else rest).strip()


def check(changed: list[str], body: str, head_ref: str = "") -> list[str]:
    if head_ref.startswith(EXEMPT_PREFIXES):
        return []
    problems: list[str] = []
    if any(is_code(p) for p in changed) and not any(is_doc(p) for p in changed):
        problems.append("production code under src/ changed but no documentation did: update docs/PROGRESS.md (and any other doc the change affects)")
    if not self_review_text(body):
        problems.append("the pull request description has no '## Self-review' section (what you checked, what you fixed, what you did not fix)")
    return problems


def changed_files(base_sha: str) -> list[str]:
    out = subprocess.run(["git", "diff", "--name-only", f"{base_sha}...HEAD"], capture_output=True, text=True, check=True).stdout
    return [ln.strip() for ln in out.splitlines() if ln.strip()]


def main() -> int:
    base = os.environ.get("BASE_SHA", "")
    if not re.fullmatch(r"[0-9a-f]{7,64}", base):
        print("process check: BASE_SHA is missing, so nothing can be checked (this job only runs on pull requests)", file=sys.stderr)
        return 1
    problems = check(changed_files(base), os.environ.get("PR_BODY", ""), os.environ.get("HEAD_REF", ""))
    for p in problems:
        print(f"process check: {p}", file=sys.stderr)
    if not problems:
        print("process check: ok")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
