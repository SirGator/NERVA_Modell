#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
rustfmt --check --edition 2024 examples/ensemble_specialization.rs ensemble_specialization/tissue.rs
cargo test --locked --offline --example ensemble_specialization -j 3
cargo build --locked --offline --release --example ensemble_specialization -j 3
python3 -m ensemble_specialization.analysis screen
python3 -m ensemble_specialization.analysis confirm
