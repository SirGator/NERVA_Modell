#!/usr/bin/env bash
set -euo pipefail

model_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
runtime_dir="$model_dir/.tools/qemu"

if [[ "${1:-}" == "gui" || "${1:-}" == "dashboard" ]]; then
    shift
    exec "$model_dir/gui.sh" "$@"
fi

pinned=false
if [[ "${1:-}" == "--pinned" ]]; then
    pinned=true
    shift
fi

case "${1:-}" in
    ""|--*|-h|demo|smoke|attach|layout|inspect|probe|help) ;;
    *)
        echo "Unbekannter Modellaufruf: $1. Forschung startet über NERVA_Modell/research/run.sh." >&2
        exit 2
        ;;
esac

needs_qemu=true
case "${1:-}" in attach|layout|inspect|probe|help|-h|--help) needs_qemu=false ;; esac
if "$needs_qemu" && [[ -z "${QEMU_SYSTEM_X86_64:-}" ]] && ! command -v qemu-system-x86_64 >/dev/null 2>&1; then
    if [[ ! -x "$runtime_dir/usr/bin/qemu-system-x86_64" ]]; then
        runtime_dir="$model_dir/../../VM/debian13/tools"
    fi
    if [[ ! -x "$runtime_dir/usr/bin/qemu-system-x86_64" ]]; then
        echo "QEMU fehlt. Unter Ubuntu/Debian: sudo apt install qemu-system-x86 binutils" >&2
        exit 1
    fi
    export QEMU_SYSTEM_X86_64="$runtime_dir/usr/bin/qemu-system-x86_64"
    export QEMU_FIRMWARE_DIR="$runtime_dir/usr/share/qemu"
    rom="$runtime_dir/usr/share/seabios/vgabios-stdvga.bin"
    [[ -f "$rom" ]] || rom="$QEMU_FIRMWARE_DIR/vgabios-stdvga.bin"
    lib="$runtime_dir/usr/lib/x86_64-linux-gnu"
    [[ -d "$lib/qemu" ]] || lib="$runtime_dir/usr/lib"
    export QEMU_VGA_ROM="$rom"
    export QEMU_MODULE_DIR="$lib/qemu"
    export LD_LIBRARY_PATH="$lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
fi
if [[ $# -eq 0 ]] || [[ "${1:-}" == --* && "${1:-}" != --help ]]; then
    set -- demo "$@"
fi
if "$pinned"; then
    # Keep the caller's working directory and stdin for probe and attach.
    research="$model_dir/../research"
    (cd -- "$research" && python3 -B -S -m sensory_model.build --offline --vm) </dev/null >&2
    exec "$research/target/release/nerva-vm" "$@"
fi
if [[ -n "${NERVA_VM_BINARY:-}" ]]; then
    exec "$NERVA_VM_BINARY" "$@"
fi
exec cargo run --offline --release --manifest-path "$model_dir/Cargo.toml" --bin nerva-vm -- "$@"
