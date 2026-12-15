#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
py="${PYTHON:-python3}"
unset CARGO_TARGET_DIR
export OPENBLAS_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
if [[ $# == 2 && $1 == --raw ]]; then
    cargo build --offline --locked --release --example sensory_field
elif [[ $# != 0 ]]; then
    echo "verify.sh [--raw EXISTING_CAPTURE_ROOT]" >&2
    exit 2
fi
"$py" -m selective_vm.verify "$@"
