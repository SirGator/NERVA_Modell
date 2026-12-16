#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
cargo test --locked --offline --jobs 2 --example sensor_transfer
python3 -m unittest sensor_transfer.test_metrics
python3 -m sensor_transfer.metrics
nice -n 10 python3 -m sensor_transfer.charge
case "${1:-}" in
    "") ;;
    --full)
        out=$(mktemp -d)
        echo "Replay in $out"
        cargo build --locked --offline --release --jobs 2 --example sensor_transfer
        for stage in pilot replication; do
            python3 -m sensor_transfer.study "$out" "$stage"
        done
        python3 -m sensor_transfer.metrics --replay "$out"
        ;;
    *) echo "Use --full or no arguments" >&2; exit 2 ;;
esac
