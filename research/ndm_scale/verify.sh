#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
cargo test --locked --offline --jobs 2 --example ndm_scale
python3 -m unittest ndm_scale.test_metrics
case "${1:-}" in
    "") python3 -m ndm_scale.audit ;;
    --contacts) nice -n 10 python3 -m ndm_scale.audit --contacts ;;
    --full)
        out=$(mktemp -d)
        echo "Replay in $out"
        cargo build --locked --offline --jobs 2 --release --example ndm_scale
        for stage in ladder controls repeat; do
            python3 -m ndm_scale.study "$out" "$stage"
        done
        python3 -m ndm_scale.follow "$out"
        nice -n 10 python3 -m ndm_scale.audit --contacts --replay "$out"
        ;;
    *) echo "Use --contacts, --full or no arguments" >&2; exit 2 ;;
esac
