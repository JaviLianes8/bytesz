"""Independent values extracted from the fetched NIST, BIPM and GNU references."""

from __future__ import annotations

import hashlib
import json
import os
import re
from functools import cache
from pathlib import Path

import pytest

from bytesz import AmbiguousUnitError, System, format, format_bits, parse, parse_bits

MANIFEST = Path(__file__).resolve().parents[1] / "data" / "upstream" / "MANIFEST.json"
UPSTREAM = Path(os.environ.get("BYTESZ_UPSTREAM", str(MANIFEST.parent)))


@cache
def _source(name: str) -> str:
    path = UPSTREAM / name
    if not path.is_file():
        pytest.skip(f"fetch the pinned reference {name}")
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    body = path.read_bytes()
    assert len(body) == manifest[name]["size"]
    assert hashlib.sha256(body).hexdigest() == manifest[name]["sha256"]
    return body.decode("utf-8")


@pytest.mark.parametrize("unit", ["MiB", "MB", "GiB", "GB", "Kibit", "kbit"])
def test_nist_examples(unit: str) -> None:
    raw = _source("nist-binary.html")
    found = re.search(rf"1 {unit} = [^=]+ = <b>([\s\d]+)(?:B|bit)</b>", raw, flags=re.IGNORECASE)
    assert found, unit
    want = int("".join(found[1].split()))
    system: System = "iec" if unit in ("Kibit", "MiB", "GiB") else "si"
    reader, writer = (parse_bits, format_bits) if unit.endswith("bit") else (parse, format)
    assert reader(f"1 {unit}") == want
    assert writer(want, system=system) == f"1 {unit}"


def test_nist_symbol_is_ki_not_lower_case_ki() -> None:
    raw = _source("nist-binary.html")
    assert re.search(r"\bKi\b", raw)
    assert parse("1 KiB") == 1024
    with pytest.raises(AmbiguousUnitError):
        parse("1 kiB")


@pytest.mark.parametrize("name", ["ronna", "quetta"])
def test_bipm_decimal_prefixes(name: str) -> None:
    html = _source("bipm-prefixes.html")
    found = re.search(
        rf"10<sup>(\d+)</sup></td>\s*<td[^>]*>{name}</td>\s*<td>\s*<h4>([RQ])</h4>",
        html,
    )
    assert found, name
    exponent, prefix = found.groups()
    count = 10 ** int(exponent)
    assert parse(f"1 {prefix}B") == count
    assert format(count, system="si") == f"1 {prefix}B"


@pytest.mark.parametrize("prefix", ["R", "Q"])
def test_new_binary_prefix_powers_against_gnu_source(prefix: str) -> None:
    raw = _source("gnu-numfmt.c")
    found = re.search(rf"case '{prefix}':[^\n]*\n\s*return (\d+);", raw)
    assert found, prefix
    count = 1024 ** int(found[1])
    assert parse(f"1 {prefix}iB") == count
    assert format(count) == f"1 {prefix}iB"


def test_iec_reference_is_the_2025_edition() -> None:
    assert "IEC 80000-13:2025" in _source("iec-catalog.html")
