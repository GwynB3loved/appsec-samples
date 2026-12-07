"""M-19: twin count includes expected-fail; own requirement R-19."""
from pathlib import Path
import sys

TARGET = 'sum(c["status"] == status for c in claims)'
REPLACEMENT = 'sum(c["status"] == status or (status == "twin" and c["status"] == "expected-fail") for c in claims)'


def main():
    out = Path(__file__).resolve().parents[1]
    source = (out / "parity" / "parity.py").read_text(encoding="utf-8")
    if source.count(TARGET) != 1:
        sys.stderr.write("operator: refused target_count\n")
        return 2
    destination = out / "tmp" / "M-19-parity.py"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(source.replace(TARGET, REPLACEMENT, 1), encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
