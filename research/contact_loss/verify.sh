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
cargo build --locked --offline --release --example contact_loss --example link_learning
cargo test --offline --locked --release --example contact_loss
"$py" -m contact_loss.study "$work/raw" "$work/results" --workers "${WORKERS:-4}"
for name in runs cases probes windows depth; do
    cmp <(gzip -dc "contact_loss/results/$name.csv.gz") <(gzip -dc "$work/results/$name.csv.gz")
done
for name in summary.csv gates.json; do
    cmp "contact_loss/results/$name" "$work/results/$name"
done
echo "All 60 sessions reproduced"
