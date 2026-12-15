#!/usr/bin/env bash
# Full CPU replay, including the separately planned budget study.
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
raw=${1:-$(mktemp -d)}
workers=${WORKERS:-5}
echo "Raw records and rerun tables: $raw"
cargo test --locked --offline --jobs 3 --example action_loop
cargo build --locked --offline --release --jobs 3 --example action_loop
for s in pilot one two; do
    python3 -m action_loop.study "$raw" --series "$s" --workers "$workers"
done
for s in one two; do
    python3 -m action_loop.study "$raw" --series "$s" --budget --workers "$workers"
done
python3 -m action_loop.analysis "$raw" "$raw/tables"
python3 -m action_loop.budget "$raw" "$raw/tables"
python3 -m action_loop.audit --rerun "$raw/tables" --raw "$raw"
