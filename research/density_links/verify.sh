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
cargo test --locked --offline --release --example density_links
cargo build --locked --offline --release --example density_links
"$py" -m unittest density_links.test_study
groups=(reference pilot screen one two)
"$py" -m density_links.study "$work/raw" "${groups[@]}" --workers "${WORKERS:-6}"
analyze(){
    "$py" -m density_links.analysis "$work/raw" "$work/results" "$1"
    for table in runs cases probes windows depth; do
        cmp <(gzip -dc "density_links/results/$1/$table.csv.gz") <(gzip -dc "$work/results/$1/$table.csv.gz")
    done
}
pids=()
for group in "${groups[@]}"; do
    analyze "$group" &
    pids+=("$!")
done
for pid in "${pids[@]}"; do wait "$pid"; done
"$py" -m density_links.effects "$work/results"
for name in summary.csv effects.csv gates.json matrix.csv diagnostic.csv; do
    cmp "density_links/results/$name" "$work/results/$name"
done
echo "All 1587 sessions reproduced"
