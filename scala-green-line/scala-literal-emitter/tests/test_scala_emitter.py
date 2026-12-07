"""Fixture tests for the Scala plain string literal encoding rule."""

import json
from pathlib import Path
import re
import unittest

from scala_literal import scala_emitter as S


def _decode(source):
    """Decode the small plain-literal grammar, including UTF-16 pairs."""
    if len(source) < 2 or not source.startswith('"') or not source.endswith('"'):
        raise ValueError("plain literal required")
    simple = {'"': '"', "\\": "\\", "b": "\b", "t": "\t",
              "n": "\n", "f": "\f", "r": "\r"}
    units = []
    index = 1
    end = len(source) - 1
    while index < end:
        char = source[index]
        index += 1
        if char == "\\":
            if index >= end:
                raise ValueError("unfinished escape")
            escape = source[index]
            index += 1
            if escape == "u":
                digits = source[index:index + 4]
                if index + 4 > end or not re.fullmatch(r"[0-9a-f]{4}", digits):
                    raise ValueError("four lower-case hex digits required")
                units.append(int(digits, 16))
                index += 4
            elif escape in simple:
                units.append(ord(simple[escape]))
            else:
                raise ValueError("unknown escape")
        elif char == '"' or not 0x20 <= ord(char) <= 0x7e:
            raise ValueError("raw quote or non-printable ASCII")
        else:
            units.append(ord(char))

    result = []
    index = 0
    while index < len(units):
        unit = units[index]
        index += 1
        if 0xd800 <= unit <= 0xdbff:
            if index >= len(units) or not 0xdc00 <= units[index] <= 0xdfff:
                raise ValueError("unpaired high surrogate")
            result.append(chr(0x10000 + ((unit - 0xd800) << 10)
                              + units[index] - 0xdc00))
            index += 1
        elif 0xdc00 <= unit <= 0xdfff:
            raise ValueError("unpaired low surrogate")
        else:
            result.append(chr(unit))
    return "".join(result)


def _unescaped_quote_pair(source):
    previous_quote = False
    backslashes = 0
    for char in source:
        unescaped_quote = char == '"' and backslashes % 2 == 0
        if previous_quote and unescaped_quote:
            return True
        previous_quote = unescaped_quote
        backslashes = backslashes + 1 if char == "\\" else 0
    return False


class _StringSubclass(str):
    pass


class ScalaEmitterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixture = Path(__file__).parent / "fixtures" / "scala-emitter" / "cases.json"
        cls._rows = json.loads(fixture.read_text(encoding="utf-8"))["rows"]

    def _cases(self, class_name):
        return (row for row in self._rows if row["class"] == class_name)

    def _check(self, row, label):
        message = f'[{label}] {row["id"]}: '
        value = row.get("text", row.get("value"))
        output = None
        outcome = (None, "")
        try:
            output = S.literal(value)
        except Exception as error:
            outcome = (type(error).__name__, str(error))
        expected = ("ValueError", row["error"]) if "error" in row else (None, "")
        self.assertEqual(outcome, expected, message + "exception")
        if "text" in row:
            self.assertEqual([ord(char) for char in value], row["codepoints"],
                             message + "fixture code points")
        if "literal" not in row:
            return None, message
        self.assertEqual(output, row["literal"], message + "exact literal")
        decoded = None
        decode_outcome = (None, "")
        try:
            decoded = _decode(output)
        except Exception as error:
            decode_outcome = (type(error).__name__, str(error))
        self.assertEqual(decode_outcome, (None, ""), message + "decode exception")
        self.assertEqual(decoded, value, message + "round trip")
        self.assertEqual([ord(char) for char in decoded], row["codepoints"],
                         message + "round-trip code points")
        return output, message

    def test_E1_quote(self):
        for row in self._cases("quote"):
            with self.subTest(case=row["id"]):
                self._check(row, "E1-quote")

    def test_E2_backslash(self):
        for row in self._cases("backslash"):
            with self.subTest(case=row["id"]):
                output, message = self._check(row, "E2-backslash")
                if "\\u" in row["text"]:
                    self.assertIn("\\\\u", output, message + "input Unicode escape stays text")

    def test_E3_dollar(self):
        for row in self._cases("dollar"):
            with self.subTest(case=row["id"]):
                output, message = self._check(row, "E3-dollar")
                self.assertNotIn("$", output, message + "no dollar character")

    def test_E4_newline(self):
        for row in self._cases("newline"):
            with self.subTest(case=row["id"]):
                output, message = self._check(row, "E4-newline")
                self.assertTrue(all(ord(char) >= 0x20 for char in output),
                                message + "no raw control character")
                self.assertNotIn("\\u000a", output, message + "no Unicode line feed escape")
                self.assertNotIn("\\u000d", output, message + "no Unicode carriage return escape")

    def test_E5_triple_quote(self):
        for row in self._cases("triple-quote"):
            with self.subTest(case=row["id"]):
                output, message = self._check(row, "E5-triple-quote")
                self.assertFalse(_unescaped_quote_pair(output),
                                 message + "no adjacent unescaped quotes")

    def test_E6_comment_marker(self):
        for row in self._cases("comment-marker"):
            with self.subTest(case=row["id"]):
                output, message = self._check(row, "E6-comment-marker")
                self.assertNotIn("*/", output, message + "no closing block comment marker")
                self.assertNotIn("/*", output, message + "no opening block comment marker")

    def test_E7_control_reject(self):
        for row in self._cases("control-reject"):
            with self.subTest(case=row["id"]):
                self._check(row, "E7-control-reject")

    def test_E8_non_ascii(self):
        for row in self._cases("non-ascii"):
            with self.subTest(case=row["id"]):
                output, message = self._check(row, "E8-non-ascii")
                self.assertTrue(all(0x20 <= ord(char) <= 0x7e for char in output),
                                message + "printable ASCII only")

    def test_E9_supplementary(self):
        for row in self._cases("supplementary"):
            with self.subTest(case=row["id"]):
                output, message = self._check(row, "E9-supplementary")
                # In this class, all escapes are the two units of a surrogate pair.
                tokens = re.findall(r"\\u([0-9a-f]+)", output)
                self.assertEqual(len(tokens), 2 * sum(cp > 0xffff for cp in row["codepoints"]),
                                 message + "two units per supplementary code point")
                self.assertTrue(all(len(token) == 4 for token in tokens),
                                message + "exactly four hex digits per unit")
                pairs = [int(token, 16) for token in tokens]
                decoded = []
                for index in range(0, len(pairs), 2):
                    high, low = pairs[index:index + 2]
                    self.assertTrue(0xd800 <= high <= 0xdbff and 0xdc00 <= low <= 0xdfff,
                                    message + "high and low surrogate ranges")
                    decoded.append(0x10000 + ((high - 0xd800) << 10) + low - 0xdc00)
                self.assertEqual(decoded, [cp for cp in row["codepoints"] if cp > 0xffff],
                                 message + "pair decodes to code point")

    def test_E10_lone_surrogate(self):
        for row in self._cases("lone-surrogate"):
            with self.subTest(case=row["id"]):
                self._check(row, "E10-lone-surrogate")

    def test_E11_type(self):
        rows = list(self._cases("type")) + [
            {"id": "y-bytes", "value": b"plain", "error": "scala_literal_type"},
            {"id": "y-subclass", "value": _StringSubclass("plain"), "error": "scala_literal_type"},
        ]
        for row in rows:
            with self.subTest(case=row["id"]):
                self._check(row, "E11-type")

    def test_E12_plain_form(self):
        for row in self._cases("plain-form"):
            with self.subTest(case=row["id"]):
                output, message = self._check(row, "E12-plain-form")
                self.assertTrue(output.startswith('"'), message + "plain form without prefix")
                self.assertFalse(output.startswith('"""'), message + "not triple quoted")
                self.assertTrue(output.endswith('"'), message + "closing quote")


if __name__ == "__main__":
    unittest.main()
