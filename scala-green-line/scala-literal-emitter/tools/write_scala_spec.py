"""Generate the ScalaTest suite from the shared fixture and the Python library."""

import importlib.util
import json
from pathlib import Path
import re


_OUT = Path(__file__).resolve().parents[1]
_LABELS = {
    "quote": "E1-quote",
    "backslash": "E2-backslash",
    "dollar": "E3-dollar",
    "newline": "E4-newline",
    "triple-quote": "E5-triple-quote",
    "comment-marker": "E6-comment-marker",
    "control-reject": "E7-control-reject",
    "non-ascii": "E8-non-ascii",
    "supplementary": "E9-supplementary",
    "lone-surrogate": "E10-lone-surrogate",
    "type": "E11-type",
    "plain-form": "E12-plain-form",
}


def main():
    module_path = _OUT / "scala_literal/scala_emitter.py"
    spec = importlib.util.spec_from_file_location("_scala_emitter_library", module_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    fixture_path = _OUT / "tests/fixtures/scala-emitter/cases.json"
    fixture = json.loads(fixture_path.read_text(encoding="utf-8"))
    if fixture["schema"] != "demo.scala-literal-cases/v1":
        raise ValueError("unexpected fixture schema")
    lines = ["package demo", "", "import org.scalatest.funsuite.AnyFunSuite", "",
             "// Expected strings use decimal code points from the fixture.",
             "final class ScalaLiteralSpec extends AnyFunSuite {"]
    count = 0
    seen = set()
    for row in fixture["rows"]:
        if "literal" not in row:
            continue
        case_id = row["id"]
        if not re.fullmatch(r"[a-z][0-9]+", case_id) or case_id in seen:
            raise ValueError("invalid or repeated fixture id")
        seen.add(case_id)
        if [ord(char) for char in row["text"]] != row["codepoints"]:
            raise ValueError(case_id + ": code points differ from input")
        emitted = module.literal(row["text"])
        if emitted != row["literal"]:
            raise ValueError(case_id + ": literal differs from fixture")
        points = ", ".join(str(point) for point in row["codepoints"])
        label = _LABELS[row["class"]]
        lines.extend([
            "",
            f"  private val value_{case_id}: String = {emitted}",
            f'  test("{label}/{case_id}") {{',
            f"    assert(value_{case_id} == new String(Array[Int]({points}), 0, {len(row['codepoints'])}))",
            "  }",
        ])
        count += 1
    lines.extend(["}", ""])
    target = _OUT / "scala/src/test/scala/demo/ScalaLiteralSpec.scala"
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines), encoding="ascii", newline="")
    print(f"wrote ScalaLiteralSpec.scala: {count} values and {count} tests")


if __name__ == "__main__":
    main()
