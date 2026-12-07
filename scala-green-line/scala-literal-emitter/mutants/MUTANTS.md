# Scala literal writer mutants

Each JSON file removes one feature from `scala_literal/scala_emitter.py`. It names the file, an exact piece of source text (`old`) that must occur once, its replacement (`new`) and the feature it removes. `tools/run_mutants.py` applies each one in a new temporary copy and runs 15 tests: the 12 requirement tests in `tests/test_scala_emitter.py` and the 3 boundary tests in `tests/test_scala_emitter_boundaries.py`. A run that does not count exactly 15 tests is incomplete.

A mutant counts as caught only when the run completes and a failing assertion message carries the mutant's own label. Errors, timeouts and incomplete runs never count.

| Id | Own label | Feature removed | Labels that failed (7 Dec 2026) | Result |
| --- | --- | --- | --- | --- |
| M1-quote | E1-quote | the backslash before a quote | E1, E2, E5, E12 | caught |
| M2-backslash | E2-backslash | the backslash before a backslash | E2, E3, E12 | caught |
| M3-dollar | E3-dollar | the Unicode escape for a dollar sign | E3, E12 | caught |
| M4-newline | E4-newline | the backslash n form for a line feed | E4, E12 | caught |
| M5-triple-quote | E5-triple-quote | the backslash before the second and later quotes in a run | E5 | caught |
| M6-comment-marker | E6-comment-marker | the Unicode escape for a star | E6, E12 | caught |
| M7-control-reject | E7-control-reject | the control character check | E7 | caught |
| M8-non-ascii | E8-non-ascii | the Unicode escape for a BMP non-ASCII character | E8 | caught |
| M9-supplementary | E9-supplementary | the UTF-16 surrogate pair split for a supplementary character | E9 | caught |
| M10-lone-surrogate | E10-lone-surrogate | the lone surrogate check | E10 | caught |
| M11-type | E11-type | the exact string type check | E11 | caught |
| M12-plain-form | E12-plain-form | the plain form, by adding an `s` interpolator prefix | E1 to E6, E8, E9, E12 | caught |

Caught: 12 of 12.

The independent reviewer's three extra tests (`tests/test_scala_emitter_boundaries.py`) close three gaps that these 12 tests left open: the last BMP code point U+FFFF, the upper end of the C1 control range (U+009F), and the rule that the surrogate check runs before the control check. The runner runs them with every mutant. Their labels start with `C4`, not with a mutant's own `E` label, so the table above lists `E` labels only.

Run from the `scala-literal-emitter/` folder:

```sh
python3 tools/run_mutants.py
```
