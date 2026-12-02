"""Mechanical test-quality rules (`python -m regkit_lints.lint_tests`). Code enforces what a prompt can only ask for.

TL-01 no `sleep` in tests                 TL-02 no unseeded randomness
TL-03 no network in default tests         TL-04 every test asserts something
TL-05 every test carries a requirement id (`pytest.mark.req`, on the test or as `pytestmark`)

A line may opt out with `# lint-tests: ok <reason>`; the reason is required.
"""

from __future__ import annotations

import argparse
import ast
import sys
from dataclasses import dataclass
from pathlib import Path

from regkit_lints import resolve_root, skip_set

SKIP = {".venv", ".git", "out", "tmp", "__pycache__", "node_modules"}
NETWORK = {"urlopen", "get", "post", "request", "Client", "AsyncClient", "create_connection"}
NETWORK_MODULES = {"urllib", "request", "httpx", "requests", "socket", "aiohttp"}
OPT_IN = {"model", "claude"}
OPT_OUT = "# lint-tests: ok "


@dataclass(frozen=True)
class Problem:
    rule: str
    where: str
    detail: str

    def __str__(self) -> str:
        return f"{self.where}: {self.rule} {self.detail}"


def test_files(root: Path) -> list[Path]:
    out = []
    skip = skip_set(root, SKIP)
    for p in root.rglob("*.py"):
        if skip & set(p.relative_to(root).parts):
            continue
        if p.name.startswith("test_") or p.name.endswith("_test.py"):
            out.append(p)
    return sorted(out)


def _marks(node: ast.AST) -> set[str]:
    """Names of pytest marks used anywhere under ``node`` (decorators or a `pytestmark` value)."""
    names: set[str] = set()
    for sub in ast.walk(node):
        if isinstance(sub, ast.Attribute) and isinstance(sub.value, ast.Attribute) and sub.value.attr == "mark":
            names.add(sub.attr)
    return names


def _module_marks(tree: ast.Module) -> set[str]:
    marks: set[str] = set()
    for stmt in tree.body:
        if isinstance(stmt, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "pytestmark" for t in stmt.targets):
            marks |= _marks(stmt.value)
    return marks


def _asserts(fn: ast.FunctionDef | ast.AsyncFunctionDef) -> bool:
    for sub in ast.walk(fn):
        if isinstance(sub, ast.Assert):
            return True
        if isinstance(sub, ast.Attribute) and sub.attr in {"raises", "fail", "skip"}:
            return True
    return False


def _call_name(call: ast.Call) -> tuple[str, str]:
    f = call.func
    if isinstance(f, ast.Attribute):
        base = f.value
        root = base.id if isinstance(base, ast.Name) else base.attr if isinstance(base, ast.Attribute) else ""
        return root, f.attr
    return "", f.id if isinstance(f, ast.Name) else ""


def _call_problems(tree: ast.Module, rel: str, lines: list[str], seeded: bool) -> list[Problem]:
    out = []
    for node in (n for n in ast.walk(tree) if isinstance(n, ast.Call)):
        if OPT_OUT in lines[node.lineno - 1]:
            continue
        root, name = _call_name(node)
        if root in ("time", "asyncio") and name == "sleep":
            msg = f"{root}.sleep in a test; use a fake clock or an event that never fires"
            out.append(Problem("TL-01", f"{rel}:{node.lineno}", msg))
        if root == "random" and not seeded:
            out.append(Problem("TL-02", f"{rel}:{node.lineno}", "random without a seed"))
    return out


def _test_problems(
    fn: ast.FunctionDef | ast.AsyncFunctionDef, rel: str, lines: list[str], mods: set[str]
) -> list[Problem]:
    marks = mods.union(*(_marks(d) for d in fn.decorator_list))
    where = f"{rel}:{fn.lineno}"
    out = []
    if not _asserts(fn):
        out.append(Problem("TL-04", where, f"{fn.name} asserts nothing"))
    if "req" not in marks:
        out.append(Problem("TL-05", where, f"{fn.name} has no pytest.mark.req"))
    if marks & OPT_IN:
        return out
    for call in (c for c in ast.walk(fn) if isinstance(c, ast.Call)):
        root, name = _call_name(call)
        if root in NETWORK_MODULES and name in NETWORK and OPT_OUT not in lines[call.lineno - 1]:
            out.append(Problem("TL-03", f"{rel}:{call.lineno}", f"network call {root}.{name} in a default test"))
    return out


def _file_problems(path: Path, rel: str) -> list[Problem]:
    text = path.read_text(encoding="utf-8")
    lines = text.splitlines()
    tree = ast.parse(text)
    seeded = "random.seed(" in text or "Random(" in text
    out = _call_problems(tree, rel, lines, seeded)
    mods = _module_marks(tree)
    for fn in (n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef | ast.AsyncFunctionDef)):
        if fn.name.startswith("test_"):
            out += _test_problems(fn, rel, lines, mods)
    return out


def lint(root: Path) -> list[Problem]:
    return [p for f in test_files(root) for p in _file_problems(f, str(f.relative_to(root)))]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=None)
    args = ap.parse_args(argv)
    root = resolve_root(args.root)
    problems = lint(root)
    for p in problems:
        print(p)
    print(f"lint-tests: {len(problems)} problems in {len(test_files(root))} test files")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
