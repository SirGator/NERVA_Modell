#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 2 ]]; then
    echo "Usage: $0 DEBIAN_LIVE_ISO VM_STATE_DIRECTORY" >&2
    exit 2
fi

iso=$(realpath -- "$1")
state=$(realpath -m -- "$2")
mkdir -p -- "$state"
exec 9>"$state/desktop.lock"
flock -n 9 || { echo "Desktop VM is already running in $state" >&2; exit 1; }

# Use the live image's own kernel and initramfs to provide a reproducible
# boot command line while leaving the official ISO untouched.
boot=$(mktemp -d)
trap 'rm -rf -- "$boot"' EXIT
bsdtar -xOf "$iso" live/vmlinuz > "$boot/vmlinuz"
bsdtar -xOf "$iso" live/initrd.img > "$boot/initrd"
if [[ ! -s "$boot/vmlinuz" || ! -s "$boot/initrd" ]]; then
    echo "Debian live kernel or initramfs missing in $iso" >&2
    exit 1
fi

persistence="$state/persistence.img"
if [[ ! -e "$persistence" ]]; then
    mkdir "$boot/persistence"
    printf '/ union\n' > "$boot/persistence/persistence.conf"
    truncate -s 16G "$boot/persistence.img"
    mkfs.ext4 -q -F -L persistence -d "$boot/persistence" "$boot/persistence.img"
    cp --sparse=always "$boot/persistence.img" "$state/persistence.new"
    mv -- "$state/persistence.new" "$persistence"
fi

qemu=${QEMU_SYSTEM_X86_64:-qemu-system-x86_64}
firmware=()
if [[ -n ${QEMU_FIRMWARE_DIR:-} ]]; then
    firmware=(-L "$QEMU_FIRMWARE_DIR")
fi
cd -- "$state"
rm -f -- qmp.sock record.sock
"$qemu" "${firmware[@]}" -accel "${NERVA_DESKTOP_ACCEL:-kvm}" -m 4096 -smp 4 \
    -nic none -display "${NERVA_DESKTOP_DISPLAY:-gtk}" -vga std \
    -qmp unix:qmp.sock,server=on,wait=off \
    -qmp unix:record.sock,server=on,wait=off -serial file:serial.log \
    -cdrom "$iso" -drive "file=persistence.img,format=raw,if=virtio" \
    -kernel "$boot/vmlinuz" -initrd "$boot/initrd" \
    -append 'boot=live components persistence quiet console=tty0 console=ttyS0'
