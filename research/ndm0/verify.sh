#!/usr/bin/env bash
# Default: independently re-run all paired 60-second sessions and the pilot.
# LONG=1 adds every long horizon that was actually measured.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
raw=${1:-$(mktemp -d)}
workers=${WORKERS:-12}
echo "Simulation files are kept in $raw"
python3 -m unittest ndm0.test_endpoints
python3 -m ndm0.audit
cargo build --offline --locked --release --example ndm0 --jobs 3
for stage in pilot one two; do
    python3 -m ndm0.study "$raw" "$stage" --workers "$workers"
done
if [[ ${LONG:-0} == 1 ]]; then
    for stage in ten hour day; do
        if [[ -f ndm0/results/$stage.json.gz ]]; then
            python3 -m ndm0.study "$raw" "$stage" --workers 1
        fi
    done
fi
python3 -m ndm0.audit --repeat "$raw"
