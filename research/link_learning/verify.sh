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
cargo test --locked --offline --release --example link_learning
cargo build --locked --offline --release --example link_learning
"$py" -m unittest link_learning.test_links
"$py" -m link_learning.audit
groups=(one two overlap1 overlap2 common1 common2)
"$py" -m link_learning.study "$work/raw" "${groups[@]}" --workers "${WORKERS:-6}"
analyze(){
    "$py" -m link_learning.analysis "$work/raw" "$work/results" "$1"
    for table in runs cases probes windows; do
        cmp <(gzip -dc "link_learning/results/$1/$table.csv.gz") <(gzip -dc "$work/results/$1/$table.csv.gz")
    done
}
pids=()
for group in "${groups[@]}"; do
    analyze "$group" &
    pids+=("$!")
done
for pid in "${pids[@]}"; do wait "$pid"; done
"$py" -m link_learning.effects "$work/results"
for name in summary.csv effects.csv gates.json common.csv common_effects.csv common_gates.json; do
    cmp "link_learning/results/$name" "$work/results/$name"
done
echo "All 1340 sessions reproduced"
