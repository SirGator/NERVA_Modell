#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
rustfmt --check --edition 2024 examples/lateral_inhibition.rs lateral_inhibition/circuit.rs
cargo test --locked --offline --example lateral_inhibition -j 3
cargo build --locked --offline --release --example lateral_inhibition -j 3
python3 -m lateral_inhibition.analysis screen
python3 -m lateral_inhibition.analysis confirm
python3 -m lateral_inhibition.diagnose
