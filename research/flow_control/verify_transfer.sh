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
    echo "verify_transfer.sh [NEW_DIRECTORY]" >&2
    exit 2
fi
cargo build --offline --locked --release --example flow_control
"$py" -m flow_control.transfer "$work/raw" --workers "${WORKERS:-6}"
"$py" -m flow_control.depth "$work/raw" "$work/results"
for name in runs cases probes; do
    file="$name.csv.gz"
    cmp <(gzip -dc "flow_control/results/transfer/$file") <(gzip -dc "$work/results/$file")
done
for name in summary.csv effects.csv gates.json; do
    cmp "flow_control/results/transfer/$name" "$work/results/$name"
done
echo "288 depth and time sessions reproduced."
"$py" -m flow_control.jitter "$work/timing" "$work/jitter" --workers "${WORKERS:-6}"
for name in runs cases probes; do
    file="$name.csv.gz"
    cmp <(gzip -dc "flow_control/results/jitter/$file") <(gzip -dc "$work/jitter/$file")
done
for name in summary.csv effects.csv gates.json; do
    cmp "flow_control/results/jitter/$name" "$work/jitter/$name"
done
echo "288 timing sessions reproduced."
