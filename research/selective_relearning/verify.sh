#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
rustfmt --check --edition 2024 examples/selective_relearning.rs
cargo test --locked --offline --example selective_relearning -j 3
cargo build --locked --offline --release --example link_learning --example selective_relearning -j 3
python3 -B -m selective_relearning.study
