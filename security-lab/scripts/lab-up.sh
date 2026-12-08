#!/usr/bin/env bash
# AI-assisted, reviewed by me, 8 Dec 2026.
#
# Starts the practice target VAmPI (vulnerable=1) and its fixed twin (vulnerable=0) on the internal lab network.
# Publishes no port. Copies the source out of the pinned image into ./target-src for SCA and SAST.
# Fills the sample data in each container (GET /createdb, sent from inside the container itself).
set -euo pipefail

# shellcheck source=common.sh
. "$(dirname -- "${BASH_SOURCE[0]}")/common.sh"

say "memory check"
mem_check

say "start vampi and vampi-fixed (internal network, no published port)"
compose up -d --pull never vampi vampi-fixed

say "copy the VAmPI source to ./target-src"
if [ -e "$LAB_DIR/target-src" ]; then
  echo "./target-src exists. The script keeps it. Remove it yourself to copy it again."
else
  compose cp vampi:/vampi "$LAB_DIR/target-src"
  echo "Copied to ./target-src"
fi

say "fill the sample data (GET /createdb inside each container)"
for svc in vampi vampi-fixed; do
  ok=0
  for _ in $(seq 1 15); do
    if compose exec -T "$svc" python -c \
      'import urllib.request as u; print(u.urlopen("http://127.0.0.1:5000/createdb", timeout=5).read().decode())'; then
      ok=1
      break
    fi
    sleep 2
  done
  [ "$ok" -eq 1 ] || die "$svc did not answer on port 5000. Read its log: docker compose logs $svc"
done

say "lab status (the PORTS column must be empty)"
compose ps
echo
echo "Next: make sca, make sast, make dast. Stop the lab with: make down"
