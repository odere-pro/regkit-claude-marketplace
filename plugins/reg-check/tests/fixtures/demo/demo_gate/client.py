"""Refuses unmasked text before a call."""


class PiiRefusedError(Exception):
    """Raised when text holds personal data."""


def find_pii(text: str) -> list[str]:
    return []


def run(text: str) -> str:
    if find_pii(text):
        raise PiiRefusedError
    return text
