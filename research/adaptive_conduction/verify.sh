#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
rustfmt --check --edition 2024 examples/adaptive_conduction.rs examples/conduction_controls.rs adaptive_conduction/{native,controls}.rs
cargo test --locked --offline --example adaptive_conduction -j 3
cargo build --locked --offline --release --example adaptive_conduction --example conduction_controls -j 3
python3 -m adaptive_conduction.analysis screen
python3 -m adaptive_conduction.analysis confirm
python3 -m adaptive_conduction.controls
