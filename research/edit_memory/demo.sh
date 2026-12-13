#!/usr/bin/env bash
# Lokales Lernen und Abrufen mit optionalen Quellen.
set -euo pipefail
umask 077
root="$(cd "$(dirname "$0")/.." && pwd)"
export PYTHONPATH="$root" PYTHONSAFEPATH=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false
exec "${PASSAGE_PYTHON:-python3}" -B -m edit_memory.ask \
    --model "${EDIT_MODEL:?Verzeichnis mit beiden Schaltungen und gelernter Regel fehlt.}" \
    --reader "${EDIT_READER:?Verzeichnis mit dem Quellenleser fehlt.}" \
    --representation "${PASSAGE_REPRESENTATION:?Sprachencoder fehlt.}" "$@"
