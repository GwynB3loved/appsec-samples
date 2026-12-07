"""M-06: only first folder file is read; own requirement R-03."""
from pathlib import Path
import sys

TARGET = 'paths.extend(files)'
REPLACEMENT = 'paths.extend(files[:1])'


def main():
    out = Path(__file__).resolve().parents[1]
    source = (out / "parity" / "parity.py").read_text(encoding="utf-8")
    if source.count(TARGET) != 1:
        sys.stderr.write("operator: refused target_count\n")
        return 2
    destination = out / "tmp" / "M-06-parity.py"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(source.replace(TARGET, REPLACEMENT, 1), encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
