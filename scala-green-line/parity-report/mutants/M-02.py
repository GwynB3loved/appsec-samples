"""M-02: missing green test counts as a match; own requirement R-05."""
from pathlib import Path
import sys

TARGET = 'match = "yes" if blue_verdict == green_verdict and blue_verdict not in ("skip", "not_run") else "no"'
REPLACEMENT = 'match = "yes" if (blue_verdict == green_verdict and blue_verdict not in ("skip", "not_run")) or (green_verdict == "not_run" and claim["green_ids"]) else "no"'


def main():
    out = Path(__file__).resolve().parents[1]
    source = (out / "parity" / "parity.py").read_text(encoding="utf-8")
    if source.count(TARGET) != 1:
        sys.stderr.write("operator: refused target_count\n")
        return 2
    destination = out / "tmp" / "M-02-parity.py"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(source.replace(TARGET, REPLACEMENT, 1), encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
