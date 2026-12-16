#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
rustfmt --check --edition 2024 examples/representation_capacity.rs representation_capacity/native.rs
cargo test --locked --offline --example representation_capacity -j 3
cargo build --locked --offline --release --example representation_capacity -j 3
python3 -m representation_capacity.analysis pilot
python3 -m representation_capacity.analysis confirm
python3 -m representation_capacity.detail_stream
