"""M-09: declaration check removed; own requirement R-09."""
from pathlib import Path
import sys

TARGET = 'if b"<!DOCTYPE" in data.upper() or b"<!ENTITY" in data.upper():'
REPLACEMENT = 'if False and (b"<!DOCTYPE" in data.upper() or b"<!ENTITY" in data.upper()):'


def main():
    out = Path(__file__).resolve().parents[1]
    source = (out / "parity" / "parity.py").read_text(encoding="utf-8")
    if source.count(TARGET) != 1:
        sys.stderr.write("operator: refused target_count\n")
        return 2
    destination = out / "tmp" / "M-09-parity.py"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(source.replace(TARGET, REPLACEMENT, 1), encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
