"""Inspect both distributions and exercise isolated installed consumers."""

from __future__ import annotations

import os
import subprocess
import tarfile
import venv
import zipfile
from pathlib import Path

import pytest

PROBE = """
import json
from bytesz import convert, format, format_bits, parse, parse_bits
out = []
for n in (0, 1, 999, 1024, 1048575, 1024**10, -1024, 10**45):
    for system in ("si", "iec"):
        for precision in (0, 2, 110):
            out.append(format(n, system=system, signed=True, precision=precision))
            out.append(format_bits(n, system=system, signed=True, precision=precision))
    out.append(str(convert(n, "QiB")))
for value in ("1 kB", "1.5 MiB", "1 RiB", "+1,5 kB", "-4 KB"):
    kw = dict(signed=True, legacy=value.endswith(" KB"))
    if "," in value:
        kw["decimal_point"] = ","
    out.append(parse(value, **kw))
    out.append(parse_bits("1.5 Kib"))
print(json.dumps(out))
"""


def artifact(key: str) -> Path:
    raw = os.environ.get(key)
    if not raw:
        pytest.skip(f"set {key} to the built archive")
    path = Path(raw).resolve()
    assert path.is_file()
    return path


def test_archives_contain_only_distribution_material() -> None:
    wheel = artifact("BYTESZ_WHEEL")
    sdist = artifact("BYTESZ_SDIST")
    dist_info = "bytesz-1.0.0.dist-info/"
    with zipfile.ZipFile(wheel) as archive:
        names = archive.namelist()
        assert len(names) == len(set(names))
        assert all(n.startswith(("bytesz/", dist_info)) for n in names)
        assert "bytesz/py.typed" in names
        assert dist_info + "licenses/LICENSE" in names
        metadata = archive.read(dist_info + "METADATA").decode()
        assert "Version: 1.0.0" in metadata
        assert "Requires-Python: >=3.10" in metadata
        assert "Development Status :: 5 - Production/Stable" in metadata
        assert all(
            "extra == 'dev'" in line
            for line in metadata.splitlines()
            if line.startswith("Requires-Dist:")
        )
    with tarfile.open(sdist) as archive:
        names = [entry.name for entry in archive.getmembers() if entry.isfile()]
        prefix = "bytesz-1.0.0/"
        assert all(name.startswith(prefix) for name in names)
        entries = [name.removeprefix(prefix) for name in names]
        assert {
            "LICENSE",
            "pyproject.toml",
            "README.md",
            "GUIDE.md",
            "CHANGELOG.md",
            "src/bytesz/py.typed",
        } <= set(entries)
        assert all(
            name.startswith("src/bytesz/")
            or name
            in {
                "LICENSE",
                "pyproject.toml",
                "README.md",
                "GUIDE.md",
                "CHANGELOG.md",
                "CONTRIBUTING.md",
                "PKG-INFO",
                ".gitignore",  # Included by the build backend as configuration.
            }
            for name in entries
        )
        assert all("__pycache__" not in name and not name.endswith(".pyc") for name in entries)


def run(
    command: list[str], cwd: Path, stdin: bytes = b"", status: int = 0
) -> subprocess.CompletedProcess[bytes]:
    env = {key: value for key, value in os.environ.items() if key != "PYTHONPATH"}
    p = subprocess.run(command, cwd=cwd, env=env, input=stdin, capture_output=True, timeout=180)
    assert p.returncode == status, (p.returncode, p.stdout, p.stderr, command)
    return p


@pytest.mark.parametrize("upgrade", [False, True], ids=["clean", "upgrade"])
def test_wheel_and_cli_work_outside_checkout(tmp_path: Path, upgrade: bool) -> None:
    wheel = artifact("BYTESZ_WHEEL")
    if upgrade and os.environ.get("BYTESZ_PYPI") != "1":
        pytest.skip("set BYTESZ_PYPI=1 to fetch and upgrade PyPI 0.2.0")
    env = tmp_path / "consumer"
    venv.EnvBuilder(with_pip=True).create(env)
    command_dir = env / ("Scripts" if os.name == "nt" else "bin")
    python = str(command_dir / ("python.exe" if os.name == "nt" else "python"))
    launcher = str(command_dir / ("bytesz.exe" if os.name == "nt" else "bytesz"))
    before = None
    if upgrade:
        run([python, "-m", "pip", "install", "--no-cache-dir", "bytesz==0.2.0"], tmp_path)
        assert run([launcher, "--version"], tmp_path).stdout.strip() == b"bytesz 0.2.0"
        before = run([python, "-I", "-c", PROBE], tmp_path).stdout
    run([python, "-m", "pip", "install", "--no-index", "--no-deps", str(wheel)], tmp_path)
    run([python, "-m", "pip", "check"], tmp_path)
    after = run([python, "-I", "-c", PROBE], tmp_path).stdout
    assert after and (before is None or before == after)
    installed = (
        "import importlib.resources as r; import bytesz; "
        "assert bytesz.__version__ == '1.0.0'; "
        "assert r.files('bytesz').joinpath('py.typed').is_file(); print(bytesz.__file__)"
    )
    located = run([python, "-I", "-c", installed], tmp_path).stdout.decode().strip()
    assert Path(located).is_relative_to(env) and "site-packages" in located

    for command in ([launcher], [python, "-I", "-m", "bytesz"]):

        def invoke(
            args: list[str], data: bytes = b"", status: int = 0, prefix: list[str] = command
        ) -> bytes:
            p = run([*prefix, *args], tmp_path, data, status)
            assert bool(p.stderr) == bool(status)
            assert b"private-token" not in p.stderr
            return p.stdout.replace(b"\r\n", b"\n")

        assert invoke(["--version"]) == b"bytesz 1.0.0\n"
        assert b"bytesz format 1572864" in invoke(["--help"])
        assert invoke(["format", "1048575"]) == b"1 MiB\n"
        assert invoke(["parse", "--decimal-point", ",", "1,5 kB"]) == b"1500\n"
        assert invoke(["format", "--bits", "1024"]) == b"1 Kibit\n"
        assert invoke(["parse", "--legacy", "4KB"]) == b"4096\n"
        assert invoke(["format", "--field", "1"], b"\xef\xbb\xbf4096\tdata\n") == b"4 KiB\tdata\n"
        assert invoke(["parse"], b"\xff\n", 1) == b""
        assert invoke(["parse", "private-token"], status=1) == b""
        assert invoke(["format", "--system", "private-token", "1"], status=2) == b""

        for args in (["--help"], ["--version"], ["format", "1"]):
            reader, writer = os.pipe()
            os.close(reader)
            try:
                closed = subprocess.run(
                    [*command, *args],
                    cwd=tmp_path,
                    stdout=writer,
                    stderr=subprocess.PIPE,
                    timeout=30,
                    check=False,
                )
            finally:
                os.close(writer)
            assert (closed.returncode, closed.stderr) == (1, b""), args
