#!/usr/bin/env bash
# Run from NERVA_Modell/research. The replay uses the checked-in Debian differences.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
py="${PYTHON:-python3}"
"$py" -m fixed_vision.extract
"$py" -m fixed_vision.verify
if [[ ${1:-} == --quick ]]; then exit 0; fi
if [[ $# != 0 && ( $# != 2 || $1 != --raw ) ]]; then
    echo "Use verify.sh [--quick | --raw CAPTURE_FOLDER]" >&2
    exit 2
fi
cargo test --offline --locked --release --example fixed_vision
cargo build --offline --locked --release --example fixed_vision
if [[ ${1:-} == --raw ]]; then
    cargo build --offline --locked --release --example sensory_field
    "$py" -m fixed_vision.extract --raw "$2"
fi
output=$(mktemp -d)
trap 'rm -rf -- "$output"' EXIT
"$py" -m fixed_vision.study "$output/main" --workers "${WORKERS:-5}"
"$py" -m fixed_vision.study "$output/load" --workers "${WORKERS:-5}" --load
"$py" -m fixed_vision.verify --main "$output/main" --load "$output/load"
