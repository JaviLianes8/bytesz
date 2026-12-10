from __future__ import annotations

import errno
import io
from typing import cast

import pytest

from bytesz import (
    InvalidSizeError,
    Rounding,
    System,
    UnknownUnitError,
    convert,
    format,
    format_bits,
    parse,
)
from bytesz._cli import main

SECRET = "privatecredential" * 1000


class UnreliableString(str):
    def __repr__(self) -> str:
        raise AssertionError("not a diagnostic hook")

    def __eq__(self, value: object) -> bool:
        raise AssertionError("not a lexical hook")

    def __hash__(self) -> int:
        raise AssertionError("not a lookup hook")

    def strip(self, chars: str | None = None) -> str:
        raise AssertionError("not whitespace from the stored string")


class UnreliableInteger(int):
    def __lt__(self, value: int) -> bool:
        raise AssertionError("not the stored integer")

    def __abs__(self) -> int:
        raise AssertionError("not the stored magnitude")

    def __int__(self) -> int:
        raise AssertionError("not a conversion hook")


def test_only_the_input_value_not_subclass_hooks_is_used() -> None:
    assert (
        parse(UnreliableString(" 1.5 MiB "), system=cast(System, UnreliableString("iec")))
        == 1572864
    )
    assert (
        format(UnreliableInteger(1536), rounding=cast(Rounding, UnreliableString("half-up")))
        == "1.5 KiB"
    )
    assert format_bits(UnreliableInteger(1024), unit=UnreliableString("Kibit")) == "1 Kibit"
    assert convert(UnreliableInteger(1536), UnreliableString("KiB")).as_tuple().digits == (1, 5)


def test_typed_errors_keep_explicit_metadata_but_do_not_repeat_it() -> None:
    with pytest.raises(InvalidSizeError) as malformed:
        parse(SECRET + "!")
    assert malformed.value.text == SECRET + "!"
    assert len(str(malformed.value)) < 100
    with pytest.raises(UnknownUnitError) as unknown:
        parse("1 " + SECRET)
    assert unknown.value.unit == SECRET
    assert len(str(unknown.value)) < 100
    with pytest.raises(ValueError) as option:
        format(1, system=cast(System, UnreliableString(SECRET)))
    assert len(str(option.value)) < 100


def test_wrong_option_types_do_not_invoke_repr_or_hash() -> None:
    with pytest.raises(ValueError, match="rounding"):
        format(1, rounding=cast(Rounding, [SECRET]))
    with pytest.raises(ValueError, match="separator"):
        format(1, separator=cast(str, object()))
    with pytest.raises(UnknownUnitError):
        convert(1, cast(str, [SECRET]))


def test_oversized_numeric_fields_and_precision_fail_before_conversion() -> None:
    with pytest.raises(InvalidSizeError, match="10000"):
        parse("1" * 10001 + " B")
    with pytest.raises(ValueError, match="10000"):
        format(1, precision=10**100, trailing_zeros=True)


def test_cli_values_and_argparse_failures_do_not_echo_inputs(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setattr("sys.stdin", io.StringIO(""))
    assert main(["format", SECRET]) == 1
    assert len(capsys.readouterr().err) < 100
    with pytest.raises(SystemExit) as usage:
        main(["format", "--system", SECRET, "1"])
    assert usage.value.code == 2
    assert SECRET not in capsys.readouterr().err


def test_cli_can_read_and_write_integers_above_python_string_conversion_limit(
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    large = "1" + "0" * 5000
    monkeypatch.setattr("sys.stdin", io.StringIO(""))
    assert main(["format", "--unit", "B", large]) == 0
    assert capsys.readouterr().out == large + " B\n"
    assert main(["parse", large + " B"]) == 0
    assert capsys.readouterr().out == large + "\n"


class BrokenOutput(io.StringIO):
    def flush(self) -> None:
        raise BrokenPipeError(errno.EPIPE, "closed")


@pytest.mark.parametrize("args", [["--help"], ["--version"]])
def test_header_paths_return_one_for_closed_output(
    monkeypatch: pytest.MonkeyPatch, args: list[str]
) -> None:
    monkeypatch.setattr("sys.stdout", BrokenOutput())
    assert main(args) == 1


@pytest.mark.timeout(5)
def test_malformed_suffix_does_not_backtrack_over_whitespace() -> None:
    pad = " " * 120000
    assert parse("1" + pad + "B") == 1
    with pytest.raises(InvalidSizeError) as failure:
        parse("1" + pad + "!")
    assert type(failure.value) is InvalidSizeError


@pytest.mark.parametrize("spelling", ["1e10", "1.2.3", "1 \u039aiB", "1 MiB B", "1 KiB!"])
def test_invalid_grammar_is_not_a_unit_error(spelling: str) -> None:
    with pytest.raises(InvalidSizeError) as failure:
        parse(spelling)
    assert type(failure.value) is InvalidSizeError
