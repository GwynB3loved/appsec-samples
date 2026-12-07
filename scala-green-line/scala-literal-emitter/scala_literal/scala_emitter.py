r"""Write Scala 2.13 plain string literals using the encoding rule.

Only exact str values are accepted; other types raise ValueError with
scala_literal_type. Before encoding, reject any U+D800..U+DFFF code point
with scala_lone_surrogate, then forbidden controls with scala_control_character.
Forbidden controls are U+0000..U+001F except backspace, tab, line feed, form feed
and carriage return, and all of U+007F..U+009F.

The result starts and ends with a double quote, without an interpolator prefix
or triple quotes. Escape every quote as \" and every backslash as \\. Write
the five accepted controls as \b, \t, \n, \f and \r, never Unicode escapes.
Write dollars as \u0024 and stars as \u002a, preventing literal dollar signs
and block comment markers. Other U+0020..U+007E characters remain unchanged.
Write U+00A0..U+FFFF as \uXXXX with four lower-case hex digits, and higher
code points as two such UTF-16 surrogate units. The output is printable ASCII.
The function has no file, environment or global-state effects.
"""


def literal(value):
    """Return the plain Scala string literal for value, or raise ValueError."""
    if type(value) is not str:
        raise ValueError("scala_literal_type")
    if any(0xd800 <= ord(char) <= 0xdfff for char in value):
        raise ValueError("scala_lone_surrogate")
    if any((ord(char) < 0x20 and char not in "\b\t\n\f\r")
           or 0x7f <= ord(char) <= 0x9f for char in value):
        raise ValueError("scala_control_character")

    parts = ['"']
    for index, char in enumerate(value):
        codepoint = ord(char)
        if char == '"':
            parts.append('\\"')
        elif char == "\\":
            parts.append("\\\\")
        elif char == "\b":
            parts.append("\\b")
        elif char == "\t":
            parts.append("\\t")
        elif char == "\n":
            parts.append("\\n")
        elif char == "\f":
            parts.append("\\f")
        elif char == "\r":
            parts.append("\\r")
        elif char == "$":
            parts.append("\\u0024")
        elif char == "*":
            parts.append("\\u002a")
        elif codepoint <= 0x7e:
            parts.append(char)
        elif codepoint <= 0xffff:
            parts.append(f"\\u{codepoint:04x}")
        else:
            supplementary = codepoint - 0x10000
            high = 0xd800 + (supplementary >> 10)
            low = 0xdc00 + (supplementary & 0x3ff)
            parts.append(f"\\u{high:04x}\\u{low:04x}")
    parts.append('"')
    return "".join(parts)
