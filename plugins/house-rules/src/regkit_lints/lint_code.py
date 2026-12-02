"""No comments in Python code (`python -m regkit_lints.lint_code`).

Names, types and tests explain the code; docs live in the feature folder's AGENTS.md.
Allowed: tool directives (`noqa`, `type: ignore`, `pragma`, `lint-tests: ok`, `pii-scan: synthetic`,
`fmt:`) and a shebang on line 1. Docstrings are allowed.
"""

from __future__ import annotations

import argparse
import io
import re
import sys
import tokenize
from pathlib import Path

from regkit_lints import resolve_root, skip_set

SKIP = {".venv", ".git", "out", "tmp", "__pycache__", "node_modules"}
DIRECTIVE = re.compile(r"^#\s*(noqa\b|type:\s*ignore|pragma:|lint-tests: ok |pii-scan: synthetic|fmt:)")


def py_files(root: Path) -> list[Path]:
    skip = skip_set(root, SKIP)
    return sorted(p for p in root.rglob("*.py") if not skip & set(p.relative_to(root).parts))


def comments(path: Path) -> list[tuple[int, str]]:
    found = []
    source = path.read_text(encoding="utf-8")
    for tok in tokenize.generate_tokens(io.StringIO(source).readline):
        if tok.type != tokenize.COMMENT:
            continue
        line = tok.start[0]
        if (line == 1 and tok.string.startswith("#!")) or DIRECTIVE.match(tok.string):
            continue
        found.append((line, tok.string))
    return found


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=None)
    args = ap.parse_args(argv)
    root = resolve_root(args.root)
    total = 0
    for path in py_files(root):
        for line, _ in comments(path):
            print(f"{path.relative_to(root)}:{line}: comment in code; use a name, a type, a test or AGENTS.md")
            total += 1
    print(f"lint-code: {total} comments")
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
