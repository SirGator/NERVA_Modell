#!/usr/bin/env bash
# Run from NERVA_Modell/research.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
py="${PYTHON:-python3}"
"$py" -m relay_scaling.verify
if [[ ${1:-} == --quick ]]; then exit 0; fi
if [[ $# != 0 ]]; then echo "Use verify.sh [--quick]" >&2; exit 2; fi
cargo build --offline --locked --release --example fixed_vision --example relay_scaling
out=$(mktemp -d)
trap 'rm -rf -- "$out"' EXIT
"$py" -m relay_scaling.study "$out/raw" --workers "${WORKERS:-5}"
"$py" -m relay_scaling.analyze "$out/raw" "$out/tables"
"$py" -m relay_scaling.verify --replay "$out/tables" --receipt "$out/replay.json"
cat "$out/replay.json"
printf '\n'
