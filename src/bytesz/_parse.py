"""Parse a human readable size into an exact integer number of bytes (or bits)."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from decimal import Decimal, localcontext

from ._checks import plain_text, require_bool
from ._errors import (
    AmbiguousUnitError,
    ByteszError,
    FractionalBytesError,
    InvalidSizeError,
    SystemMismatchError,
    UnknownUnitError,
)
from ._hints import BIT_SYMBOLS, byte_hint
from ._number import numeric_parts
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
    IEC_BARE,
    IEC_BASE,
    IEC_UNITS,
    LEGACY_UNITS,
    SI_BARE_PINNED,
    SI_BASE,
    SI_UNITS,
    UPPER_UNITS,
)


def _factor(
    suffix: str,
    *,
    iec: Mapping[str, int],
    si: Mapping[str, int],
    extra: Mapping[str, int],
    si_pinned: Mapping[str, int],
    upper: set[str] | frozenset[str],
    foreign: Mapping[str, str],
    system: str | None,
    hint: Callable[[str, str | None, bool], str],
) -> int:
    """Return the multiplier for a suffix, honouring an optional pinned system."""
    if suffix == "" or iec.get(suffix) == 0 or si.get(suffix) == 0:
        return 1
    if suffix in extra:
        return int(IEC_BASE ** extra[suffix])
    if suffix in iec:
        if system == "si":
            raise SystemMismatchError("the unit is an IEC unit but system is 'si'", unit=suffix)
        return int(IEC_BASE ** iec[suffix])
    if system == "si" and suffix in si_pinned:
        return int(SI_BASE ** si_pinned[suffix])
    if suffix in si:
        if system == "iec":
            raise SystemMismatchError("the unit is an SI unit but system is 'iec'", unit=suffix)
        return int(SI_BASE ** si[suffix])
    if suffix in foreign:
        raise UnknownUnitError(f"the unit is {foreign[suffix]}", unit=suffix)
    if suffix.upper() in upper:
        reason = hint(suffix, system, bool(extra))
        raise AmbiguousUnitError(f"ambiguous size unit; {reason}", unit=suffix)
    raise UnknownUnitError("unknown size unit", unit=suffix)


def _parse_with(
    text: str,
    *,
    iec: Mapping[str, int],
    si: Mapping[str, int],
    extra: Mapping[str, int],
    si_pinned: Mapping[str, int],
    upper: set[str] | frozenset[str],
    foreign: Mapping[str, str],
    hint: Callable[[str, str | None, bool], str],
    what: str,
    system: str | None,
    rounding: str | None,
    signed: bool,
    decimal_point: str,
) -> int:
    system = system_name(system)
    decimal_point = decimal_mark(decimal_point)
    mode = None if rounding is None else rounding_mode(rounding)
    require_bool(signed, "signed")
    original = plain_text(text)
    if original is None:
        raise TypeError("size must be a str")
    text = original
    sign, number, suffix = numeric_parts(text, decimal_point)
    if sign and not signed:
        raise InvalidSizeError("size has a sign; pass signed=True to allow it", text=text)

    try:
        factor = _factor(
            suffix,
            iec=iec,
            si=si,
            extra=extra,
            si_pinned=si_pinned,
            upper=upper,
            foreign=foreign,
            system=system,
            hint=hint,
        )
    except ByteszError as error:
        error.text = text
        raise

    digits = number.replace(decimal_point, ".")
    with localcontext(exact_context(len(digits) + digit_count(factor) + 2)):
        total = Decimal(digits) * factor
        if sign == "-":
            total = -total
        if total != total.to_integral_value():
            if mode is None:
                raise FractionalBytesError(
                    f"size is not a whole number of {what}", text=text, unit=suffix
                )
            total = total.quantize(Decimal(1), rounding=mode)
    return int(total)


def parse(
    text: str,
    *,
    system: System | None = None,
    rounding: Rounding | None = None,
    signed: bool = False,
    decimal_point: str = ".",
    legacy: bool = False,
) -> int:
    """Convert a human size such as "1.5 MiB" into an exact number of bytes.

    The unit decides the system: IEC suffixes (KiB, MiB ... QiB, or the bare
    Ki, Mi written by ``numfmt --to=iec-i``) use 1024 and SI suffixes (kB, MB ...
    QB) use 1000. A bare number, or "B", is a count of bytes. Units are case
    sensitive: "KB", "Mb" and "kib" raise :class:`AmbiguousUnitError`.

    ``system`` accepts one system only; the other raises
    :class:`SystemMismatchError`. Pinning "si" also accepts bare prefixes such as
    "1.5M" or "2K", as ``numfmt --from=si`` does.

    ``rounding`` rounds a value that is not a whole byte instead of raising
    :class:`FractionalBytesError`. ``signed`` allows a leading "+" or "-".
    ``decimal_point`` is "." or ",". ``legacy`` reads the JEDEC style upper case
    units (KB, MB, GB ... and bare K, M, G) as powers of 1024; "kB" stays 1000.
    A numeric field may have up to 10000 digits, including any fractional digits.

    >>> parse("1.5 MiB")
    1572864
    >>> parse("1.5 MB")
    1500000
    >>> parse("1 MB", legacy=True)
    1048576
    """
    require_bool(legacy, "legacy")
    if legacy and system_name(system) == "si":
        raise ValueError("legacy=True reads units as powers of 1024; it cannot pin system='si'")
    return _parse_with(
        text,
        iec={**IEC_UNITS, **IEC_BARE},
        si=SI_UNITS,
        extra=LEGACY_UNITS if legacy else {},
        si_pinned=SI_BARE_PINNED,
        upper=UPPER_UNITS,
        foreign=BIT_SYMBOLS,
        hint=byte_hint,
        what="bytes",
        system=system,
        rounding=rounding,
        signed=signed,
        decimal_point=decimal_point,
    )
