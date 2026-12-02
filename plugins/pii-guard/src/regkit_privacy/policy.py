"""One PII policy for the hooks and the repo scan: what counts and where it is allowed.

Counts: valid personnummer, email, phone. Names and long ids are too noisy outside a model call.
Allowed: folder pairs from `[privacy] allowed_dirs` (default `data/synthetic`, `tests/fixtures`), text
with the marker in its first 3 lines, and exact strings in the allowlist file. Values never leave.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import regkit_config
from regkit_privacy.mask import find_pii

KINDS = ("pnr", "email", "phone")
MARKER = "pii-scan: synthetic"
MAX_FILE_BYTES = 2_000_000
DEFAULTS: dict[str, object] = {
    "allowed_dirs": [["data", "synthetic"], ["tests", "fixtures"]],
    "allowlist": ".pii-allowlist",
}


@dataclass(frozen=True)
class Policy:
    allowed_dirs: tuple[tuple[str, str], ...]
    allow_words: tuple[str, ...]
    root: Path | None = None

    @classmethod
    def for_root(cls, root: Path) -> Policy:
        cfg = regkit_config.table(root, "privacy", DEFAULTS)
        pairs = tuple((str(a), str(b)) for a, b in cfg["allowed_dirs"])
        allow_file = root / str(cfg["allowlist"])
        words = (
            tuple(w for w in allow_file.read_text(encoding="utf-8").splitlines() if w and not w.startswith("#"))
            if allow_file.is_file()
            else ()
        )
        return cls(allowed_dirs=pairs, allow_words=words, root=root.resolve())

    def allowed_path(self, path: Path) -> bool:
        """True in an allowed folder pair. Under the root, only the part below the root counts."""
        if self.root and path.is_absolute() and path.resolve().is_relative_to(self.root):
            path = path.resolve().relative_to(self.root)
        parts = path.parts
        return any(parts[i : i + 2] == pair for pair in self.allowed_dirs for i in range(len(parts) - 1))

    def kinds_in(self, text: str) -> list[str]:
        """PII kinds in ``text`` after removing allowlisted strings. Never returns values."""
        if MARKER in "\n".join(text.splitlines()[:3]):
            return []
        for word in self.allow_words:
            text = text.replace(word, " ")
        return sorted(k for k in find_pii(text) if k in KINDS)

    def kinds_in_file(self, path: Path) -> list[str]:
        if self.allowed_path(path) or not path.is_file() or path.stat().st_size > MAX_FILE_BYTES:
            return []
        try:
            return self.kinds_in(path.read_text(encoding="utf-8"))
        except UnicodeDecodeError:
            return []
