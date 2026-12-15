#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
py="${PYTHON:-python3}"
unset CARGO_TARGET_DIR
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
examples=(--example neural_scaling --example temporal_pairing)
cargo build --offline --locked --release "${examples[@]}"
cargo test --offline --locked --release "${examples[@]}"
"$py" -m unittest temporal_access.test_temporal
if [[ $# == 0 ]]; then
    "$py" -m temporal_access.validate
elif [[ $# == 2 && $1 == --full ]]; then
    out="$(realpath -m "$2")"
    mkdir "$out"
    "$py" -m temporal_access.study "$out" --workers "${WORKERS:-6}"
    "$py" -m temporal_access.analysis "$out" "$out/results"
    "$py" -m temporal_access.pairing "$out/pairing" "$out/results"
    "$py" -m temporal_access.trajectory "$out/pairing" "$out/results"
    "$py" -m temporal_access.transfer "$out/transfer" "$out/results"
    "$py" ../../NERVA_Math/research/validation/predict_e09d.py "$out/results/transfer_weights.csv" "$out/prediction.csv"
    "$py" -m temporal_access.transfer "$out/transfer" "$out/results" --prediction "$out/prediction.csv" \
        --sha a0472735f88d6d0c68fd01834f880369a9ad208218cb3f041604b70c9683b073
    "$py" -m temporal_access.validate --replay "$out/results"
else
    echo "verify.sh [--full NEW_DIRECTORY]" >&2
    exit 2
fi
