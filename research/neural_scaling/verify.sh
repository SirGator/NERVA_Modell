#!/usr/bin/env bash
# No VM or network required for replay. Full mode writes into a new directory.
set -euo pipefail
cd "$(dirname "$0")/.."
py="${PYTHON:-python3}"
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
unset CARGO_TARGET_DIR
cargo build --offline --locked --release --example neural_scaling --jobs 4
cargo test --offline --locked --example neural_scaling --jobs 4
"$py" -m unittest neural_scaling.test_scaling
if [[ $# == 0 ]]; then
    "$py" -m neural_scaling.validate
elif [[ $# == 2 && $1 == --full ]]; then
    output=$(realpath -m "$2")
    bash neural_scaling/reference.sh "$output"
    "$py" -m neural_scaling.replay "$output/audit" --workers "${WORKERS:-6}"
    "$py" -m neural_scaling.validate --reference "$output/reference" --replay "$output/audit"
else
    echo "verify.sh [--full NEW_DIRECTORY]" >&2
    exit 2
fi
