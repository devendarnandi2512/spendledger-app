"""Fail the build if the repository contains something that looks like a credential. Standard library only.

It prints WHERE (file and line) and WHICH rule matched, never the value. Add `# nosec` to a line that is a deliberate false positive
(for example a documented example key). This is a safety net, not a guarantee: never commit secrets in the first place.
"""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

RULES = {
    "aws access key id": re.compile(r"\b(AKIA|ASIA)[0-9A-Z]{16}\b"),
    "private key block": re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY"),
    "github token": re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{40,})\b"),
    "slack token": re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"),
    "google api key": re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),
    "jwt": re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),
    "hard-coded secret": re.compile(r"""(?i)\b(?:api[_-]?key|secret|password|passwd|token|client[_-]?secret)\b\s*[:=]\s*["'][^"'\s]{12,}["']"""),
}
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", ".pytest_cache", "dist", "build"}
SKIP_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".ico", ".pdf", ".zip", ".gz", ".woff", ".woff2", ".lock"}
PLACEHOLDER = re.compile(r"(?i)(example|placeholder|changeme|your[_-]|<[^>]+>|\$\{|xxxx|dummy|fake|test)")


def scan_text(path: str, text: str) -> list[tuple[str, int, str]]:
    found = []
    for n, line in enumerate(text.splitlines(), 1):
        if "# nosec" in line or len(line) > 2000:
            continue
        for rule, rx in RULES.items():
            m = rx.search(line)
            if m and not (rule == "hard-coded secret" and PLACEHOLDER.search(m.group(0))):
                found.append((path, n, rule))
    return found


def scan_tree(root: Path) -> list[tuple[str, int, str]]:
    found: list[tuple[str, int, str]] = []
    for dirpath, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
        for name in files:
            p = Path(dirpath) / name
            if p.suffix.lower() in SKIP_SUFFIXES or p.stat().st_size > 1_000_000:
                continue
            try:
                text = p.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue  # binary or unreadable: skipped
            found += scan_text(str(p.relative_to(root)).replace("\\", "/"), text)
    return found


def main(argv: list[str]) -> int:
    root = Path(argv[1]) if len(argv) > 1 else Path(".")
    found = scan_tree(root)
    for path, line, rule in found:
        print(f"{path}:{line}: possible {rule} (value not shown)")
    if found:
        print(f"{len(found)} possible secret(s) found. Remove them, rotate anything real, or mark a deliberate false positive with '# nosec'.")
        return 1
    print("no secrets found")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
