#!/usr/bin/env bash
# AI-assisted, reviewed by me, 8 Dec 2026.
#
# Stops and removes the lab containers and the lab network. It touches only the compose project "appsec-lab".
# It never prunes. It removes no image and no volume. Reports, ./target-src and ./cache stay.
set -euo pipefail

# shellcheck source=common.sh
. "$(dirname -- "${BASH_SOURCE[0]}")/common.sh"

say "remove the lab containers and the lab network (project appsec-lab only)"
compose --profile sca --profile sast --profile dast down --remove-orphans

say "what is left of the project (this list must be empty)"
compose --profile sca --profile sast --profile dast ps -a
echo
echo "Kept: ./reports, ./target-src, ./cache and all images."
