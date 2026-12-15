#!/usr/bin/env bash
# Full paired replay. Compare trial tables, original outputs and grouped effects.
set -euo pipefail
cd "$(dirname "$0")/.."
py="${PYTHON:-python3}"
unset CARGO_TARGET_DIR
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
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
cargo test --locked --offline --release --jobs 3 --example recall_switch
cargo build --locked --offline --release --jobs 3 --example recall_switch
"$py" -m recall_switch.study "$work/raw" --workers "${WORKERS:-4}"
"$py" -m recall_switch.analyze "$work/raw" "$work/results"
for name in runs windows probes losses acute identities; do
    cmp <(gzip -dc "recall_switch/results/$name.csv.gz") <(gzip -dc "$work/results/$name.csv.gz")
done
for name in summary effects gates course switch; do
    cmp "recall_switch/results/$name.csv" "$work/results/$name.csv"
done
echo "LR-0080 recall_switch OK"
