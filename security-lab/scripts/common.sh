#!/usr/bin/env bash
# AI-assisted, reviewed by me, 8 Dec 2026.
#
# Shared settings and helpers. The other scripts source this file. Do not run it alone.
# shellcheck shell=bash

# The lab folder (the folder that holds docker-compose.yml).
LAB_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)"

# Report files belong to the user who runs the lab.
export LAB_UID LAB_GID
LAB_UID="$(id -u)"
LAB_GID="$(id -g)"

# Data folders. Set these variables to use folders outside the lab.
export TRIVY_CACHE_DIR DEPCHECK_DATA_DIR SEMGREP_RULES_DIR
TRIVY_CACHE_DIR="${TRIVY_CACHE_DIR:-$LAB_DIR/cache/trivy}"
DEPCHECK_DATA_DIR="${DEPCHECK_DATA_DIR:-$LAB_DIR/cache/depcheck-data}"
SEMGREP_RULES_DIR="${SEMGREP_RULES_DIR:-$LAB_DIR/../semgrep-rules}"

# 2 GB for one scanner plus a floor of 2 GB of free memory for the rest of the machine.
MIN_MEM_KB="${MIN_MEM_KB:-4000000}"

compose() {
  docker compose --project-directory "$LAB_DIR" -f "$LAB_DIR/docker-compose.yml" "$@"
}

say() {
  printf '\n=== %s ===\n' "$*"
}

die() {
  printf 'STOP: %s\n' "$*" >&2
  exit 1
}

# Memory check: show the free memory, then stop if it is below the floor.
mem_check() {
  awk '/MemAvailable/ {print "MemAvailable kB:", $2}' /proc/meminfo
  local avail
  avail="$(awk '/MemAvailable/ {print $2}' /proc/meminfo)"
  if [ "${avail:-0}" -lt "$MIN_MEM_KB" ]; then
    die "less than ${MIN_MEM_KB} kB of memory is free. Close other work, then try again."
  fi
}

# Stop when the copy of the target source is missing.
need_target_src() {
  [ -d "$LAB_DIR/target-src" ] || die "./target-src is missing. Run 'make up' first."
}
