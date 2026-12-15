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
    echo "verify_phase.sh [NEW_DIRECTORY]" >&2
    exit 2
fi
cargo build --offline --locked --release --example timing_links --example link_learning
"$py" -m timing_links.phase "$work/raw" --workers "${WORKERS:-6}"
"$py" -m timing_links.phase_analysis "$work/raw" "$work/results"
for name in runs cases probes windows; do
    cmp <(gzip -dc "timing_links/results/phase/$name.csv.gz") <(gzip -dc "$work/results/$name.csv.gz")
done
for name in summary.csv effects.csv gates.json; do
    cmp "timing_links/results/phase/$name" "$work/results/$name"
done
echo "72 follow-up sessions reproduced."
