#!/usr/bin/env bash
# Full replay on a fresh output directory and exact checks of both series.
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
cargo test --manifest-path ../../NERVA/Cargo.toml --offline --locked --jobs 3 \
    --features development,checkpoint --test aesm_growth --test aesm_birth_contacts
cargo test --locked --offline --release --jobs 3 --example child_integration
cargo build --locked --offline --release --jobs 3 --example child_integration
"$py" -m child_integration.study "$work/raw" --workers "${WORKERS:-4}"
"$py" -m child_integration.analyze "$work/raw" "$work/results"
for name in runs windows children probes pairs followup; do
    cmp <(gzip -dc "stationary/results/children/$name.csv.gz") <(gzip -dc "$work/results/$name.csv.gz")
done
for name in summary effects; do
    cmp "stationary/results/children/$name.csv" "$work/results/$name.csv"
done
echo "LR-0079 stationary child integration OK"
