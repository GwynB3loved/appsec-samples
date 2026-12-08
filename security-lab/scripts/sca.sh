#!/usr/bin/env bash
# AI-assisted, reviewed by me, 8 Dec 2026.
#
# SCA: scans the dependency files in ./target-src with Trivy, then with OWASP Dependency-Check.
# Both scanners run with no network. Their vulnerability data must already be on disk.
# Reports: ./reports/trivy/trivy.json, ./reports/depcheck/dependency-check-report.{html,json}
set -euo pipefail

# shellcheck source=common.sh
. "$(dirname -- "${BASH_SOURCE[0]}")/common.sh"

need_target_src

say "Trivy: check the local database"
[ -f "$TRIVY_CACHE_DIR/db/trivy.db" ] ||
  die "no Trivy database in $TRIVY_CACHE_DIR/db. Download it first (a separate step that needs the network and your OK)."
cat "$TRIVY_CACHE_DIR/db/metadata.json" 2>/dev/null || echo "(no metadata.json: the database age is not known)"
echo

say "memory check"
mem_check

say "Trivy fs scan, vulnerabilities only, no network"
mkdir -p "$LAB_DIR/reports/trivy"
compose --profile sca run --rm trivy
echo "Report: ./reports/trivy/trivy.json"

if command -v jq >/dev/null 2>&1; then
  say "Trivy findings by severity"
  jq -r '[.Results[]?.Vulnerabilities[]?.Severity] | group_by(.) | map("\(.[0]): \(length)") | .[]' \
    "$LAB_DIR/reports/trivy/trivy.json"
fi

say "Dependency-Check: check the local data"
if [ ! -f "$DEPCHECK_DATA_DIR/odc.mv.db" ]; then
  echo "Skip: no data in $DEPCHECK_DATA_DIR (odc.mv.db)."
  echo "The data update needs the network and your OK. This lab does not download it."
  exit 0
fi

say "memory check"
mem_check

say "Dependency-Check scan, no network, no update"
mkdir -p "$LAB_DIR/reports/depcheck"
compose --profile sca run --rm depcheck
echo "Reports: ./reports/depcheck/"
ls -l "$LAB_DIR/reports/depcheck"
