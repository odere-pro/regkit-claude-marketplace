"""Find PII-shaped strings in a repo outside synthetic data. Prints counts and places, never values.

Usage: `python -m regkit_privacy.scan [--root DIR]`. Exit 1 when it finds one. Policy: `policy.py`.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import regkit_config
from regkit_privacy.policy import MARKER, Policy

SKIP_DIRS = {".venv", ".git"}
SKIP_SUFFIX = {".docx", ".lock", ".sha256", ".png", ".jpg", ".zip", ".pdf", ".svg"}


def _files(root: Path) -> list[Path]:
    try:
        out = subprocess.run(
            ["git", "ls-files", "-co", "--exclude-standard"], cwd=root, capture_output=True, text=True, check=True
        ).stdout
        return [root / line for line in out.splitlines() if line]
    except (OSError, subprocess.CalledProcessError):
        return [p for p in root.rglob("*") if p.is_file() and not SKIP_DIRS & set(p.relative_to(root).parts)]


def scan(root: Path) -> list[tuple[str, int, str]]:
    policy = Policy.for_root(root)
    hits: list[tuple[str, int, str]] = []
    for path in _files(root):
        rel = path.relative_to(root)
        if path.suffix in SKIP_SUFFIX or not path.is_file() or policy.allowed_path(rel):
            continue
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except UnicodeDecodeError:
            continue
        if any(MARKER in line for line in lines[:3]):
            continue
        hits += [(str(rel), n, kind) for n, line in enumerate(lines, 1) for kind in policy.kinds_in(line)]
    return hits


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=None)
    args = ap.parse_args(argv)
    root = (args.root or regkit_config.project_root()).resolve()
    hits = scan(root)
    for file, line, kind in hits:
        print(f"{file}:{line}: {kind}")
    print(f"pii-scan: {len(hits)} PII-shaped strings outside synthetic data")
    return 1 if hits else 0


if __name__ == "__main__":
    sys.exit(main())
