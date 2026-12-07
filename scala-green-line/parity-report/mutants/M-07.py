"""M-07: only first claim id decides; own requirement R-07."""
from pathlib import Path
import sys

TARGET = 'values = [results.get(test_id, "not_run") for test_id in ids]'
REPLACEMENT = 'values = [results.get(test_id, "not_run") for test_id in ids[:1]]'


def main():
    out = Path(__file__).resolve().parents[1]
    source = (out / "parity" / "parity.py").read_text(encoding="utf-8")
    if source.count(TARGET) != 1:
        sys.stderr.write("operator: refused target_count\n")
        return 2
    destination = out / "tmp" / "M-07-parity.py"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(source.replace(TARGET, REPLACEMENT, 1), encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
