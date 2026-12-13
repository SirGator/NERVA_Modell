#!/usr/bin/env bash
# Lokaler Laborbetrieb, ohne Tastenrückgabe.
set -euo pipefail
umask 077
cd_root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="$cd_root" PYTHONNOUSERSITE=1 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
: "${RING_BINARY:?Pfad zu recall_memory angeben}"
: "${RING_POLICY:?Pfad zu policy.json angeben}"
runner=(nice -n 14 /usr/bin/python3 -B -P -m working_memory.demo "$RING_BINARY" "$RING_POLICY" "$@")
for arg in "$@"; do
    case "$arg" in
        100000000|--zellen=100000000)
            exec systemd-run --user --scope -q -p MemoryMax=8G -p MemorySwapMax=0 -p CPUWeight=10 "${runner[@]}" ;;
    esac
done
exec "${runner[@]}"
