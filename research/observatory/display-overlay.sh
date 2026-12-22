#!/usr/bin/env bash
# Write a deterministic keep-display-awake initramfs overlay to stdout.
set -euo pipefail
app=$(realpath -- "$(dirname -- "$0")")
cd -- "$1"
umask 022
mkdir -p scripts/init-bottom
install -m 755 "$app/display-awake.sh" scripts/init-bottom/nerva-display-awake
cat >scripts/init-bottom/ORDER <<'ORDER'
/scripts/init-bottom/nerva-display-awake "$@"
/scripts/init-bottom/udev "$@"
[ -e /conf/param.conf ] && . /conf/param.conf
/scripts/init-bottom/plymouth "$@"
ORDER
find scripts -exec touch -d @0 -- {} +
find scripts -print0 | LC_ALL=C sort -z | cpio --quiet --null -o -H newc --owner=0:0 --reproducible
