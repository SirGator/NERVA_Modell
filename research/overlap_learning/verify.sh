#!/usr/bin/env bash
# Exact replay of all outputs or the two main validation series at the recorded gain.
set -euo pipefail
cd "$(dirname "$0")/.."
py="${PYTHON:-python3}"
unset CARGO_TARGET_DIR
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
mode=()
series=(bridge calibration screen one two)
if [[ ${1:-} == --main ]]; then
    mode=(--main)
    series=(bridge one two)
    shift
fi
if [[ $# == 0 ]]; then
    work=$(mktemp -d)
    trap 'rm -rf -- "$work"' EXIT
elif [[ $# == 1 ]]; then
    work=$(realpath -m "$1")
    mkdir "$work"
else
    echo "verify.sh [--main] [NEW_DIRECTORY]" >&2
    exit 2
fi
cargo test --locked --offline --release --jobs 3 --example overlap_learning
cargo build --locked --offline --release --jobs 3 --example overlap_learning
"$py" -m unittest overlap_learning.test_overlap
if [[ ${#mode[@]} != 0 ]]; then
    mkdir "$work/raw"
    cp overlap_learning/results/matched.json "$work/raw/"
fi
"$py" -m overlap_learning.study "$work/raw" "${series[@]}" --workers "${WORKERS:-5}"
"$py" -m overlap_learning.analysis "$work/raw" "$work/results" "${series[@]}"
if [[ ${#mode[@]} != 0 ]]; then
    "$py" -m overlap_learning.spot_check "$work/extra" --workers "${WORKERS:-5}"
else
    "$py" -m overlap_learning.refine "$work/raw" "$work/results" --workers "${WORKERS:-5}"
    "$py" -m overlap_learning.effects "$work/results"
    "$py" -m overlap_learning.diagnose "$work/results"
fi
"$py" -m overlap_learning.verify "$work" "${mode[@]}"
