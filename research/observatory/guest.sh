#!/usr/bin/env bash
# Disposable, offline live Linux. A separate qcow2 disk holds machine snapshots.
set -euo pipefail
umask 077
keep_display_awake=false
if [[ $# -ge 3 && ${!#} == --keep-display-awake ]]; then
    keep_display_awake=true
    set -- "${@:1:$(($# - 1))}"
fi
if [[ $# != 2 && ( $# != 3 || ${3-} != --social && ${3-} != --explore )
      && ( $# != 4 || ${3-} != --library ) ]]; then
    echo "Usage: $0 DEBIAN_LIVE_ISO NEW_OR_EXISTING_LAB [--social|--explore|--library RAW_IMAGE] [--keep-display-awake]" >&2
    exit 2
fi
if $keep_display_awake && [[ ${3-} == --social || ${3-} == --explore ]]; then
    echo 'The display profile requires the ordinary Debian initramfs hooks' >&2
    exit 2
fi
iso=$(realpath -- "$1")
state=$(realpath -m -- "$2")
library=
if [[ ${3-} == --library ]]; then
    library=$(realpath -- "$4")
    [[ -f $library ]] || { echo 'Library must be a regular image file' >&2; exit 1; }
fi
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../../.." && pwd)
observatory=$(realpath -- "$(dirname -- "${BASH_SOURCE[0]}")")
app="$observatory/social"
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
if [[ ${3-} == --explore ]]; then
    if [[ -f machine.qcow2 && ! -f explore.sha256 ]]; then
        echo 'Use a separate lab directory for free exploration' >&2
        exit 1
    fi
elif [[ -f explore.sha256 ]]; then
    echo 'Pattern room requires --explore' >&2
    exit 1
elif [[ ${3-} == --social ]]; then
    if [[ -f machine.qcow2 && ! -f classroom.sha256 ]]; then
        echo 'Use a separate lab directory for dialogue experiments' >&2
        exit 1
    fi
    bash "$app/build.sh" "$iso" "$app"
elif [[ -e classroom.sha256 ]]; then
    echo 'Classroom lab requires --social' >&2
    exit 1
fi
sha256sum "$iso" > iso.current
if [[ -f iso.sha256 ]]; then
    cmp iso.sha256 iso.current
else
    mv iso.current iso.sha256
fi
if [[ -n $library ]]; then
    if [[ -f machine.qcow2 && ! -f library.sha256 ]]; then
        echo 'A guest snapshot requires its original virtual disks' >&2
        exit 1
    fi
    library_digest=$(sha256sum < "$library")
    library_digest=${library_digest%% *}
    if [[ -f library.sha256 ]]; then
        [[ $(<library.sha256) == "$library_digest" ]] || { echo 'Library image differs' >&2; exit 1; }
    else
        printf '%s\n' "$library_digest" > library.sha256.next
        mv library.sha256.next library.sha256
    fi
elif [[ -e library.sha256 ]]; then
    echo 'Restore this guest with its library image' >&2
    exit 1
fi
if $keep_display_awake && [[ -f machine.qcow2 && ! -f display-awake.sha256 ]]; then
    echo 'Use a separate lab directory for the continuous display profile' >&2
    exit 1
elif ! $keep_display_awake && [[ -f display-awake.sha256 ]]; then
    echo 'Restore this lab with --keep-display-awake' >&2
    exit 1
fi
if [[ ! -s vmlinuz || ! -s initrd ]]; then
    bsdtar -xOf "$iso" live/vmlinuz > vmlinuz.new
    bsdtar -xOf "$iso" live/initrd.img > initrd.new
    mv vmlinuz.new vmlinuz
    mv initrd.new initrd
fi
rm -f -- qmp.sock record.sock
boot=initrd
if $keep_display_awake; then
    boot=initrd.awake
    if [[ -f display-awake.sha256 ]]; then
        sha256sum --check --status display-awake.sha256
    else
        stage=$(mktemp -d "$state/display-awake-XXXXXXXX")
        (
            cd "$stage"
            umask 022
            mkdir -p scripts/init-bottom
            install -m 755 "$observatory/display-awake.sh" scripts/init-bottom/nerva-display-awake
            cat >scripts/init-bottom/ORDER <<'ORDER'
/scripts/init-bottom/nerva-display-awake "$@"
/scripts/init-bottom/udev "$@"
[ -e /conf/param.conf ] && . /conf/param.conf
/scripts/init-bottom/plymouth "$@"
ORDER
            find scripts -print0 | LC_ALL=C sort -z | cpio --quiet --null -o -H newc --owner=0:0
        ) > "$stage/awake.cpio"
        cat initrd "$stage/awake.cpio" > "$stage/initrd"
        mv "$stage/initrd" "$boot"
        sha256sum "$boot" > display-awake.sha256.next
        mv display-awake.sha256.next display-awake.sha256
        rm -r -- "$stage"
    fi
fi
if [[ ! -f machine.qcow2 ]]; then
    qemu-img create -f qcow2 machine.qcow2 8G
fi
channel=()
storage=()
if [[ -n $library ]]; then
    library_block=$(python3 - "$library" <<'PY'
import json
import sys

print(json.dumps({
    "driver": "raw", "node-name": "nerva-library", "read-only": True,
    "file": {"driver": "file", "filename": sys.argv[1]},
}))
PY
)
    storage=(-blockdev "$library_block" -device qemu-xhci -device usb-storage,drive=nerva-library)
fi
if [[ ${3-} == --explore ]]; then
    bash "$root/NERVA_Modell/research/intrinsic/build.sh"
    cat initrd explore.cpio > initrd.explore
    boot=initrd.explore
elif [[ ${3-} == --social ]]; then
    rm -f -- partner.sock
    boot=initrd.social
    cat initrd classroom.cpio > "$boot"
    channel=(-chardev socket,id=dialog,path=partner.sock,server=on,wait=off
             -device virtio-serial-pci -device virtserialport,chardev=dialog,name=org.nerva.talk)
fi
exec qemu-system-x86_64 "${firmware[@]}" -accel kvm -m 4096 -smp 4 \
    -nic none -display none -vga std -no-reboot \
    "${channel[@]}" "${storage[@]}" \
    -qmp unix:qmp.sock,server=on,wait=off -qmp unix:record.sock,server=on,wait=off \
    -drive file=machine.qcow2,if=virtio,format=qcow2 -cdrom "$iso" \
    -kernel vmlinuz -initrd "$boot" -append 'boot=live components quiet'
