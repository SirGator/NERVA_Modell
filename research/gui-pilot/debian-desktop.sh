#!/usr/bin/env bash
set -euo pipefail

if [[ $# != 2 && ! ( $# == 3 && ${3:-} == --navigation-task ) ]]; then
    echo "Usage: $0 DEBIAN_LIVE_ISO VM_STATE_DIRECTORY [--navigation-task]" >&2
    exit 2
fi

iso=$(realpath -- "$1")
state=$(realpath -m -- "$2")
pilot=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
qemu=${QEMU_SYSTEM_X86_64:-qemu-system-x86_64}
if [[ -z ${QEMU_SYSTEM_X86_64:-} ]] && ! command -v "$qemu" >/dev/null; then
    runtime="$pilot/../../../VM/debian13/tools/usr"
    qemu="$runtime/bin/qemu-system-x86_64"
    export QEMU_FIRMWARE_DIR="$runtime/share/qemu"
    export QEMU_MODULE_DIR="$runtime/lib/qemu"
    export LD_LIBRARY_PATH="$runtime/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
fi
command -v "$qemu" >/dev/null || { echo "QEMU not found. Set QEMU_SYSTEM_X86_64." >&2; exit 1; }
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
    if [[ ${3:-} == --navigation-task ]]; then
        # Seed the empty live-boot overlay. Never edit an existing guest disk.
        install -Dm755 "$pilot/navigation-task.py" \
            "$boot/persistence/rw/usr/local/bin/nerva-task"
    fi
    truncate -s 16G "$boot/persistence.img"
    mkfs.ext4 -q -F -L persistence -d "$boot/persistence" "$boot/persistence.img"
    cp --sparse=always "$boot/persistence.img" "$state/persistence.new"
    mv -- "$state/persistence.new" "$persistence"
elif [[ ${3:-} == --navigation-task ]]; then
    echo "The task is installed on first boot only. Use a new directory or omit --navigation-task to restart." >&2
    exit 2
fi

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
