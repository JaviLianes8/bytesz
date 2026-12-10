"""Helpers for the command line: input lines, usage checks, wording, closed pipes."""

from __future__ import annotations

import argparse
import errno
import io
import os
import re
import sys
from collections.abc import Generator, Iterator, Sequence
from contextlib import contextmanager
from typing import TYPE_CHECKING, Final, NoReturn, TextIO

from ._checks import MAX_PRECISION

if TYPE_CHECKING:
    from _typeshed import SupportsWrite

from ._units import IEC_BIT_SUFFIXES, IEC_SUFFIXES, SI_BIT_SUFFIXES, SI_SUFFIXES

INTEGER: Final = re.compile(r"[+-]?[0-9]+")

_UNITS: Final[dict[tuple[bool, str | None], tuple[str, ...]]] = {
    (False, "iec"): IEC_SUFFIXES,
    (False, "si"): SI_SUFFIXES,
    (False, None): IEC_SUFFIXES + SI_SUFFIXES[1:],
    (True, "iec"): IEC_BIT_SUFFIXES,
    (True, "si"): SI_BIT_SUFFIXES,
    (True, None): IEC_BIT_SUFFIXES + SI_BIT_SUFFIXES[1:],
}

# Library messages name keyword arguments; the command line names flags.
_CLI_WORDS: Final = (
    ("signed=True", "--signed"),
    ("legacy=True", "--legacy"),
    ("system='si'", "--system si"),
    ("system='iec'", "--system iec"),
    ("system is 'si'", "--system is si"),
    ("system is 'iec'", "--system is iec"),
    ("use parse_bits for bits", "add --bits for bits"),
    ("see parse_bits", "see --bits"),
    ("use parse for bytes", "drop --bits for bytes"),
)


_OPTION_NAME = re.compile(r"argument (--field|--precision|--system|--rounding|--decimal-point):")


class Parser(argparse.ArgumentParser):
    def error(self, message: str) -> NoReturn:
        if message.startswith(
            (
                "--unit is not one of:",
                "--field must be ",
                "--precision must be ",
                "--legacy cannot be ",
            )
        ):
            super().error(message)
        match = _OPTION_NAME.match(message)
        if match:
            super().error(f"invalid value for {match[1]}; use --help for usage")
        super().error("invalid arguments; use --help for usage")

    def _print_message(self, message: str, file: SupportsWrite[str] | None = None) -> None:
        if message and file is not None and file is sys.stdout:
            file.write(message)
        else:
            super()._print_message(message, file)


@contextmanager
def _records(stdin: TextIO) -> Iterator[TextIO]:
    binary = getattr(stdin, "buffer", None)
    if binary is None:
        yield stdin
        return
    stream = io.TextIOWrapper(binary, encoding="utf-8")
    try:
        yield stream
    finally:
        stream.detach()


def inputs(values: Sequence[str], stdin: TextIO) -> Generator[str, None, None]:
    """Yield the argument values, or each stdin line without its line end or a BOM."""
    if values:
        yield from values
        return
    with _records(stdin) as stream:
        for number, line in enumerate(stream):
            yield (line.removeprefix("\ufeff") if number == 0 else line).rstrip("\r\n")


def cli_words(message: str) -> str:
    """Say option names the way the command line spells them."""
    for api, flag in _CLI_WORDS:
        message = message.replace(api, flag)
    return message


def check_usage(parser: argparse.ArgumentParser, args: argparse.Namespace) -> None:
    """Reject bad option values as usage errors (exit status 2)."""
    if args.field is not None and args.field < 1:
        parser.error("--field must be 1 or more")
    if args.command != "format":
        if args.bits and args.legacy:
            parser.error("--legacy cannot be used with --bits")
        return
    if not 0 <= args.precision <= MAX_PRECISION:
        parser.error("--precision must be an integer from 0 to 10000")
    units = _UNITS[(args.bits, args.system)]
    if args.unit is not None and args.unit not in units:
        parser.error(f"--unit is not one of: {', '.join(units)}")


def stop_on_closed_pipe(error: OSError) -> int:
    """Stop quietly when the reader went away (``| head``), as Python's docs advise."""
    if not isinstance(error, BrokenPipeError) and error.errno not in (errno.EPIPE, errno.EINVAL):
        raise error
    try:
        descriptor = sys.stdout.fileno()
    except (AttributeError, io.UnsupportedOperation, ValueError):
        sys.stdout = io.StringIO()
    else:
        with open(os.devnull, "wb") as sink:
            os.dup2(sink.fileno(), descriptor)
    return 1
