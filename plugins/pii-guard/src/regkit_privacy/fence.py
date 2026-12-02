"""Untrusted text on its way into a prompt. Adapted from ocr-reader `application/untrusted.py` (MIT)."""

from __future__ import annotations

import re

_CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_FENCE_TAG_RE = re.compile(r"<\s*/?\s*untrusted_[a-z_]*\s*>", re.I)


def fence_text(text: str, max_chars: int | None = None) -> str:
    """Remove control characters and any ``untrusted_*`` tag, so text cannot close its fence."""
    clean = _FENCE_TAG_RE.sub("", _CONTROL_RE.sub("", text or ""))
    return clean[:max_chars] if max_chars is not None else clean


def fenced(text: str, tag: str, max_chars: int | None = None) -> str:
    """Wrap text in ``<tag>…</tag>``. ``tag`` must start with ``untrusted_``."""
    if not tag.startswith("untrusted_"):
        raise ValueError("fence tags start with 'untrusted_'")
    return f"<{tag}>\n{fence_text(text, max_chars)}\n</{tag}>"
