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
cargo test --locked --offline --release --example separation
cargo build --locked --offline --release --example separation
"$py" -m unittest experience_ladder.test_ladder
"$py" -m experience_ladder.study "$work/raw" one two --workers "${WORKERS:-6}"
analyze(){
    "$py" -m experience_ladder.analysis "$work/raw" "$work/results" "$1"
    for table in runs steps masks windows; do
        cmp <(gzip -dc "experience_ladder/results/$1/$table.csv.gz") <(gzip -dc "$work/results/$1/$table.csv.gz")
    done
}
analyze one &
pid=$!
analyze two
wait "$pid"
"$py" -m experience_ladder.effects "$work/results"
for name in summary.csv effects.csv gates.json; do
    cmp "experience_ladder/results/$name" "$work/results/$name"
done
echo "All 960 continuous sessions reproduced"
