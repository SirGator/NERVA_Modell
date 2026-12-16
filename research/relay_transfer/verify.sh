#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
rustfmt --check --edition 2024 examples/relay_transfer.rs examples/relay_bridge.rs relay_transfer/circuit.rs
cargo test --locked --offline --example relay_transfer -j 3
cargo build --locked --offline --release --example relay_transfer --example relay_bridge -j 3
python3 -m relay_transfer.analysis
python3 -m relay_transfer.bridge
python3 -m relay_transfer.bridge_holdout
