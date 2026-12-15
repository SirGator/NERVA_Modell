#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
py="${PYTHON:-python3}"
unset CARGO_TARGET_DIR
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
cargo build --offline --locked --release --example aesm
cargo test --offline --locked --release --example aesm
"$py" -m unittest aesm.test_aesm
if [[ $# == 0 ]]; then
    "$py" -m aesm.validate
elif [[ $# == 2 && $1 == --full ]]; then
    out="$(realpath -m "$2")"
    mkdir "$out"
    "$py" -m aesm.study "$out/main" --workers "${WORKERS:-6}"
    "$py" -m aesm.analysis "$out/main" "$out/results"
    "$py" -m aesm.recall "$out/recall" "$out/results" --workers "${WORKERS:-6}"
    "$py" -m aesm.validate --replay "$out/main" "$out/recall" --report "$out/replay.json"
else
    echo "verify.sh [--full NEW_DIRECTORY]" >&2
    exit 2
fi
