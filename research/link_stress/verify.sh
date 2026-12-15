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
cargo build --locked --offline --release --example timing_links --example link_learning
"$py" -m unittest link_stress.test_stress
"$py" -m link_stress.study "$work/raw" --workers "${WORKERS:-5}"
"$py" -m link_stress.analysis "$work/raw" "$work/results"
for name in runs cases probes windows; do
    cmp <(gzip -dc "link_stress/results/$name.csv.gz") <(gzip -dc "$work/results/$name.csv.gz")
done
for name in summary.csv effects.csv gates.json; do
    cmp "link_stress/results/$name" "$work/results/$name"
done
echo "All 264 sessions reproduced"
