#!/usr/bin/env bash
# Build the same VM probe on the pinned sources and the active working tree.
set -euo pipefail
cd "$(dirname "$0")/.."
dest=$(realpath -m "${1:?pass a fresh output directory}")
mkdir "$dest"
core=33cc6086212a30bb68d8ae4c9fd242e72dd69b1e
lab=91c54cfbcd88d6eb1c68bd3432c0904b7059d8a0
mkdir "$dest/NERVA" "$dest/NERVA_Modell"
git -C ../../NERVA archive "$core" | tar -xf - -C "$dest/NERVA"
git -C .. archive "$lab" research Modell nerva-qemu | tar -xf - -C "$dest/NERVA_Modell"
old="$dest/NERVA_Modell/research"
cp examples/framework_checkpoint.rs "$old/examples/"
reference="$PWD/framework/checkpoints.sha256"
unset CARGO_TARGET_DIR
probe() {
    cargo run --offline --locked --jobs 4 --release --example framework_checkpoint -- "$@"
}
(cd "$old" && probe "$dest/before") > "$dest/before.txt"
probe "$dest/after" "$dest/before" > "$dest/after.txt"
cmp "$dest/before.txt" "$dest/after.txt"
for path in "$dest/before/"*.bin; do
    cmp "$path" "$dest/after/${path##*/}"
done
(cd "$dest" && sha256sum before/*.bin before.txt) | tee "$dest/checkpoints.sha256"
(cd "$dest" && sha256sum --check "$reference")
