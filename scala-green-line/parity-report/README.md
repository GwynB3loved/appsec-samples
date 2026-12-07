# Parity report: blue and green test results side by side

`parity/parity.py` compares the results of two test suites that check the same behavior:

- **blue**, the existing suite that gates the build, and
- **green**, a new Scala (ScalaTest) layer grown beside it.

It reads their JUnit XML results, a *twin map* that says which blue tests and which green tests check the same claim, a *run record* that pins both results to one tree and one system-under-test image, and an optional *kill matrix* from mutation testing. It writes one Markdown report and one JSON report.

Built with AI coding tools under the author's direction, checked by the author.

## Report only

The tool never sets a gate color and never fails a build:

- Exit 0 means both reports were written, even when results differ and parity is incomplete.
- Exit 2 means the input was refused (one line on standard error, no output files left behind). Exit 1 is not used.
- Both reports end with the same fixed sentence: *"This is criterion 1 for one run only; it is not a cutover decision; cutover needs the owner's written approval."* In plain words: a full match is evidence for this one run; switching the gate from blue to green is a separate decision that the project owner makes explicitly, in writing.

**Criterion 1** is met when every in-scope twin claim has the same blue and green verdict (both pass or both fail), no in-scope claim exists only in blue, and at least one in-scope twin exists. Green-only checks and known, expected failures never block it. Mutation kill gaps are shown but do not affect it.

## Run the example

Python 3 standard library only. From the `parity/` folder (both output paths must be new):

```sh
python3 -I -B parity.py --blue fixtures/blue --green fixtures/green \
  --twin-map fixtures/twin-map.json --run-record fixtures/run-record.json \
  --kill-matrix fixtures/kill-matrix.json \
  --out-md ../demo-parity.md --out-json ../demo-parity.json
```

The two outputs are byte-identical to `fixtures/golden/parity.md` and `fixtures/golden/parity.json`. The fictional report has 13 rows, 4 matches, 4 blockers, `parity_complete: false` and one kill gap (DA-C1), and still exits 0.

## Run the tests

The tests write temporary files only under `TMPDIR`, which must be set to an existing folder:

```sh
cd parity
export TMPDIR="$(mktemp -d)"
python3 -m unittest -v
```

Expected: 22 tests, all passing.

- `test_parity.py` holds the 21 requirement tests (`[R-01]` to `[R-21]`). They run the tool as a separate process on the fixtures and on small files they write under `TMPDIR`.
- `test_expected_fail_pending.py` is the independent reviewer's addition (`[C2-expected-skip]`): an expected-fail row whose green test is still pending (skipped) must not block criterion 1. It blocks network sockets for the test process and refuses to write outside its temporary folder.
- `PARITY_TOOL` may point the tests at another copy of the tool; the mutation runner uses this.

## Mutation checks

`mutants/` holds 21 small operator scripts (`M-01.py` to `M-21.py`). Each one copies `parity.py` to `tmp/` with exactly one deliberate bug. `mutants/manifest.json` freezes the tool digest, the golden digests, each operator's digest and the requirement it targets. See [`mutants/MUTANTS.md`](mutants/MUTANTS.md) for the list and how to run them.

## Reference

### Inputs

Repeat `--blue` or `--green` for more files or folders. A folder reads its direct `*.xml` files in name order. It does not read subfolders. Leave out `--kill-matrix` to report without kill data.

JUnit may have a `testsuites` root or a bare `testsuite` root. Nested suites count their own direct `testcase` children once. Case ids are `classname::name`; both attributes are required and case matters. A `failure` or `error` child gives fail, then `skipped` gives skip, else pass. The allowed case children are `failure`, `error`, `skipped`, `system-out`, `system-err` and `properties`. XML containing `DOCTYPE` or `ENTITY` declarations, and XML over 20 MiB, is refused before parsing.

The three JSON input formats:

- `scala.twin-map/v1`: `schema`, `project` and `claims`. Each claim has `claim_id`, `title`, `layer`, `in_scope`, `status`, `blue_ids`, `green_ids` and `finding_id`. Optional `expected` and `note` are carried through unchanged. No other keys are allowed.
- `scala.parity-run/v1`: `schema`, `project`, `tree`, `image`, `blue_runner_image` and `green_runner_image`. All are required. Values are nonempty strings of at most 200 characters, without whitespace or control characters. `project` must match the map.
- `scala.kill-matrix/v1`: `schema`, `mutants` and `rows`. Each mutant has `mutant_id` and `seen_by` (`both` or `green`). Each row has `mutant_id`, `mutant_digest`, `tree`, `image`, `color`, `test_id` and `verdict` (`killed`, `survived` or `void`). No other keys are allowed. `tree` and `image` must match the run record. Only `killed` counts.

### Twin map rules

- Layers are `black-box`, `acceptance`, `browser`, `generated`, `unit` and `integration`. Only the first four (outside-in layers) may be in scope; unit and integration tests stay blue.
- `twin` needs both id lists. `blue-only` needs only blue ids. `green-only` needs only green ids.
- `expected-fail` needs green ids and a nonempty `finding_id`; blue ids are allowed. Every other status requires `finding_id: null`.
- Claim ids, and ids within each list, are unique, nonempty and free of control characters.

### Verdicts and blockers

- For a claim with many ids, the verdict order is fail, not_run, skip, pass. A missing id or an empty list gives not_run.
- Match is `yes` only for equal pass or equal fail. Two skips, or two missing results, never match.
- An out-of-scope blue-only claim is shown as `blue-only (stays blue)`.
- In-scope twin mismatches and in-scope blue-only claims block criterion 1. A map with no in-scope twin adds the blocker `no_in_scope_rows`. Green-only and expected-fail claims never block.
- Kill gaps (mutants seen by both colors that blue tests kill and the green twin does not) are shown for twins only.

### Outputs

The Markdown report has a title, a run line, a ten-column table, a summary and the fixed report-limit sentence. Ids within a cell are joined with `<br>`; pipes are escaped as `\|`.

The JSON report uses schema `scala.parity/v1` with this key order: `schema`, `project`, `run`, `inputs`, `rows`, `summary`, `kill_matrix`. `inputs` lists every XML and JSON input by base name with a 16-hex `sha256:` digest. Rows sort by `claim_id` in code-point order. Both files are UTF-8 with LF line ends. No time stamp, machine name or input path is written.

Outputs are opened exclusively: the tool never overwrites a file, output folders must already exist, and a refusal leaves no new output behind.

### Refusal codes

A refusal prints exactly one line, `parity: refused CODE: detail`, and exits 2.

| Code | Reason |
| --- | --- |
| `bad_arguments` | Missing or unknown option, unusable input or output path, or equal output paths |
| `input_missing` | An input path does not exist |
| `empty_folder` | No direct XML file in a folder |
| `bad_json` | A JSON input is not valid JSON (NaN and Infinity are refused) |
| `bad_test_case` | A testcase lacks `classname` or `name` |
| `bad_test_id` | A test id contains a control character |
| `unknown_case_child` | A testcase child is outside the allowlist |
| `xml_declaration_refused` | DOCTYPE or ENTITY bytes, in any letter case |
| `file_too_large` | XML over 20 MiB |
| `xml_not_well_formed` | XML cannot be parsed or has an unsupported root |
| `duplicate_test_id` | An id repeats within one color, including across files |
| `scope_not_allowed` | A unit or integration claim is marked in scope |
| `bad_twin_map` | Twin map schema, keys, types, ids or status rules fail |
| `bad_run_record` | Run record schema, keys or id rules fail |
| `project_mismatch` | Map and run record name different projects |
| `bad_kill_matrix` | Kill matrix schema, keys, ids or row rules fail |
| `kill_matrix_other_run` | Kill matrix tree or image differs from the run record |
| `output_exists` | An output path already exists |

## What is fictional

All claims, names, ids, digests and results in `parity/fixtures/` are made up (see `parity/fixtures/README.md`). The two green XML files model ScalaTest per-suite output by hand. The nested green file is deliberately malformed, to prove that folder inputs do not read subfolders. The only host name is `example.test`.
