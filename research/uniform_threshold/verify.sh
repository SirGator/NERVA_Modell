#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
rustfmt --check --edition 2024 examples/uniform_threshold.rs
cargo test --locked --offline --example uniform_threshold -j 3
python3 -m uniform_threshold.study
