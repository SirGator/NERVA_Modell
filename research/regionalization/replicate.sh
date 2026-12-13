#!/usr/bin/env bash
# Run from the research crate with a fresh destination and an installed Python environment.
set -euo pipefail
umask 077
if [[ $# != 1 ]]; then
    echo "Expected a new directory for the EFR-01 files." >&2
    exit 2
fi
root=$(cd "$(dirname "$0")/.." && pwd)
mkdir "$1"
out=$(realpath -e "$1")
cd "$root"
export PYTHONPATH="$root" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
p=${PYTHON:-python3}
workers=${WORKERS:-3}
if [[ -z "${NERVA_REGIONS:-}" ]];then
    cargo build --locked --release --example regionalization
fi
bin=$(realpath -e "${NERVA_REGIONS:-${CARGO_TARGET_DIR:-target}/release/examples/regionalization}")
"$p" -B -m unittest regionalization.test_regionalization
mkdir "$out"/{main,noise,shift,slow,inputs,tables}
for mode in main noise;do
    args=()
    if [[ $mode == noise ]];then args=(--independent);fi
    dir="$out/$mode"
    "$p" -B -m regionalization.trial "$bin" "$dir" --workers "$workers" "${args[@]}"
    "$p" -B -m regionalization.analysis "$dir" "$dir" --workers "$workers"
    "$p" -B -m regionalization.audit "$dir" "$dir/matrix.txt" "${args[@]}"
done
"$p" -B -m regionalization.report "$out/main" "$out/noise" "$out"
"$p" -B -m regionalization.inputs "$out/main" "$out/main" "$out/inputs" --workers "$workers"
"$p" -B -m regionalization.stability "$bin" "$out/shift" --workers "$workers"
"$p" -B -m regionalization.stability "$bin" "$out/slow" --workers "$workers" --protection
"$p" -B -m regionalization.tables "$out"/{main,noise,inputs,shift,slow,tables}
cd "$out"
sha256sum */*.json */*.gz */*.txt tables/*.csv summary.csv contrasts.json >SHA256SUMS
