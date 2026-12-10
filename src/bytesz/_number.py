"""Scan a decimal field and its ASCII unit suffix in one pass."""

from __future__ import annotations

import re

from ._checks import MAX_DIGITS
from ._errors import InvalidSizeError

_NUMBERS = {
    point: re.compile(rf"([+-]?)([0-9]+(?:{re.escape(point)}[0-9]+)?)") for point in (".", ",")
}


def numeric_parts(text: str, point: str) -> tuple[str, str, str]:
    # Separate the numeric prefix and tail once, avoiding ambiguous whitespace
    # partitions for a malformed suffix.
    stripped = text.strip()
    match = _NUMBERS[point].match(stripped)
    if match is None:
        raise InvalidSizeError("cannot parse size", text=text)
    suffix = stripped[match.end() :].lstrip()
    if suffix and not (suffix.isascii() and suffix.isalpha()):
        raise InvalidSizeError("cannot parse size", text=text)
    sign, number = match.groups()
    if len(number) - number.count(point) > MAX_DIGITS:
        raise InvalidSizeError("size supports at most 10000 digits", text=text)
    return sign, number, suffix
