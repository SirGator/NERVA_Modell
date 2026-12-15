#!/usr/bin/env bash
# No guest or network. The optional full replay writes a fresh directory.
set -euo pipefail
cd "$(dirname "$0")/.."
py="${PYTHON:-python3}"
unset CARGO_TARGET_DIR
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
cargo test --locked --offline --release --example spatial_scaling --jobs 3
"$py" -m unittest spatial_scaling.test_spatial
if [[ $# == 0 ]]; then
    exit 0
fi
if [[ $# != 2 || $1 != --full ]]; then
    echo "verify.sh [--full NEW_DIRECTORY]" >&2
    exit 2
fi
cargo build --offline --locked --release --example spatial_scaling --jobs 3
output=$(realpath -m "$2")
"$py" -m spatial_scaling.run "$output" --workers "${WORKERS:-4}"
"$py" -m spatial_scaling.analyze "$output" "$output/results"
for file in graphs.csv summary.csv contrasts.csv; do
    cmp "spatial_scaling/results/$file" "$output/results/$file"
done
cmp <(gzip -dc spatial_scaling/results/trials.csv.gz) <(gzip -dc "$output/results/trials.csv.gz")
echo "LR-0076 OK"
