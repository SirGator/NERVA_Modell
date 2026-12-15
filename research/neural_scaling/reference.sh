#!/usr/bin/env bash
# Build the original Rust sources without modifying either checkout.
set -euo pipefail
cd "$(dirname "$0")/.."
dest=$(realpath -m "${1:?pass a fresh output directory}")
repo=$(realpath ../..)
mkdir -p "$(dirname "$dest")"
mkdir "$dest"
source_dir="$dest/sources"
core=1cf92f0ee359ee110f20da0e803d7cb0a78876e2
math=b4cc66368d296ccb1cc9905da5be8fb6c665a78f
lab=081ebed54f886ba86e66bdedadd03f4991a18c1b
git -C "$repo/NERVA_Math" cat-file -e "$math:research/investigations/LR-0073.md"
mkdir -p "$source_dir/NERVA" "$source_dir/NERVA_Modell"
git -C "$repo/NERVA" archive "$core" | tar -xf - -C "$source_dir/NERVA"
git -C "$repo/NERVA_Modell" archive "$lab" research Modell nerva-qemu | tar -xf - -C "$source_dir/NERVA_Modell"
printf '%s\n' "$core" "$math" "$lab" > "$dest/commits"
unset CARGO_TARGET_DIR
bash "$source_dir/NERVA_Modell/research/sensory_field/verify.sh" "$dest/reference"
(cd "$dest/reference" && sha256sum --check "$repo/NERVA_Modell/research/neural_scaling/manifests/reference.sha256")
