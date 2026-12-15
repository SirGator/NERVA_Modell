#!/usr/bin/env bash
# Full native replay on CPU. Keep the work directory only on request.
set -euo pipefail
cd "$(dirname "$0")/.."
py="${PYTHON:-python3}"
unset CARGO_TARGET_DIR
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
if [[ $# == 0 ]]; then
    work=$(mktemp -d)
    trap 'rm -rf -- "$work"' EXIT
elif [[ $# == 2 && $1 == --full ]]; then
    work=$(realpath -m "$2")
    mkdir "$work"
else
    echo "verify.sh [--full NEW_DIRECTORY]" >&2
    exit 2
fi
cargo test --manifest-path ../../NERVA/Cargo.toml --offline --locked --jobs 3 \
    --features development,checkpoint --test selective_development
cargo test --locked --offline --jobs 3 --test selectivity_checkpoint
cargo test --locked --offline --jobs 3 --release --example selectivity
cargo build --locked --offline --jobs 3 --release --example selectivity
"$py" -m unittest selectivity.test_study
"$py" -m selectivity.study "$work/raw" --workers "${WORKERS:-5}" --cohorts one two debian three four
"$py" -m selectivity.analysis "$work/raw" "$work/results"
"$py" -m selectivity.analysis "$work/raw" "$work/results/entry" --cohorts three four
"$py" -m selectivity.transfer "$work/raw" "$work/results"
"$py" -m selectivity.effects "$work/results"
"$py" -m selectivity.effects "$work/results/entry" --entry
for series in results results/entry; do
    for name in runs windows trajectories steps; do
        cmp <(gzip -dc "selectivity/$series/$name.csv.gz") <(gzip -dc "$work/$series/$name.csv.gz")
    done
    for name in summary.csv effects.csv curves.csv gates.json; do
        cmp "selectivity/$series/$name" "$work/$series/$name"
    done
done
cmp "selectivity/results/transfer.csv" "$work/results/transfer.csv"
echo "LR-0078 all 1476 sessions reproduced"
