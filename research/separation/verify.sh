#!/usr/bin/env bash
# Full CPU replay, including the independent interrupted-sequence test.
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
cargo test --locked --offline --jobs 3 --test aesm_checkpoint --test selectivity_checkpoint
cargo test --locked --offline --jobs 3 --release --example separation
cargo build --locked --offline --jobs 3 --release --example separation
"$py" -m unittest separation.test_separation
mkdir -p "$work/results"/{timing,checks}
groups=(reference one two delay1 delay2 aba1 aba2 lag1 lag2)
"$py" -m separation.study "$work/raw" --workers "${WORKERS:-6}" --groups "${groups[@]}"
analyze() {
    local group=$1 sub=
    case "$group" in
        delay*) sub=timing/ ;;
        aba*|lag*) sub=checks/ ;;
    esac
    local output="results/$sub$group"
    "$py" -m separation.analysis "$work/raw" "$work/$output" "$group"
    for name in runs windows identities probes; do
        cmp <(gzip -dc "separation/$output/$name.csv.gz") <(gzip -dc "$work/$output/$name.csv.gz")
    done
}
analyze one &
pid=$!
analyze two
wait "$pid"
for group in reference delay1 delay2 aba1 aba2 lag1 lag2; do
    analyze "$group"
done
"$py" -m separation.effects "$work/results"
"$py" -m separation.effects "$work/results/timing" --groups delay1 delay2
"$py" -m separation.checks "$work/raw" "$work/results"
for sub in results results/timing results/checks; do
    for name in summary.csv effects.csv gates.json; do
        cmp "separation/$sub/$name" "$work/$sub/$name"
    done
done
cmp "separation/results/checks/strict.csv" "$work/results/checks/strict.csv"
echo "LR-0079 separation replay passed (4900 sessions)"
