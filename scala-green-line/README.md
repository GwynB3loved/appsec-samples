# Scala green line: parity report and Scala literal writer

Two small, tested tools for growing a new Scala (ScalaTest) test layer beside an existing, trusted test suite, without letting the new layer decide anything before it has earned it.

Built with AI coding tools under the author's direction, checked by the author.

## The idea: blue stays the gate, green reports only

- **Blue** is the existing test suite (in the fixtures: pytest and Robot Framework JUnit output). Blue decides whether a build passes. That does not change here.
- **Green** is the new Scala layer. It checks the same behavior from the outside, test for test, where a matching blue test exists.
- While green grows, **green only reports**. A green failure never blocks a build, and a green pass never approves one.
- The parity report puts blue and green results side by side, claim by claim, for one run. A full match is evidence for that one run only. Moving the gate from blue to green is a separate decision that a person makes in writing; no tool here makes it.

## Contents

| Folder | What it does | Checks |
| --- | --- | --- |
| [`parity-report/`](parity-report/) | Reads blue and green JUnit XML results, a map of which tests check the same claim, and an optional mutation kill matrix. Writes a Markdown and a JSON parity report. Report only: a mismatch still exits 0. | 22 unittest tests; 21 of 21 mutants caught |
| [`scala-literal-emitter/`](scala-literal-emitter/) | A small Python library that writes any string as a safe Scala 2.13 plain string literal, and a generator that turns the shared test fixture into a ScalaTest suite. | 15 unittest tests; 12 of 12 mutants caught; 40 generated ScalaTest tests |

Both tools use the Python standard library only. Nothing needs to be installed to run their tests. Neither tool opens a network connection.

## Quick start

```sh
# Parity report: 22 tests (the tests need TMPDIR set to an existing folder)
cd parity-report/parity
export TMPDIR="$(mktemp -d)"
python3 -m unittest -v

# Scala literal writer: 15 tests
cd ../../scala-literal-emitter
python3 -m unittest -v
```

Each tool's README explains how to run the tool itself, the mutation checks and (for the literal writer) the ScalaTest suite.

## What is fictional

Everything in the fixtures is made up: project ids (`demo-a`), claim ids (`DA-C1` and so on), test names, finding ids, run digests such as `sha256:1111111111111111`, and every string in the literal writer's fixture. The only host name is `example.test`, a reserved test domain. The green XML fixtures model the shape of ScalaTest per-suite JUnit output; they were written by hand, not produced by a real run.

## How the work was checked

- **Written requirements first.** Each tool has numbered requirements (R-01 to R-21 for the parity report, E1 to E12 for the literal writer). Every test assertion carries its requirement label.
- **Mutation checks.** For every requirement there is a deliberate bug (a "mutant") that breaks exactly that behavior. A mutant counts as caught only when its own labelled test fails with an assertion error. Errors, skips and timeouts never count.
- **Independent review.** A separate AI review pass wrote its own mutants to find behavior the tests did not pin down. One survived the parity report's tests and three survived the literal writer's tests. The reviewer supplied extra tests that catch all four. They are included (`test_expected_fail_pending.py` and `test_scala_emitter_boundaries.py`, labels starting with `C`); the reviewer's own mutants are not published.

### Measured for this edition (7 Dec 2026)

Python 3.14, standard library only, run from a copy of this folder:

| Check | Result |
| --- | --- |
| Parity report: unittest discovery | 22 of 22 pass, 0 failures, 0 errors, 0 skips |
| Parity report: fixture example | Exit 0; output byte-identical to `fixtures/golden/` |
| Parity report: mutation runner | 21 of 21 mutants caught at their own labels |
| Literal writer: unittest discovery | 15 of 15 pass, 0 failures, 0 errors, 0 skips |
| Literal writer: suite generator | Output byte-identical to the shipped `ScalaLiteralSpec.scala` (40 tests) |
| Literal writer: mutation runner | 12 of 12 mutants caught at their own labels |
| Literal writer: generated ScalaTest suite | Compiled and 40 of 40 passed (Scala 2.13.14, ScalaTest 3.2.19, Java 21; offline container, no network) |

## Not in this edition

The green test harness (the piece that runs the Scala suites in a pinned container and collects their JUnit reports) is not included yet. Its runner fix is still open.

## Integrity

`SHA256SUMS` lists every file in this folder except itself. To check, run this from this folder:

```sh
sha256sum -c SHA256SUMS
```

## License

See the LICENSE file at the repository root.
