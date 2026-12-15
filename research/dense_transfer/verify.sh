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
    echo "verify.sh [NEW_DIRECTORY]" >&2
    exit 2
fi
cargo build --offline --locked --release --example density_links
"$py" -m dense_transfer.study "$work/raw" --workers "${WORKERS:-4}"
"$py" -m dense_transfer.analysis "$work/raw" "$work/results"
"$py" -m dense_transfer.effects "$work/results"
"$py" -m dense_transfer.composition "$work/results"
for name in runs cases probes windows depth; do
    cmp <(gzip -dc "dense_transfer/results/$name.csv.gz") <(gzip -dc "$work/results/$name.csv.gz")
done
for name in summary.csv effects.csv steps.csv composition.csv interventions.csv gates.json; do
    cmp "dense_transfer/results/$name" "$work/results/$name"
done
"$py" -m dense_transfer.audit
"$py" -m dense_transfer.reentry "$work/results" "$work/results/reentry" --workers "${WORKERS:-4}"
for table in runs cases; do
    cmp <(gzip -dc "dense_transfer/results/reentry/$table.csv.gz") <(gzip -dc "$work/results/reentry/$table.csv.gz")
done
for name in summary.csv gates.json; do
    cmp "dense_transfer/results/reentry/$name" "$work/results/reentry/$name"
done
echo "156 sessions and 12 paired diagnostic reruns reproduced."
