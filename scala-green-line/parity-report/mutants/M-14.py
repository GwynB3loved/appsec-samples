"""M-14: exit 1 on a mismatch; own requirement R-14."""
from pathlib import Path
import sys

TARGET = '        return 0\n'
REPLACEMENT = '        return 1 if any(row["match"] == "no" for row in report["rows"]) else 0\n'


def main():
    out = Path(__file__).resolve().parents[1]
    source = (out / "parity" / "parity.py").read_text(encoding="utf-8")
    if source.count(TARGET) != 1:
        sys.stderr.write("operator: refused target_count\n")
        return 2
    destination = out / "tmp" / "M-14-parity.py"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(source.replace(TARGET, REPLACEMENT, 1), encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
