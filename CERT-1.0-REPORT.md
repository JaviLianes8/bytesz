# bytesz 1.0.0 certification report

Reviewed revision: `3df1dd9832e00956b501d4be339aebca2407e63b`. This report is excluded from both release archives.

## Final scorecard

| Item | Verdict | Evidence |
| --- | --- | --- |
| 1 | PASS | 15 public names, signatures, exception hierarchy and constants match 0.2.0; changes in input validation and diagnostics are documented in CHANGELOG. |
| 2 | PASS | Exact exports checked. README and GUIDE examples import only public names. |
| 3 | PASS | 24 public doctests, 30 README/GUIDE Python examples and ten CLI examples all executed. |
| 4 | PASS | Source and source/test/script strict typing exit 0. The installed wheel includes py.typed. |
| 5 | PASS | Typed bounded diagnostics preserve explicit exception metadata without putting rejected values in messages. Includes malformed Unicode units and ambiguous versus canonical units. |
| 6 | PASS | Full suite covers parsing, exact conversions, bits and bytes, SI/IEC, formatting, rounding, numeric bounds, public errors and installed CLI. |
| 7 | PASS | Four primary snapshots match pinned lengths and SHA-256. Independent arithmetic and live GNU 9.7 results below; live refetch comparisons do not substitute for archive hashes. |
| 8 | PASS | Fresh external wheel and sdist installs; actual PyPI 0.2.0 to 1.0.0 upgrade and both CLI entrypoints tested. |
| 9 | PASS | 16,000 independent input checks and 3,000 no-echo rejections, digit limit, real closed pipes and scaling through 1 MiB. |
| 10 | PASS | Seven native Windows builds, 209/0 on each; Windows 3.14.2t was run with the GIL disabled. The Ubuntu 3.14.4 suite did not complete: 207 passed and two installation tests failed because the interpreter lacks `ensurepip`. External installation and upgrade passed separately. |
| 11 | PASS | Strict Twine exit 0 for both exact archives; README/GUIDE, links and examples verified. |
| 12 | PASS | Dated 1.0.0 changelog with accepted forms and migration notes. |
| 13 | PASS | Version 1.0.0, Production/Stable, Python 3.10–3.14, MIT, project URLs, keywords, zero runtime dependencies. |
| 14 | PASS | 20 verified wheel RECORD entries; 23 sdist files match independently rebuilt extracted payloads. License and typing marker included; no trace of downloaded upstream copies or scratch files. |
| 15 | PASS | Ruff format and lint, strict mypy and pytest each exited 0 separately. Strict test/script typing also passed. All source modules are at or below 185 lines. |
| 16 | PASS | A separate reviewer checked the exact revision and artifacts against the checklist. No product findings remain. |
| 17 | Ready | Release branch `release/1.0.0`; tree and history checks clean. Merge and distribution are recorded separately. |
| 18 | PASS | 19 changes failed individually in the expected named tests; baseline and restoration passed. |
| 19 | PASS | A through E executed independently on this same revision. |

## Windows interpreter matrix

| CPython | Passed | Skipped | Time | Clean wheel, PyPI upgrade and source archive |
| --- | ---: | ---: | ---: | --- |
| 3.10.19 | 209 | 0 | 51.88 s | PASS |
| 3.11.9 | 209 | 0 | 52.61 s | PASS |
| 3.12.12 | 209 | 0 | 59.61 s | PASS |
| 3.13.2 | 209 | 0 | 46.55 s | PASS |
| 3.13.17 | 209 | 0 | 39.33 s | PASS |
| 3.14.2 | 209 | 0 | 46.40 s | PASS |
| 3.14.2t (GIL disabled) | 209 | 0 | 61.80 s | PASS |

### Ubuntu 3.14.4 (WSL)

The unmodified suite ran against the same audited wheel and GNU 9.7. It passed
207 tests; the clean-install and upgrade tests could not create their nested
standard-library virtual environments because Ubuntu's Python lacks `ensurepip`.
A separate scratch environment bootstrapped with PyPA virtualenv installed the
actual 0.2.0 wheel from PyPI, upgraded to the audited 1.0.0 wheel, and reproduced
the consumer output through both CLI entry points. This verifies the upgrade but
does not turn the two suite failures into passes.

## Independent checks

| Lens | Verdict | Evidence |
| --- | --- | --- |
| A | PASS | 24 doctests, 30 Python examples, ten CLI checks and six special controls; ambiguity and canonical forms distinguished in the guide. |
| B | PASS | 28,688 exact comparisons, including 3,696 negative auto-scaling boundary checks, with no discrepancy; GNU comparison and provenance recorded separately below. |
| C | PASS | 16,000 independent exact cases, 3,000 synthetic rejects with no echo, 10,000-digit limit, seven CLI failures, BOM/CRLF and a real closed pipe; measured 32 KiB through 1 MiB. |
| D | PASS | Identical expanded wheel/sdist payloads, fresh install and real upgrade, both launchers, 32 outputs and 16 closed pipes. All seven Windows logs were checked independently. |
| E | PASS | All fifteen blind mutations detected by named tests; 130 tests passed before and after. Signed carry and regional decimal behavior both caught. |

## Distribution hashes

- Wheel: `b36ae768f3a712777f5018058da04c84e8e4205172a4fa0b84034a9f5cb81f3a`.
- Sdist: `0dea73b635799cee053c397eb011e56fd1031d3cf212bf32e2c58ba83401c47d`.
- PyPI 0.2.0 wheel used for the upgrade: `58f49ab9430c68f7459de45176ba8d42762771ebc696b3c4ec5cae6555cff1c6`.

## Reference and scanner evidence

The four reference snapshots named in `data/upstream/MANIFEST.json` were downloaded
on 2026-12-10 and verified against their recorded lengths and SHA-256 digests.
NIST's comparison examples and BIPM's ronna/quetta table are extracted from those
snapshots. The IEC catalogue verifies the edition; the GNU 9.7 source and an actual
GNU 9.7 executable corroborate the new larger binary suffix powers. No fixture
tables or third-party source files are shipped.

Independent refetches of NIST, BIPM and IEC returned HTML with different
instrumentation or session material, but the reviewed visible reference text and
table values agreed. That is a semantic comparison, not a byte-hash match. The
pinned GNU 9.7 source matched exactly. NIST's table is not used as evidence for
prefixes beyond its published range.

The independent arithmetic oracle agreed on 23,144 cases. A separate GNU 9.7
comparison agreed on 414 of 420 cases. The six remaining cases were exact IEC
multiples around 2**80 where GNU's floating-point implementation rounds up under
a directed mode; exact rational scaling agrees with the package there.

The malformed suffix after a run of spaces took 0.093 seconds at 4000 spaces and
0.371 seconds at 8000 on the baseline. The deterministic scanner handled the same
two inputs in approximately 0.00002 seconds each on the test PC. A contract also
checks acceptance of a valid suffix and rejection of an invalid suffix after a
larger whitespace run without backtracking.

## Build and contract evidence

Reviewed source and artifacts: 3df1dd9832e00956b501d4be339aebca2407e63b.

CPython 3.13.17 source suite: 209 passed in 48.45s, with no skips.
Format, lint, source mypy, source/test/script mypy and pytest each exited zero.
The suite includes installed consumers, both real CLI entry points and closed pipes.
The live upgrade fetched PyPI 0.2.0 without a cache, installed it, captured both
byte and bit consumer outputs, upgraded to the built 1.0.0 wheel and checked the
same results. The wheel rebuilt byte for byte and had 20 verified RECORD entries.
The source archive rebuilt byte for byte and had 23 regular files. It excludes
the release report, upstream copies and test artifacts. Compared with the
previous review round, only GUIDE content changed, plus line-ending normalization
in the included build ignore configuration. The wheel did not change.

## Deliberate mutations (item 18)

Each change was applied and restored separately. The selected contracts passed
before and after the replay; all 19 changes triggered a failing contract.

| ID | Deliberate bug | Contract that failed |
| --- | --- | --- |
| M01 | ignore the input digit limit | `tests/test_safe_inputs.py::test_oversized_numeric_fields_and_precision_fail_before_conversion` |
| M02 | construct an unbounded formatting precision | `tests/test_safe_inputs.py::test_oversized_numeric_fields_and_precision_fail_before_conversion` |
| M03 | call a substituted integer conversion hook | `tests/test_safe_inputs.py::test_only_the_input_value_not_subclass_hooks_is_used` |
| M04 | scale a binary unit with the decimal base | `tests/test_sources.py::test_nist_examples[MiB]` |
| M05 | omit the unit multiplier | `tests/test_safe_inputs.py::test_only_the_input_value_not_subclass_hooks_is_used` |
| M06 | quote the rejected input | `tests/test_safe_inputs.py::test_typed_errors_keep_explicit_metadata_but_do_not_repeat_it` |
| M07 | allow an explicit sign without opt-in | `tests/test_parse_options.py::test_signed_values` |
| M08 | round fractions when no rounding was requested | `tests/test_parse_options.py::test_without_rounding_fractions_raise_a_typed_error` |
| M09 | drop requested trailing zeros | `tests/test_format_options.py::test_trailing_zeros_and_separators` |
| M10 | suppress unit carry | `tests/test_format_options.py::test_carry_to_next_iec_unit` |
| M11 | ignore forced suffix exponent | `tests/test_format_options.py::test_forced_unit` |
| M12 | use Python's bounded integer text parser | `tests/test_safe_inputs.py::test_cli_can_read_and_write_integers_above_python_string_conversion_limit` |
| M13 | select the next field | `tests/test_cli.py::test_field_keeps_the_rest` |
| M14 | leave help and version unflushed | `tests/test_safe_inputs.py::test_header_paths_return_one_for_closed_output` |
| M15 | accept non-ASCII lookalike units into the unit grammar | `tests/test_safe_inputs.py::test_invalid_grammar_is_not_a_unit_error` |
| M16 | pass the locale comma to Decimal | `tests/test_parse_options.py::test_comma_decimal_point` |
| M17 | drop exact conversion scaling | `tests/test_bits_convert.py::test_convert_is_exact` |
| M18 | reverse midpoint rounding | `tests/test_format_options.py::test_rounding_modes_on_a_tie` |
| M19 | drop rounding carry for negative sizes | `tests/test_format_options.py::test_rounding_carries_negative_counts_by_magnitude` |
