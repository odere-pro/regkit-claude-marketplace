"""Mask PII in free text before any model call. Values become stable tokens like ``[PNR-1]``.

Kinds: pnr (valid personnummer), id (other 10+ digit runs), phone, email, address, name.
Only kinds and counts leave this module; values never do.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import cache
from importlib import resources

from regkit_privacy.pnr import PNR_RE, _valid_parts

EMAIL_RE = re.compile(r"(?<![\\\w.+-])[\w.+-]+@(?!v(?:\d+|N)\b)[\w-]+(?:\.[\w-]+)*\.[A-Za-z]{2,}\b")
PHONE_RE = re.compile(
    r"(?<![\w-])(?:\+46\s?|0)\d{1,3}[\s-]?\d{2,3}"
    r"(?:[\s-]?\d{3}[\s-]?\d{2}|(?:[\s-]?\d{2}){2})"
    r"(?![\d-])"
)
STREET_RE = re.compile(r"\b[A-ZÅÄÖ][a-zåäö]+(?:gatan|vägen|väg|gränd|torget|backe|allé|stigen|plan)\s+\d+[A-Za-z]?\b")
POSTCODE_RE = re.compile(r"(?<!\d)\d{3}\s\d{2}\s+[A-ZÅÄÖ][a-zåäö]+")
LONG_DIGITS_RE = re.compile(r"(?<!\d)\d{10,}(?!\d)")
TOKEN_RE = re.compile(r"\[[A-Z]+-\d+\]")


@cache
def _names() -> frozenset[str]:
    raw = resources.files("regkit_privacy").joinpath("names.txt").read_text(encoding="utf-8")
    return frozenset(w.strip() for w in raw.splitlines() if w.strip() and not w.startswith("#"))


def _name_re() -> re.Pattern[str]:
    words = "|".join(sorted(_names(), key=len, reverse=True))
    return re.compile(rf"\b(?:{words})(?:\s+(?:{words}|[A-ZÅÄÖ][a-zåäö]+))?\b")


@dataclass
class MaskResult:
    text: str
    counts: dict[str, int] = field(default_factory=dict)


class _Tokens:
    def __init__(self) -> None:
        self.seen: dict[tuple[str, str], str] = {}
        self.counts: dict[str, int] = {}

    def token(self, kind: str, value: str) -> str:
        key = (kind, value)
        if key not in self.seen:
            self.counts[kind] = self.counts.get(kind, 0) + 1
            self.seen[key] = f"[{kind.upper()}-{self.counts[kind]}]"
        return self.seen[key]


def _pnr_or_id(tokens: _Tokens) -> Callable[[re.Match[str]], str]:
    def sub(m: re.Match[str]) -> str:
        kind = "pnr" if _valid_parts(m.group(1), m.group(2)) else "id"
        return tokens.token(kind, m.group(1) + m.group(2))

    return sub


def _steps(tokens: _Tokens) -> list[tuple[re.Pattern[str], Callable[[re.Match[str]], str]]]:
    def kind(name: str) -> Callable[[re.Match[str]], str]:
        return lambda m: tokens.token(name, m.group())

    return [
        (EMAIL_RE, kind("email")),
        (PNR_RE, _pnr_or_id(tokens)),
        (LONG_DIGITS_RE, kind("id")),
        (PHONE_RE, kind("phone")),
        (STREET_RE, kind("address")),
        (POSTCODE_RE, kind("address")),
        (_name_re(), kind("name")),
    ]


def mask(text: str) -> MaskResult:
    """Return masked text and counts per kind. Order matters: emails and ids before phones."""
    tokens = _Tokens()
    out = text
    for pattern, sub in _steps(tokens):
        out = pattern.sub(sub, out)
    return MaskResult(text=out, counts=dict(tokens.counts))


def find_pii(text: str) -> dict[str, int]:
    """Kinds and counts of PII left in ``text``. Tokens like ``[NAME-1]`` are not PII."""
    return mask(TOKEN_RE.sub(" ", text)).counts
