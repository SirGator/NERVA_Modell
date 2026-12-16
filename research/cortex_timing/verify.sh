#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
rustfmt --check --edition 2024 examples/cortex_timing.rs cortex_timing/native.rs
cargo test --locked --offline --example cortex_timing -j 3
cargo build --locked --offline --release --example cortex_timing -j 3
for stage in anchor screen confirm; do
    python3 -m cortex_timing.analysis "$stage"
done
python3 -m cortex_timing.clock_probe
