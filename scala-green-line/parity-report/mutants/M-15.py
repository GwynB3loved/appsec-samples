"""M-15: image column shows green runner; own requirement R-15."""
from pathlib import Path
import sys

TARGET = '"tree": run["tree"], "image": run["image"], "blue_verdict": blue_verdict,'
REPLACEMENT = '"tree": run["tree"], "image": run["green_runner_image"], "blue_verdict": blue_verdict,'


def main():
    out = Path(__file__).resolve().parents[1]
    source = (out / "parity" / "parity.py").read_text(encoding="utf-8")
    if source.count(TARGET) != 1:
        sys.stderr.write("operator: refused target_count\n")
        return 2
    destination = out / "tmp" / "M-15-parity.py"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(source.replace(TARGET, REPLACEMENT, 1), encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
