#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
rustfmt --check --edition 2024 examples/receptor_adaptation.rs sensor_adaptation/receptors.rs
cargo test --locked --offline --example receptor_adaptation -j 3
cargo build --locked --offline --release --example receptor_adaptation -j 3
python3 -m sensor_adaptation.study
python3 -m sensor_adaptation.resolution
if [[ ${FULL:-0} == 1 ]]; then
    python3 -m sensor_adaptation.study --replay
fi
