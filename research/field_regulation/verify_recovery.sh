#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
py="${PYTHON:-python3}"
unset CARGO_TARGET_DIR
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
if [[ $# == 0 ]]; then
    work=$(mktemp -d)
    trap 'rm -rf -- "$work"' EXIT
elif [[ $# == 1 ]]; then
    work=$(realpath -m "$1")
    mkdir "$work"
else
    echo "verify_recovery.sh [NEW_DIRECTORY]" >&2
    exit 2
fi
cargo build --locked --offline --release --example field_regulation
"$py" -m field_regulation.recovery "$work/raw" --workers "${WORKERS:-6}"
"$py" -m field_regulation.recovery_analysis "$work/raw" "$work/results"
for name in runs probes bundle; do
    cmp <(gzip -dc "field_regulation/results/recovery/$name.csv.gz") <(gzip -dc "$work/results/$name.csv.gz")
done
for name in summary.csv effects.csv gates.json; do
    cmp "field_regulation/results/recovery/$name" "$work/results/$name"
done
echo "288 frozen recovery sessions reproduced."
