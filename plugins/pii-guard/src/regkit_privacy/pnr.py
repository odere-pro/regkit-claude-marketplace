"""Swedish personal identity numbers (personnummer) and coordination numbers (samordningsnummer).

A number is valid when its date can exist (day + 60 for coordination numbers) and the last digit
passes the Luhn check over the 10-digit form YYMMDDNNNC. Accepted forms: 10 or 12 digits, with an
optional `-` or `+` before the last four, and no digit directly before or after.
"""

from __future__ import annotations

import re

PNR_RE = re.compile(r"(?<!\d)(?:\d{2})?(\d{6})[-+]?(\d{4})(?!\d)")
COORDINATION_OFFSET = 60


def luhn_ok(digits: str) -> bool:
    """Luhn check over a 10-digit string."""
    total = 0
    for i, ch in enumerate(digits):
        n = int(ch) * (2 if i % 2 == 0 else 1)
        total += n - 9 if n > 9 else n
    return total % 10 == 0


def with_check_digit(nine: str) -> str:
    """Append the Luhn check digit to 9 digits. Used to build synthetic test numbers."""
    return next(nine + d for d in "0123456789" if luhn_ok(nine + d))


def _date_ok(yymmdd: str) -> bool:
    month, day = int(yymmdd[2:4]), int(yymmdd[4:6])
    if day > COORDINATION_OFFSET:
        day -= COORDINATION_OFFSET
    return 1 <= month <= 12 and 1 <= day <= 31


def is_valid_pnr(text: str) -> bool:
    """True when the whole of ``text`` is one valid number in any accepted format."""
    m = PNR_RE.fullmatch(text.strip())
    return m is not None and _valid_parts(m.group(1), m.group(2))


def _valid_parts(date6: str, last4: str) -> bool:
    return _date_ok(date6) and luhn_ok(date6 + last4)
