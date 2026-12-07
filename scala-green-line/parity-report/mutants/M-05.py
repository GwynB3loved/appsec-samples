"""M-05: nested suites are not read; own requirement R-02."""
from pathlib import Path
import sys

TARGET = 'for suite in root.iter("testsuite"):'
REPLACEMENT = 'for suite in ([root] if root.tag == "testsuite" else root.findall("testsuite")):'


def main():
    out = Path(__file__).resolve().parents[1]
    source = (out / "parity" / "parity.py").read_text(encoding="utf-8")
    if source.count(TARGET) != 1:
        sys.stderr.write("operator: refused target_count\n")
        return 2
    destination = out / "tmp" / "M-05-parity.py"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(source.replace(TARGET, REPLACEMENT, 1), encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
