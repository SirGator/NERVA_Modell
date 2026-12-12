#!/usr/bin/env bash
# Disposable, offline live Linux. A separate qcow2 disk holds machine snapshots.
set -euo pipefail
umask 077
if [[ $# != 2 ]]; then
    echo "Usage: $0 DEBIAN_LIVE_ISO NEW_OR_EXISTING_LAB" >&2
    exit 2
fi
iso=$(realpath -- "$1")
state=$(realpath -m -- "$2")
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../../.." && pwd)
tools="$root/VM/debian13/tools/usr"
if [[ -x "$tools/bin/qemu-system-x86_64" ]]; then
    export PATH="$tools/bin:$PATH"
    export QEMU_MODULE_DIR="$tools/lib/qemu"
    export LD_LIBRARY_PATH="$tools/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
    firmware=(-L "$tools/share/qemu")
else
    firmware=()
fi
mkdir -p "$state"
cd "$state"
exec 9>machine.lock
flock -n 9 || { echo "Guest already running" >&2; exit 1; }
sha256sum "$iso" > iso.current
if [[ -f iso.sha256 ]]; then
    cmp iso.sha256 iso.current
else
    mv iso.current iso.sha256
fi
if [[ ! -f machine.qcow2 ]]; then
    qemu-img create -f qcow2 machine.qcow2 8G
fi
if [[ ! -s vmlinuz || ! -s initrd ]]; then
    bsdtar -xOf "$iso" live/vmlinuz > vmlinuz.new
    bsdtar -xOf "$iso" live/initrd.img > initrd.new
    mv vmlinuz.new vmlinuz
    mv initrd.new initrd
fi
rm -f -- qmp.sock record.sock
exec qemu-system-x86_64 "${firmware[@]}" -accel kvm -m 4096 -smp 4 \
    -nic none -display none -vga std -no-reboot \
    -qmp unix:qmp.sock,server=on,wait=off -qmp unix:record.sock,server=on,wait=off \
    -drive file=machine.qcow2,if=virtio,format=qcow2 -cdrom "$iso" \
    -kernel vmlinuz -initrd initrd -append 'boot=live components quiet'
