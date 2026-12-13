#!/usr/bin/env bash
# Lokaler Aufruf mit zwei trainierten Lesern und festgelegter Abstimmung.
set -euo pipefail
umask 077
root="$(cd "$(dirname "$0")/.." && pwd)"
: "${PASSAGE_BINARY:?Pfad zum gebauten fast_memory fehlt.}"
: "${PASSAGE_WEIGHTS:?Verzeichnis mit trainiertem Leser fehlt.}"
: "${PASSAGE_REPRESENTATION:?Verzeichnis mit MiniLM und Tokenizer fehlt.}"
: "${DOCUMENT_POLICY:?Pfad zur trainierten Quellenprüfung fehlt.}"
: "${CONTEXT_BINARY:?Pfad zum gebauten context_read fehlt.}"
: "${CONTEXT_LEARNED:?Verzeichnis mit zweitem Leser fehlt.}"
: "${CONTEXT_DECISION:?Pfad zur Auswahlregel fehlt.}"
export PYTHONPATH="$root" PYTHONSAFEPATH=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 MKL_NUM_THREADS=3 TOKENIZERS_PARALLELISM=false
exec "${PASSAGE_PYTHON:-python3}" -B -m context_memory.ask \
    --model "$CONTEXT_BINARY" --original "$PASSAGE_BINARY" --weights "$PASSAGE_WEIGHTS" \
    --learned "$CONTEXT_LEARNED" --policy "$DOCUMENT_POLICY" --decision "$CONTEXT_DECISION" \
    --representation "$PASSAGE_REPRESENTATION" "$@"
