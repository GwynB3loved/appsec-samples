# Parity report mutants

Each operator script copies `parity/parity.py` to `tmp/` with exactly one deliberate bug. It changes one exact piece of source text that must occur once, and refuses to run otherwise. The source file is never changed.

`manifest.json` freezes the tool digest, the two golden digests and each operator's digest. The runner stops if any of them changed.

A mutant counts as caught only when its own test fails with an `AssertionError` whose message carries its own requirement label. Errors, skips and timeouts never count. Before each mutant, the runner runs both test files, `parity/test_parity.py` and `parity/test_expected_fail_pending.py`, against a clean copy of the tool and requires exactly 22 tests, all passing. After the own test, it runs the same two files against the mutant and records the result; that run must also count exactly 22 tests, or the runner stops.

| Id | Requirement | Deliberate bug | Own test | Result (7 Dec 2026) |
| --- | --- | --- | --- | --- |
| M-01 | R-04 | skip counts as pass | test_R04_skip_is_not_pass | caught |
| M-02 | R-05 | missing green test counts as a match | test_R05_missing_is_not_run | caught |
| M-03 | R-06 | id comparison ignores case | test_R06_exact_ids | caught |
| M-04 | R-01 | error gives pass | test_R01_testsuites_verdicts | caught |
| M-05 | R-02 | nested suites are not read | test_R02_bare_and_nested_suites | caught |
| M-06 | R-03 | only first folder file is read | test_R03_folder_files | caught |
| M-07 | R-07 | only first claim id decides | test_R07_many_ids_order | caught |
| M-08 | R-08 | duplicate check removed | test_R08_duplicate_refusal | caught |
| M-09 | R-09 | declaration check removed | test_R09_xml_safety | caught |
| M-10 | R-10 | unknown children ignored | test_R10_unknown_child_refusal | caught |
| M-11 | R-11 | empty green twin accepted | test_R11_twin_map_rules | caught |
| M-12 | R-12 | every blue-only says stays blue | test_R12_blue_only_status | caught |
| M-13 | R-13 | in-scope blue-only is not a blocker | test_R13_parity_and_blockers | caught |
| M-14 | R-14 | exit 1 on a mismatch | test_R14_report_only_exit | caught |
| M-15 | R-15 | image column shows green runner | test_R15_run_record | caught |
| M-16 | R-16 | void counts as killed | test_R16_kill_sets | caught |
| M-17 | R-17 | tree and image check removed | test_R17_kill_matrix_same_run | caught |
| M-18 | R-18 | rows keep map order | test_R18_markdown_golden | caught |
| M-19 | R-19 | twin count includes expected-fail | test_R19_json_golden_and_counts | caught |
| M-20 | R-20 | existing output overwritten | test_R20_no_overwrite_and_cleanup | caught |
| M-21 | R-21 | input name shows full path | test_R21_input_names_no_paths | caught |

Caught: 21 of 21.

## Run them

From the `parity-report/` folder. The runner requires `TMPDIR` to be exactly `tmp/scratch` in this folder, so that every mutant copy stays inside `tmp/`:

```sh
mkdir -p tmp/scratch
TMPDIR="$PWD/tmp/scratch" python3 -I -B mutants/run_mutants.py
```

It prints one line per mutant and writes the full results to `tmp/mutant-results.json`. It takes a few minutes. Delete the `tmp/` folder when you have read the results.

To try one mutant by hand:

```sh
mkdir -p tmp/scratch
python3 -I -B mutants/M-01.py
TMPDIR="$PWD/tmp/scratch" PARITY_TOOL="$PWD/tmp/M-01-parity.py" \
  python3 -I -B parity/test_parity.py ParityTests.test_R04_skip_is_not_pass
```

The test fails with an assertion error whose message carries `[R-04] a skip is never a pass`. Delete the `tmp/` folder afterwards.
