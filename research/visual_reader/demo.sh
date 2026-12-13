#!/usr/bin/env bash
# Lokaler Seitenleser. Die Ausgabe enthält immer die eigene Bildfundstelle.
set -euo pipefail
umask 077
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
: "${VISUAL_BINARY:?Pfad zu visual_read angeben}"
: "${VISUAL_MODEL:?Verzeichnis mit best.pt und fit.json angeben}"
: "${VISUAL_PROJECTION:?Pfad zu projection.json angeben}"
: "${VISUAL_READER:?Verzeichnis der trainierten Fragenleser angeben}"
: "${PASSAGE_REPRESENTATION:?Pfad zu MiniLM und Tokenizer angeben}"
export PYTHONPATH="$root:$VISUAL_READER/research${VISUAL_DEPS:+:$VISUAL_DEPS}"
export PYTHONNOUSERSITE=1 PYTHONSAFEPATH=1 PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
export TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
exec nice -n 13 "${PASSAGE_PYTHON:-python3}" -B -m visual_reader.ask "$@"
