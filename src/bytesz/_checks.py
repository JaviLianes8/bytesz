"""Validate numeric and textual options without rendering arbitrary values."""

from __future__ import annotations

from typing import Final, cast

from ._errors import InvalidSizeError

MAX_DIGITS: Final = 10000
MAX_PRECISION: Final = 10000


def plain_text(value: object) -> str | None:
    if issubclass(type(value), str):
        return str.__str__(cast(str, value))
    return None


def require_bool(value: object, name: str) -> None:
    if type(value) is not bool:
        raise ValueError(f"{name} must be a bool")


def count_value(value: object) -> int:
    if not issubclass(type(value), int) or type(value) is bool:
        raise InvalidSizeError("count must be an int")
    return int.__int__(cast(int, value))


def precision_value(value: object) -> int:
    if issubclass(type(value), int) and type(value) is not bool:
        number = int.__int__(cast(int, value))
        if 0 <= number <= MAX_PRECISION:
            return number
    raise ValueError("precision must be an integer from 0 to 10000")
