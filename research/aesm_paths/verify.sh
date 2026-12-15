#!/usr/bin/env bash
# Recreate both exploratory series and require exact output hashes in every row.
set -euo pipefail
cd "$(dirname "$0")/.."
py="${PYTHON:-python3}"
unset CARGO_TARGET_DIR
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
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
cargo test --locked --offline --jobs 3 --test aesm_checkpoint
cargo test --locked --offline --release --jobs 3 --example aesm_paths --example aesm_birth
cargo build --locked --offline --release --jobs 3 --example aesm_paths --example aesm_birth
"$py" -m aesm_paths.study "$work/paths" --workers "${WORKERS:-4}"
"$py" -m aesm_paths.study "$work/birth" --birth --workers "${WORKERS:-4}"
"$py" -m aesm_paths.analyze "$work/paths" "$work/results"
"$py" -m aesm_paths.birth "$work/birth" "$work/results"
for name in runs windows birth_runs birth_windows children; do
    cmp <(gzip -dc "aesm_paths/results/$name.csv.gz") <(gzip -dc "$work/results/$name.csv.gz")
done
for name in summary birth; do
    cmp "aesm_paths/results/$name.csv" "$work/results/$name.csv"
done
echo "LR-0077 paths and birth OK"
