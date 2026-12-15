#!/usr/bin/env bash
# From NERVA_Modell/research. Physical Debian inputs are already archived.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
py="${PYTHON:-python3}"
"$py" -m fixed_vision.extract
"$py" -m local_vision.verify
if [[ ${1:-} == --quick ]]; then exit 0; fi
if [[ $# != 0 ]]; then echo "Use verify.sh [--quick]" >&2; exit 2; fi
cargo test --offline --locked --release --example local_vision
cargo build --offline --locked --release --example local_vision
out=$(mktemp -d)
trap 'rm -rf -- "$out"' EXIT
"$py" -m local_vision.study "$out/main" --workers "${WORKERS:-5}"
"$py" -m local_vision.study "$out/pulse" --split --workers "${WORKERS:-5}"
for trial in main pulse; do
    "$py" -m local_vision.analysis "$out/$trial" "$out/${trial}_tables"
    "$py" -m local_vision.effects "$out/${trial}_tables"
    "$py" -m local_vision.diagnose "$out/${trial}_tables"
done
"$py" -m local_vision.verify --main "$out/main_tables" --pulse "$out/pulse_tables"
