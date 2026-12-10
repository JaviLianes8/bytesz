"""The declared API and its examples are runnable with ordinary doctest."""

from __future__ import annotations

import doctest
from decimal import Decimal

import bytesz


def test_module_examples_and_export_list() -> None:
    failure, attempted = doctest.testmod(bytesz)
    assert failure == 0
    assert attempted >= 5
    assert {name for name in vars(bytesz) if not name.startswith("_")} == set(bytesz.__all__)


def test_functions_and_exception_examples() -> None:
    finder = doctest.DocTestFinder(recurse=False)
    runner = doctest.DocTestRunner()
    context = {**vars(bytesz), "Decimal": Decimal}
    for name in bytesz.__all__:
        if name in {"IEC_SUFFIXES", "SI_SUFFIXES", "Rounding", "System"}:
            continue
        tests = finder.find(getattr(bytesz, name), name=name, globs=context)
        assert len(tests) == 1 and tests[0].examples
        runner.run(tests[0])
    result = runner.summarize()
    assert result.failed == 0
    assert result.attempted >= 15
