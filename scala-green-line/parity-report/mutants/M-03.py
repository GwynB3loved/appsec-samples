"""M-03: id comparison ignores case; own requirement R-06."""
from pathlib import Path
import sys

TARGET = 'results.get(test_id, "not_run")'
REPLACEMENT = 'next((value for key, value in results.items() if key.casefold() == test_id.casefold()), "not_run")'


def main():
    out = Path(__file__).resolve().parents[1]
    source = (out / "parity" / "parity.py").read_text(encoding="utf-8")
    if source.count(TARGET) != 1:
        sys.stderr.write("operator: refused target_count\n")
        return 2
    destination = out / "tmp" / "M-03-parity.py"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(source.replace(TARGET, REPLACEMENT, 1), encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
