#!/usr/bin/env bash
# No guest launch and no contact with the running LR-0086 experiment.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
for f in ndm_context/*.sh baby_reference/*.sh; do bash -n "$f"; done
rustfmt --check --edition 2024 --config skip_children=true examples/ndm2.rs examples/ndm2/*.rs
cargo build --offline --locked --release --example ndm2 -j 3
python3 -m unittest -v ndm_context.test_context ndm_context.test_desktop baby_reference.test_archive
python3 -m ndm_context.analysis
python3 -m ndm_context.offset
python3 -m ndm_context.desktop
python3 -m ndm_context.geometry
python3 -m ndm_context.replay
proof=research/validation/CheckContextData.lean
if [[ -f "../../NERVA_Math/$proof" ]]; then
    python3 -m ndm_context.evidence "../../NERVA_Math/$proof"
    (cd ../../NERVA_Math && lake env lean -DwarningAsError=true "$proof")
fi
if [[ ${FULL:-0} == 1 ]]; then
    root=${1:-$(mktemp -d)}
    echo "New native runs in $root"
    python3 -m ndm_context.study "$root/main" --workers "${WORKERS:-6}"
    python3 -m ndm_context.analysis --repeat "$root/main"
    python3 -m ndm_context.offset --measure "$root/light"
    python3 -m ndm_context.offset --repeat "$root/light"
fi
