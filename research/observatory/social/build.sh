#!/usr/bin/env bash
# Called inside an isolated laboratory, before QEMU starts. The immutable
# extension installs one application in the temporary Debian live overlay.
set -euo pipefail
umask 077
iso=$1
app=$2
case $(sha256sum -- "$iso" | cut -d' ' -f1) in
  99e40aa5a1602454f28042a1199852e90c283182f29ba3736cb4f3f0fe174dae) ;;
  *) echo 'This init-bottom order is specific to the tested Debian Live 13.8 Xfce ISO' >&2; exit 1 ;;
esac
stage=$(mktemp -d)
trap 'rm -rf -- "$stage"' EXIT
(
  cd "$app"
  sha256sum build.sh guest.py
) > "$stage/manifest"
if [[ -f classroom.sha256 ]]; then
  cmp "$stage/manifest" classroom.sha256 || {
    echo 'Changed classroom image. Use a fresh lab to avoid stale snapshots.' >&2
    exit 1
  }
fi
(
  cd "$stage"
  umask 022
  mkdir -p scripts/init-bottom classroom
  install -m 0644 "$app/guest.py" classroom/guest.py
  cat > classroom/room.desktop <<'ENTRY'
[Desktop Entry]
Type=Application
Name=NERVA Classroom
Exec=/usr/bin/python3 -I /opt/nerva/guest.py
Terminal=false
StartupNotify=false
ENTRY
  cat > classroom/room.rules <<'RULE'
SUBSYSTEM=="virtio-ports", ATTR{name}=="org.nerva.talk", SYMLINK+="virtio-ports/org.nerva.talk", GROUP="dialout", MODE="0660", TAG+="uaccess"
RULE
  cat > scripts/init-bottom/classroom <<'INSTALL'
#!/bin/sh
set -eu
dest=${rootmnt:?}
mkdir -p "$dest/opt/nerva" "$dest/etc/xdg/autostart" "$dest/etc/udev/rules.d"
cp /classroom/guest.py "$dest/opt/nerva/guest.py"
cp /classroom/room.desktop "$dest/etc/xdg/autostart/nerva-classroom.desktop"
cp /classroom/room.rules "$dest/etc/udev/rules.d/66-classroom.rules"
INSTALL
  chmod 755 scripts/init-bottom/classroom
  cat > scripts/init-bottom/ORDER <<'ORDER'
/scripts/init-bottom/classroom "$@"
/scripts/init-bottom/udev "$@"
[ -e /conf/param.conf ] && . /conf/param.conf
/scripts/init-bottom/plymouth "$@"
[ -e /conf/param.conf ] && . /conf/param.conf
ORDER
  find scripts classroom -print0 | LC_ALL=C sort -z | cpio --quiet --null -o -H newc --owner=0:0
) >classroom.cpio
cp "$stage/manifest" classroom.sha256
