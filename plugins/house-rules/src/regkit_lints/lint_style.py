"""Mechanical Simplified Technical English checks for Markdown (`python -m regkit_lints.lint_style`).

ST-01 sentence over 25 words    ST-02 paragraph over 6 sentences    ST-03 vague or inflated word
ST-04 passive with "by"         Prose only: code blocks, tables, headings and front matter are skipped.
A file opts out with `<!-- lint-style: off <reason> -->`. Rules: `rules/writing.md` of the house-rules plugin.
"""

from __future__ import annotations

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from regkit_lints import resolve_root, skip_set

SKIP = {".venv", ".git", "out", "tmp", "node_modules", "claude-evals", ".pytest_cache"}
MAX_WORDS = 25
MAX_SENTENCES = 6
VAGUE = re.compile(
    r"\b(just|simply|very|really|basically|actually|obviously|robust|seamless(ly)?|leverag\w*|utili[sz]\w*|"
    r"cutting-edge|state-of-the-art|facilitat\w*)\b",
    re.I,
)
PASSIVE_BY = re.compile(r"\b(is|are|was|were|be|been|being)\s+\w+(ed|en)\s+by\b", re.I)
OFF = "<!-- lint-style: off "
INLINE_CODE = re.compile(r"`[^`]*`")
LINK = re.compile(r"\[([^\]]*)\]\([^)]*\)")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"'(*])")
LIST_SEPARATOR = re.compile(r"\s+·\s+")


@dataclass(frozen=True)
class Problem:
    rule: str
    where: str
    detail: str

    def __str__(self) -> str:
        return f"{self.where}: {self.rule} {self.detail}"


def md_files(root: Path) -> list[Path]:
    skip = skip_set(root, SKIP)
    return sorted(p for p in root.rglob("*.md") if not skip & set(p.relative_to(root).parts))


def _prose_blocks(text: str) -> list[tuple[int, str]]:
    """Paragraphs of prose with their first line number. Bullets count as one-paragraph blocks each."""
    blocks: list[tuple[int, str]] = []
    in_fence = in_front = False
    current: list[str] = []
    start = 0
    for n, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if n == 1 and line == "---":
            in_front = True
            continue
        if in_front:
            in_front = line != "---"
            continue
        if line.startswith("```"):
            in_fence = not in_fence
            continue
        skip = in_fence or not line or line.startswith(("|", "#", ">", "<!--", "<")) or line.startswith("- [")
        new_item = bool(re.match(r"^([-*]|\d+\.)\s", line))
        if (skip or new_item) and current:
            blocks.append((start, " ".join(current)))
            current = []
        if skip:
            continue
        if not current:
            start = n
        current.append(re.sub(r"^([-*]|\d+\.)\s+", "", line))
    if current:
        blocks.append((start, " ".join(current)))
    return blocks


def _clean(text: str) -> str:
    return LINK.sub(r"\1", INLINE_CODE.sub("CODE", text)).replace("**", "")


def check_text(text: str, rel: str) -> list[Problem]:
    if OFF in text:
        return []
    out: list[Problem] = []
    for line, block in _prose_blocks(text):
        clean = _clean(block)
        sentences = [s for s in SENTENCE_END.split(LIST_SEPARATOR.sub(" ", clean)) if s.strip()]
        pieces = [p for item in LIST_SEPARATOR.split(clean) for p in SENTENCE_END.split(item) if p.strip()]
        where = f"{rel}:{line}"
        if len(sentences) > MAX_SENTENCES:
            out.append(Problem("ST-02", where, f"paragraph has {len(sentences)} sentences (max {MAX_SENTENCES})"))
        for s in pieces:
            words = len(s.split())
            if words > MAX_WORDS:
                out.append(Problem("ST-01", where, f"sentence has {words} words (max {MAX_WORDS}): {s[:60]}..."))
        for m in VAGUE.finditer(clean):
            out.append(Problem("ST-03", where, f"vague or inflated word '{m.group()}'"))
        for m in PASSIVE_BY.finditer(clean):
            out.append(Problem("ST-04", where, f"passive voice '{m.group()}': name who does it"))
    return out


def lint(root: Path) -> list[Problem]:
    return [p for f in md_files(root) for p in check_text(f.read_text(encoding="utf-8"), str(f.relative_to(root)))]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", type=Path, default=None)
    ap.add_argument("--summary", action="store_true")
    args = ap.parse_args(argv)
    root = resolve_root(args.root)
    problems = lint(root)
    if not args.summary:
        for p in problems:
            print(p)
    by_rule: dict[str, int] = {}
    for p in problems:
        by_rule[p.rule] = by_rule.get(p.rule, 0) + 1
    print(f"lint-style: {len(problems)} problems {by_rule} in {len(md_files(root))} files")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
