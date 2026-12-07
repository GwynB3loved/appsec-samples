"""M-12: every blue-only says stays blue; own requirement R-12."""
from pathlib import Path
import sys

TARGET = 'status = "blue-only (stays blue)" if claim["status"] == "blue-only" and not claim["in_scope"] else claim["status"]'
REPLACEMENT = 'status = "blue-only (stays blue)" if claim["status"] == "blue-only" else claim["status"]'


def main():
    out = Path(__file__).resolve().parents[1]
    source = (out / "parity" / "parity.py").read_text(encoding="utf-8")
    if source.count(TARGET) != 1:
        sys.stderr.write("operator: refused target_count\n")
        return 2
    destination = out / "tmp" / "M-12-parity.py"
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(source.replace(TARGET, REPLACEMENT, 1), encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
