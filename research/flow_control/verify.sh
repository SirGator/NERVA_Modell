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
"$py" -m unittest flow_control.test_study
cargo test --offline --locked --example flow_control
cargo build --offline --locked --release --example flow_control
workers="${WORKERS:-6}"
"$py" -m flow_control.study "$work/raw" archive calibration --workers "$workers"
"$py" -m flow_control.analysis "$work/raw" "$work/results" archive calibration
cmp flow_control/results/calibration/selection.json "$work/results/calibration/selection.json"
"$py" -m flow_control.study "$work/raw" one two --picks "$work/results/calibration/selection.json" --workers "$workers"
"$py" -m flow_control.analysis "$work/raw" "$work/results" one two
"$py" -m flow_control.effects "$work/results"
"$py" -m flow_control.matching "$work/raw" "$work/results/matching" --workers "$workers"
for group in archive calibration one two matching; do
    names=(runs cases)
    if [[ $group == matching ]]; then
        names+=(sources)
    else
        names+=(windows probes depth)
        if [[ $group != archive ]]; then names+=(budgets); fi
    fi
    for name in "${names[@]}"; do
        file="$group/$name.csv.gz"
        cmp <(gzip -dc "flow_control/results/$file") <(gzip -dc "$work/results/$file")
    done
done
for name in calibration/ranking.csv summary.csv effects.csv steps.csv gates.json matching/{effects.csv,summary.csv,gates.json}; do
    cmp "flow_control/results/$name" "$work/results/$name"
done
echo "846 sessions and 48 diagnostic reruns reproduced."
cargo test --offline --locked --example trace_reentry
cargo build --offline --locked --release --example trace_reentry
"$py" -m flow_control.rest "$work/quiet" "$work/rest" --workers "$workers"
for name in runs cases windows; do
    file="$name.csv.gz"
    cmp <(gzip -dc "flow_control/results/rest/$file") <(gzip -dc "$work/rest/$file")
done
cmp "flow_control/results/rest/summary.csv" "$work/rest/summary.csv"
echo "60 quiet-phase sessions reproduced."
