#!/usr/bin/env bash
# AI-assisted, reviewed by me, 8 Dec 2026.
#
# DAST: ZAP passive baseline scan of one lab target on the internal lab network.
# Usage: scripts/dast.sh [vampi|vampi-fixed]   (default: vampi)
# The script accepts only these two names. It scans no other host.
# Reports: ./reports/zap/<target>-baseline.html and ./reports/zap/<target>-baseline.json
set -euo pipefail

# shellcheck source=common.sh
. "$(dirname -- "${BASH_SOURCE[0]}")/common.sh"

target="${1:-vampi}"
case "$target" in
  vampi | vampi-fixed) ;;
  *) die "target must be 'vampi' or 'vampi-fixed'. This lab scans nothing else." ;;
esac
export ZAP_TARGET_HOST="$target"

say "check that $target runs on the lab network"
compose ps --status running --services | grep -qx -- "$target" ||
  die "$target does not run. Run 'make up' first."

say "memory check"
mem_check

mkdir -p "$LAB_DIR/reports/zap"
if [ "$(id -u)" != "1000" ]; then
  echo "NOTE: ZAP runs as uid 1000. Make ./reports/zap writable for uid 1000, or ZAP cannot write its reports."
fi

say "ZAP passive baseline of http://$target:5000 (no active attack)"
set +e
compose --profile dast run --rm zap-baseline
rc=$?
set -e
echo "zap exit code $rc (0: no FAIL alerts, 1: FAIL alerts, 2: WARN alerts, 3: error)"
ls -l "$LAB_DIR/reports/zap"
if [ "$rc" -ge 3 ]; then
  die "ZAP stopped with an error (exit code $rc). Exit code 137 means that the 2g memory cap stopped it."
fi
