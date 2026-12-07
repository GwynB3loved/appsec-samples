package demo

import org.scalatest.funsuite.AnyFunSuite

// Expected strings use decimal code points from the fixture.
final class ScalaLiteralSpec extends AnyFunSuite {

  private val value_q01: String = "say \"hello\""
  test("E1-quote/q01") {
    assert(value_q01 == new String(Array[Int](115, 97, 121, 32, 34, 104, 101, 108, 108, 111, 34), 0, 11))
  }

  private val value_q02: String = "\""
  test("E1-quote/q02") {
    assert(value_q02 == new String(Array[Int](34), 0, 1))
  }

  private val value_q03: String = "a\"b"
  test("E1-quote/q03") {
    assert(value_q03 == new String(Array[Int](97, 34, 98), 0, 3))
  }

  private val value_b01: String = "C:\\temp\\new"
  test("E2-backslash/b01") {
    assert(value_b01 == new String(Array[Int](67, 58, 92, 116, 101, 109, 112, 92, 110, 101, 119), 0, 11))
  }

  private val value_b02: String = "ends with \\"
  test("E2-backslash/b02") {
    assert(value_b02 == new String(Array[Int](101, 110, 100, 115, 32, 119, 105, 116, 104, 32, 92), 0, 11))
  }

  private val value_b03: String = "\\u0022"
  test("E2-backslash/b03") {
    assert(value_b03 == new String(Array[Int](92, 117, 48, 48, 50, 50), 0, 6))
  }

  private val value_b04: String = "\\\\u0041"
  test("E2-backslash/b04") {
    assert(value_b04 == new String(Array[Int](92, 92, 117, 48, 48, 52, 49), 0, 7))
  }

  private val value_b05: String = "\\uuuu0041"
  test("E2-backslash/b05") {
    assert(value_b05 == new String(Array[Int](92, 117, 117, 117, 117, 48, 48, 52, 49), 0, 9))
  }

  private val value_b06: String = "\\\""
  test("E2-backslash/b06") {
    assert(value_b06 == new String(Array[Int](92, 34), 0, 2))
  }

  private val value_d01: String = "\u0024"
  test("E3-dollar/d01") {
    assert(value_d01 == new String(Array[Int](36), 0, 1))
  }

  private val value_d02: String = "price \u0024amount and \u0024{total}"
  test("E3-dollar/d02") {
    assert(value_d02 == new String(Array[Int](112, 114, 105, 99, 101, 32, 36, 97, 109, 111, 117, 110, 116, 32, 97, 110, 100, 32, 36, 123, 116, 111, 116, 97, 108, 125), 0, 26))
  }

  private val value_d03: String = "\u0024\u0024"
  test("E3-dollar/d03") {
    assert(value_d03 == new String(Array[Int](36, 36), 0, 2))
  }

  private val value_d04: String = "\\\u0024x"
  test("E3-dollar/d04") {
    assert(value_d04 == new String(Array[Int](92, 36, 120), 0, 3))
  }

  private val value_n01: String = "line one\nline two"
  test("E4-newline/n01") {
    assert(value_n01 == new String(Array[Int](108, 105, 110, 101, 32, 111, 110, 101, 10, 108, 105, 110, 101, 32, 116, 119, 111), 0, 17))
  }

  private val value_n02: String = "\n"
  test("E4-newline/n02") {
    assert(value_n02 == new String(Array[Int](10), 0, 1))
  }

  private val value_n03: String = "a\r\nb"
  test("E4-newline/n03") {
    assert(value_n03 == new String(Array[Int](97, 13, 10, 98), 0, 4))
  }

  private val value_n04: String = "a\tb"
  test("E4-newline/n04") {
    assert(value_n04 == new String(Array[Int](97, 9, 98), 0, 3))
  }

  private val value_n05: String = "\b\f"
  test("E4-newline/n05") {
    assert(value_n05 == new String(Array[Int](8, 12), 0, 2))
  }

  private val value_t01: String = "\"\"\""
  test("E5-triple-quote/t01") {
    assert(value_t01 == new String(Array[Int](34, 34, 34), 0, 3))
  }

  private val value_t02: String = "x = \"\"\"raw\"\"\""
  test("E5-triple-quote/t02") {
    assert(value_t02 == new String(Array[Int](120, 32, 61, 32, 34, 34, 34, 114, 97, 119, 34, 34, 34), 0, 13))
  }

  private val value_t03: String = "\"\"\"\"\"\""
  test("E5-triple-quote/t03") {
    assert(value_t03 == new String(Array[Int](34, 34, 34, 34, 34, 34), 0, 6))
  }

  private val value_t04: String = "\"\""
  test("E5-triple-quote/t04") {
    assert(value_t04 == new String(Array[Int](34, 34), 0, 2))
  }

  private val value_c01: String = "\u002a/"
  test("E6-comment-marker/c01") {
    assert(value_c01 == new String(Array[Int](42, 47), 0, 2))
  }

  private val value_c02: String = "/\u002a note \u002a/"
  test("E6-comment-marker/c02") {
    assert(value_c02 == new String(Array[Int](47, 42, 32, 110, 111, 116, 101, 32, 42, 47), 0, 10))
  }

  private val value_c03: String = "/\u002a\u002a doc \u002a/"
  test("E6-comment-marker/c03") {
    assert(value_c03 == new String(Array[Int](47, 42, 42, 32, 100, 111, 99, 32, 42, 47), 0, 10))
  }

  private val value_c04: String = "a\u002ab"
  test("E6-comment-marker/c04") {
    assert(value_c04 == new String(Array[Int](97, 42, 98), 0, 3))
  }

  private val value_u01: String = "caf\u00e9"
  test("E8-non-ascii/u01") {
    assert(value_u01 == new String(Array[Int](99, 97, 102, 233), 0, 4))
  }

  private val value_u02: String = "na\u00efve r\u00e9sum\u00e9"
  test("E8-non-ascii/u02") {
    assert(value_u02 == new String(Array[Int](110, 97, 239, 118, 101, 32, 114, 233, 115, 117, 109, 233), 0, 12))
  }

  private val value_u03: String = "\u2028"
  test("E8-non-ascii/u03") {
    assert(value_u03 == new String(Array[Int](8232), 0, 1))
  }

  private val value_u04: String = "\u00a0"
  test("E8-non-ascii/u04") {
    assert(value_u04 == new String(Array[Int](160), 0, 1))
  }

  private val value_u05: String = "\u00ff\u0100"
  test("E8-non-ascii/u05") {
    assert(value_u05 == new String(Array[Int](255, 256), 0, 2))
  }

  private val value_s01: String = "\ud83d\ude00"
  test("E9-supplementary/s01") {
    assert(value_s01 == new String(Array[Int](128512), 0, 1))
  }

  private val value_s02: String = "\ud834\udd1e"
  test("E9-supplementary/s02") {
    assert(value_s02 == new String(Array[Int](119070), 0, 1))
  }

  private val value_s03: String = "a\ud800\udc00z"
  test("E9-supplementary/s03") {
    assert(value_s03 == new String(Array[Int](97, 65536, 122), 0, 3))
  }

  private val value_p01: String = ""
  test("E12-plain-form/p01") {
    assert(value_p01 == new String(Array[Int](), 0, 0))
  }

  private val value_p02: String = "plain words 123"
  test("E12-plain-form/p02") {
    assert(value_p02 == new String(Array[Int](112, 108, 97, 105, 110, 32, 119, 111, 114, 100, 115, 32, 49, 50, 51), 0, 15))
  }

  private val value_p03: String = "// line comment"
  test("E12-plain-form/p03") {
    assert(value_p03 == new String(Array[Int](47, 47, 32, 108, 105, 110, 101, 32, 99, 111, 109, 109, 101, 110, 116), 0, 15))
  }

  private val value_p04: String = "https://site-1.example.test/a//b"
  test("E12-plain-form/p04") {
    assert(value_p04 == new String(Array[Int](104, 116, 116, 112, 115, 58, 47, 47, 115, 105, 116, 101, 45, 49, 46, 101, 120, 97, 109, 112, 108, 101, 46, 116, 101, 115, 116, 47, 97, 47, 47, 98), 0, 32))
  }

  private val value_p05: String = "s\"x\""
  test("E12-plain-form/p05") {
    assert(value_p05 == new String(Array[Int](115, 34, 120, 34), 0, 4))
  }

  private val value_p06: String = "\"\\\u0024\u002a/\n"
  test("E12-plain-form/p06") {
    assert(value_p06 == new String(Array[Int](34, 92, 36, 42, 47, 10), 0, 6))
  }
}
