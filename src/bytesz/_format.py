"""Render an exact integer number of bytes (or bits) as a human readable size."""

from __future__ import annotations

from decimal import Decimal, localcontext

from ._checks import count_value, plain_text, precision_value, require_bool
from ._errors import InvalidSizeError, SystemMismatchError, UnknownUnitError
from ._types import (
    Rounding,
    System,
    decimal_mark,
    digit_count,
    exact_context,
    rounding_mode,
    system_name,
)
from ._units import (
    IEC_BASE,
    IEC_BIT_SUFFIXES,
    IEC_SUFFIXES,
    SI_BASE,
    SI_BIT_SUFFIXES,
    SI_SUFFIXES,
)


def _table(system: str | None, bits: bool, unit: str | None) -> tuple[str, int, tuple[str, ...]]:
    """Pick the system (inferred from ``unit`` when not given), its base and suffixes."""
    iec = IEC_BIT_SUFFIXES if bits else IEC_SUFFIXES
    si = SI_BIT_SUFFIXES if bits else SI_SUFFIXES
    if unit is not None:
        if unit not in iec and unit not in si:
            kind = "bit" if bits else "size"
            raise UnknownUnitError(f"unknown {kind} unit", unit=unit)
        owner = "iec" if unit in iec else "si"
        if system is None or unit in (iec if system == "iec" else si):
            system = system or owner
        else:
            name = "an IEC" if owner == "iec" else "an SI"
            raise SystemMismatchError(
                f"the selected unit is {name} unit but system is {system!r}", unit=unit
            )
    if system == "si":
        return "si", SI_BASE, si
    return "iec", IEC_BASE, iec


def _exact(count: int, base: int, exponent: int) -> Decimal:
    """Return count / base**exponent exactly; every such quotient terminates."""
    with localcontext(exact_context(digit_count(count) + 10 * exponent + 2)):
        return Decimal(count) / (Decimal(base) ** exponent)


def _check_count(count: object, signed: bool) -> int:
    require_bool(signed, "signed")
    number = count_value(count)
    if number < 0 and not signed:
        raise InvalidSizeError("count must not be negative; pass signed=True to allow it")
    return number


def _text(value: Decimal, trailing_zeros: bool, decimal_point: str) -> str:
    """Render a decimal without exponent notation, optionally trimming zeros."""
    text = f"{value:f}"
    if not trailing_zeros and "." in text:
        text = text.rstrip("0").rstrip(".")
    if text.lstrip("-").strip("0.") == "":
        text = text.lstrip("-")  # never print "-0"
    return text.replace(".", decimal_point)


def _render(
    count: int,
    *,
    bits: bool,
    system: str | None,
    precision: int,
    rounding: str,
    unit: str | None,
    trailing_zeros: bool,
    decimal_point: str,
    separator: str,
) -> str:
    system = system_name(system)
    if unit is not None:
        unit = plain_text(unit)
        if unit is None:
            raise UnknownUnitError("unit must be a string")
    _, base, suffixes = _table(system, bits, unit)
    precision = precision_value(precision)
    mode = rounding_mode(rounding)
    decimal_point = decimal_mark(decimal_point)
    require_bool(trailing_zeros, "trailing_zeros")
    joiner = plain_text(separator)
    if joiner is None:
        raise ValueError("separator must be a string")
    step = Decimal((0, (1,), -precision))

    if unit is not None:
        exponent = suffixes.index(unit)
    else:
        exponent = 0
        magnitude = abs(count)
        while exponent < len(suffixes) - 1 and base ** (exponent + 1) <= magnitude:
            exponent += 1

    while True:
        scaled = _exact(count, base, exponent)
        with localcontext(exact_context(digit_count(count) + precision + 2)):
            rounded = scaled.quantize(step, rounding=mode)
            reached = rounded.copy_abs() >= base
        # Carry: 1023.999 KiB rounds to 1024.00 KiB, which is 1 MiB.
        if unit is None and reached and exponent < len(suffixes) - 1:
            exponent += 1
            continue
        break
    return f"{_text(rounded, trailing_zeros, decimal_point)}{joiner}{suffixes[exponent]}"


def format(
    count: int,
    *,
    system: System | None = None,
    precision: int = 2,
    rounding: Rounding = "half-up",
    unit: str | None = None,
    signed: bool = False,
    trailing_zeros: bool = False,
    decimal_point: str = ".",
    separator: str = " ",
) -> str:
    """Convert a byte count into a human size such as "1.5 KiB".

    ``system`` is "iec" (1024 based: KiB, MiB ... QiB) or "si" (1000 based: kB,
    MB ... QB); when omitted it follows ``unit`` if one is given, else "iec".
    The largest unit that keeps the number at or above one is chosen, the value
    is rounded to ``precision`` decimals with ``rounding``, and if the rounded
    value reaches the next unit it carries over (1048575 is "1 MiB", not
    "1024 KiB"). Precision can range from 0 to 10000. Trailing zeros are dropped
    unless ``trailing_zeros`` is true.

    ``unit`` forces one unit, such as "MiB" or "kB", with no carry; a unit from
    the other system than an explicit ``system`` raises SystemMismatchError.
    ``signed`` allows negative counts. ``decimal_point`` is "." or ",".
    ``separator`` goes between number and unit (" " by default, "" for "1.5KiB").

    >>> format(1572864)
    '1.5 MiB'
    >>> format(1234567, system="si")
    '1.23 MB'
    >>> format(1048575)
    '1 MiB'
    >>> format(1536, unit="B")
    '1536 B'
    """
    return _render(
        _check_count(count, signed),
        bits=False,
        system=system,
        precision=precision,
        rounding=rounding,
        unit=unit,
        trailing_zeros=trailing_zeros,
        decimal_point=decimal_point,
        separator=separator,
    )
