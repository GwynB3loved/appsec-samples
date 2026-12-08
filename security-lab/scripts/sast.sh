#!/usr/bin/env bash
# AI-assisted, reviewed by me, 8 Dec 2026.
#
# SAST: scans ./target-src with Semgrep CE and the local rules in SEMGREP_RULES_DIR (default: ../semgrep-rules).
# No network, metrics off, version check off, Community Edition only.
# Reports: ./reports/semgrep/semgrep.sarif and ./reports/semgrep/semgrep.json
set -euo pipefail

# shellcheck source=common.sh
. "$(dirname -- "${BASH_SOURCE[0]}")/common.sh"

need_target_src

say "check the local rules"
[ -d "$SEMGREP_RULES_DIR" ] || die "no rules folder at $SEMGREP_RULES_DIR. Set SEMGREP_RULES_DIR."
n_rules="$(find "$SEMGREP_RULES_DIR" -maxdepth 1 -type f \( -name '*.yaml' -o -name '*.yml' \) | wc -l)"
[ "$n_rules" -gt 0 ] || die "no rule files (*.yaml, *.yml) in $SEMGREP_RULES_DIR."
echo "Rule files: $n_rules in $SEMGREP_RULES_DIR"

say "memory check"
mem_check

say "Semgrep scan, local rules only, no network"
mkdir -p "$LAB_DIR/reports/semgrep"
compose --profile sast run --rm semgrep
echo "Reports: ./reports/semgrep/semgrep.sarif and ./reports/semgrep/semgrep.json"
