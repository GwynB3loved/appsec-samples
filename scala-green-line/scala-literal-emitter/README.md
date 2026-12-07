# Scala literal writer

A small Python library that writes any Python string as a safe Scala 2.13 plain string literal, plus a generator that turns the shared test fixture into a ScalaTest suite. Use it when Python code generates Scala test code and the test data must arrive in Scala exactly as it was written.

Built with AI coding tools under the author's direction, checked by the author.

## Why

Generated test code must say exactly what the data says. Quotes, backslashes, dollar signs, comment markers, control characters, `\u` text and characters outside ASCII are the usual places where generated code fails to compile or, worse, compiles and quietly means something else. This library uses one strict encoding rule, so every output is plain printable ASCII and decodes back to the exact input.

## Use

```python
from scala_literal.scala_emitter import literal

literal('say "hi"')          # "say \"hi\""
literal("price $total */")   # "price \u0024total \u002a/"
literal("café 😀")           # "caf\u00e9 \ud83d\ude00"
literal("line1\nline2")      # "line1\nline2"

literal("bell\x07")          # ValueError: scala_control_character
literal("\ud800")            # ValueError: scala_lone_surrogate
literal(b"x")                # ValueError: scala_literal_type
```

## The encoding rule

- Only exact `str` values are accepted. Anything else, including `str` subclasses and `bytes`, raises `ValueError("scala_literal_type")`.
- Before encoding, any code point from U+D800 to U+DFFF raises `ValueError("scala_lone_surrogate")`. Then forbidden control characters raise `ValueError("scala_control_character")`. Forbidden controls are U+0000 to U+001F except backspace, tab, line feed, form feed and carriage return, and all of U+007F to U+009F.
- The result starts and ends with one double quote. It never has an interpolator prefix (such as `s"..."`) and is never triple-quoted.
- A quote becomes `\"` and a backslash becomes `\\`. The five accepted controls become `\b`, `\t`, `\n`, `\f` and `\r`, never Unicode escapes.
- A dollar sign becomes `\u0024` and a star becomes `\u002a`, so the output never contains a literal dollar sign or a block comment marker (`/*` or `*/`).
- Other characters from U+0020 to U+007E stay as they are.
- U+00A0 to U+FFFF become `\uXXXX` with four lower-case hex digits. Higher code points become two such UTF-16 surrogate units.
- The function has no file, environment or global-state effects.

## Layout

| Path | Contents |
| --- | --- |
| `scala_literal/scala_emitter.py` | The library: one function, `literal(value)` |
| `tests/fixtures/scala-emitter/cases.json` | 53 fictional cases in 12 classes: input text, its code points, and either the exact expected literal or the exact expected error |
| `tests/test_scala_emitter.py` | 12 requirement tests (`[E1-quote]` to `[E12-plain-form]`). Each output is decoded again by an independent decoder and compared with the input code points |
| `tests/test_scala_emitter_boundaries.py` | The independent reviewer's addition: U+FFFF, every C1 control up to U+009F, and the order of the two input checks (`[C4-...]` labels) |
| `tools/write_scala_spec.py` | Writes `scala/src/test/scala/demo/ScalaLiteralSpec.scala` from the fixture |
| `scala/` | Maven project for the generated ScalaTest suite (Scala 2.13.14, ScalaTest 3.2.19, Java 21) |
| `mutants/` | 12 mutant descriptions and their notes ([`mutants/MUTANTS.md`](mutants/MUTANTS.md)) |
| `tools/run_mutants.py` | Runs the 15 tests of both test files against each mutant in a temporary copy |

## Run the tests

From this folder:

```sh
python3 -m unittest -v
```

Expected: 15 tests, all passing. Python 3 standard library only.

## The generated ScalaTest suite

The same fixture drives both languages. The generator writes one Scala value per accepted case, using `literal()`, and one ScalaTest test that compares that value with a string built from the fixture's code points. So Scala itself confirms that each literal means exactly the input. The error cases stay Python tests.

```sh
python3 tools/write_scala_spec.py
```

It rewrites `scala/src/test/scala/demo/ScalaLiteralSpec.scala` (40 values and 40 tests). The result is byte-identical to the file in this folder. The generator checks each emitted literal against the fixture before it writes anything.

To compile and run the suite you need Java 21 and Maven, with access to Maven Central for the Scala and ScalaTest packages:

```sh
mvn -f scala/pom.xml test
```

Run for this edition on 7 Dec 2026, offline in a container with no network (Maven 3.9, Java 21): the suite compiled and passed 40 of 40.

## Mutation checks

```sh
python3 tools/run_mutants.py
```

It runs the 15 tests of both test files (the 12 requirement tests and the 3 boundary tests) once on a clean copy, then once per mutant, each in a new temporary folder. A run that does not count exactly 15 tests never counts. It never changes the files in this folder. Expected first line: `baseline passed: 15 tests`. Expected last line: `killed 12 of 12`. See [`mutants/MUTANTS.md`](mutants/MUTANTS.md).

## What is fictional

Every string in the fixture is made up. The one link-like string uses `site-1.example.test`, a reserved test domain.
