#!/usr/bin/env bash
# Stage a local GTK environment before boot. No runtime host channel.
set -euo pipefail
umask 077
app=$(realpath -- "$(dirname -- "${BASH_SOURCE[0]}")")
grep -q '^99e40aa5a1602454f28042a1199852e90c283182f29ba3736cb4f3f0fe174dae ' iso.sha256
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
(cd "$app"; sha256sum build.sh guest.py) >"$stage/manifest"
if [[ -f explore.sha256 ]]; then cmp "$stage/manifest" explore.sha256; fi
(
  cd "$stage"
  umask 022
  mkdir -p scripts/init-bottom pattern
  install -m 0644 "$app/guest.py" pattern/guest.py
  cat > pattern/room.desktop <<'ENTRY'
[Desktop Entry]
Type=Application
Name=NERVA Pattern Room
Exec=/usr/bin/python3 -I /opt/pattern/guest.py
Terminal=false
StartupNotify=false
ENTRY
  cat > scripts/init-bottom/pattern <<'INSTALL'
#!/bin/sh
set -eu
dest=${rootmnt:?}
mkdir -p "$dest/opt/pattern" "$dest/etc/xdg/autostart"
cp /pattern/guest.py "$dest/opt/pattern/guest.py"
cp /pattern/room.desktop "$dest/etc/xdg/autostart/nerva-pattern.desktop"
INSTALL
  chmod 755 scripts/init-bottom/pattern
  cat > scripts/init-bottom/ORDER <<'ORDER'
/scripts/init-bottom/pattern "$@"
/scripts/init-bottom/udev "$@"
[ -e /conf/param.conf ] && . /conf/param.conf
/scripts/init-bottom/plymouth "$@"
ORDER
  find scripts pattern -print0 | LC_ALL=C sort -z | cpio --quiet --null -o -H newc --owner=0:0
) >explore.cpio
cp "$stage/manifest" explore.sha256
