#!/usr/bin/env bash
# Called only by baby0.vm in a fresh private tmpdir. The guest has no disk.
set -euo pipefail
umask 077
app=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
vm=$(cd -- "$app/../../../VM/debian13" && pwd)
iso="$vm/debian-live-13.8.0-amd64-xfce.iso"
[[ "$PWD" == /tmp/baby0-* && ! -L "$iso" && -f "$iso" ]]
extra=()
if [[ "$#" == 1 && "$1" == --restore ]]; then
    extra=(-incoming defer)
elif [[ "$#" != 0 ]]; then
    exit 2
fi
mkdir stage
# Same tested Debian Live version and init-bottom order as intrinsic/build.sh.
hash=99e40aa5a1602454f28042a1199852e90c283182f29ba3736cb4f3f0fe174dae
printf '%s  %s\n' "$hash" "$iso" | sha256sum --check --status
bsdtar -xOf "$iso" live/vmlinuz >vmlinuz
bsdtar -xOf "$iso" live/initrd.img >initrd
(
  cd stage
  umask 022
  mkdir -p scripts/init-bottom ndm
  install -m 0644 "$app/guest.py" ndm/guest.py
  cat >ndm/room.desktop <<'ENTRY'
[Desktop Entry]
Type=Application
Name=NERVA NDM
Exec=/usr/bin/python3 -I /opt/ndm/guest.py
Terminal=false
StartupNotify=false
ENTRY
  cat >ndm/idle.conf <<'XORG'
Section "ServerFlags"
    Option "BlankTime" "0"
    Option "StandbyTime" "0"
    Option "SuspendTime" "0"
    Option "OffTime" "0"
EndSection
XORG
  cat >ndm/room.rules <<'RULE'
SUBSYSTEM=="virtio-ports", ATTR{name}=="org.nerva.ndm", SYMLINK+="virtio-ports/org.nerva.ndm", MODE="0660", TAG+="uaccess"
RULE
  cat >scripts/init-bottom/ndm <<'INSTALL'
#!/bin/sh
set -eu
dest=${rootmnt:?}
# The private guest presents a continuous optical surface to the model.
mkdir -p "$dest/opt/ndm" "$dest/etc/xdg/autostart" "$dest/etc/udev/rules.d" "$dest/etc/X11/xorg.conf.d"
cp /ndm/idle.conf "$dest/etc/X11/xorg.conf.d/90-nerva-idle.conf"
cp /ndm/guest.py "$dest/opt/ndm/guest.py"
cp /ndm/room.desktop "$dest/etc/xdg/autostart/nerva-ndm.desktop"
cat >"$dest/etc/xdg/autostart/light-locker.desktop" <<'LOCKER'
[Desktop Entry]
Type=Application
Name=Light Locker
Hidden=true
LOCKER
cat >"$dest/etc/xdg/autostart/xfce4-power-manager.desktop" <<'POWER'
[Desktop Entry]
Type=Application
Name=Xfce Power Manager
Hidden=true
POWER
cp /ndm/room.rules "$dest/etc/udev/rules.d/66-ndm.rules"
INSTALL
  chmod 755 scripts/init-bottom/ndm
  cat >scripts/init-bottom/ORDER <<'ORDER'
/scripts/init-bottom/ndm "$@"
/scripts/init-bottom/udev "$@"
[ -e /conf/param.conf ] && . /conf/param.conf
/scripts/init-bottom/plymouth "$@"
[ -e /conf/param.conf ] && . /conf/param.conf
ORDER
  find scripts ndm -print0 | LC_ALL=C sort -z | cpio --quiet --null -o -H newc --owner=0:0
) >>initrd

tools="$vm/tools/usr"
export LD_LIBRARY_PATH="$tools/lib" QEMU_MODULE_DIR="$tools/lib/qemu"
exec "$tools/bin/qemu-system-x86_64" -L "$tools/share/qemu" -accel kvm -m 3072 -smp 2 \
  -S -no-user-config -nodefaults -display none -nic none -no-reboot -vga std \
  -device qemu-xhci -device usb-tablet \
  -qmp unix:qmp.sock,server=on,wait=off \
  -chardev socket,id=local,path=local.sock,server=on,wait=off \
  -device virtio-serial-pci -device virtserialport,chardev=local,name=org.nerva.ndm \
  -cdrom "$iso" -kernel vmlinuz -initrd initrd -append 'boot=live components quiet' "${extra[@]}"
