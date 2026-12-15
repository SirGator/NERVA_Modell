#!/usr/bin/env bash
# No QEMU required. Archive decoding is byte-checked before the native replay.
set -euo pipefail
cd "$(dirname "$0")/.."
py="${PYTHON:-python3}"
unset CARGO_TARGET_DIR
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
bash -n ndm_desktop/boot.sh
"$py" -m unittest -v ndm_desktop.test_live ndm_desktop.test_view
cargo build --offline --locked --release --example ndm0
"$py" -m ndm_desktop.replay ndm_desktop/results
"$py" -m ndm_desktop.bounds ndm_desktop/results
"$py" -m ndm_desktop.handover ndm_desktop/results/handover.json
