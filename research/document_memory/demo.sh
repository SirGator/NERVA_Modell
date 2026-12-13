#!/usr/bin/env bash
# Relative Dokumentpfade werden im Arbeitsverzeichnis des Aufrufers aufgelöst.
set -euo pipefail
umask 077
root="$(cd "$(dirname "$0")/.." && pwd)"
: "${PASSAGE_BINARY:?Pfad zum gebauten fast_memory fehlt.}"
: "${PASSAGE_WEIGHTS:?Verzeichnis mit trainiertem Leser fehlt.}"
: "${PASSAGE_REPRESENTATION:?Verzeichnis mit MiniLM und Tokenizer fehlt.}"
: "${DOCUMENT_POLICY:?Pfad zur trainierten Quellenprüfung fehlt.}"
export PYTHONPATH="$root" PYTHONSAFEPATH=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 MKL_NUM_THREADS=3 TOKENIZERS_PARALLELISM=false
exec "${PASSAGE_PYTHON:-python3}" -B -m document_memory.ask \
    --binary "$PASSAGE_BINARY" --weights "$PASSAGE_WEIGHTS" \
    --config "$DOCUMENT_POLICY" --representation "$PASSAGE_REPRESENTATION" "$@"
