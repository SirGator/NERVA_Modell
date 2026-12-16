#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
rustfmt --check --edition 2024 examples/activity_regulation.rs activity_regulation/circuit.rs
cargo test --locked --offline --example activity_regulation -j 3
cargo build --locked --offline --release --example activity_regulation -j 3
python3 -m activity_regulation.analysis screen
python3 -m activity_regulation.analysis confirm
