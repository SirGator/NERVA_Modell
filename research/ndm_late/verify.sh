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
cargo build --offline --locked --release --example ndm0 --example ndm_probe
"$py" -m unittest -v ndm_late.test_stream
"$py" -m ndm_late.study "$work/raw" --workers "${WORKERS:-5}"
"$py" -m ndm_late.analysis "$work/raw" "$work/tables"
for name in probes.json actions.csv frames.csv; do
    cmp <(gzip -dc "ndm_late/results/$name.gz") <(gzip -dc "$work/tables/$name.gz")
done
for name in summary.csv runs.csv cases.csv effects.csv gates.json; do
    cmp "ndm_late/results/$name" "$work/tables/$name"
done
echo "24 paired histories with shared prefixes, 96 trajectories reproduced."
