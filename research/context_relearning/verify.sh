#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
cargo test --locked --offline --example link_learning -j 3
cargo build --locked --offline --release --example link_learning -j 3
python3 -B -m context_relearning.study
