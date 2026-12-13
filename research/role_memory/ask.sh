#!/usr/bin/env bash
set -euo pipefail
umask 077
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONNOUSERSITE=1 PYTHONSAFEPATH=1 PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
export PYTHONPATH="$root"
: "${NERVA_LAB:?Absoluten Pfad zum Programm fast_memory setzen.}"
: "${NERVA_TASK:?Bitte NERVA_TASK auf den Modellordner setzen.}"
(cd "$NERVA_TASK" && sha256sum --quiet -c SHA256SUMS)
exec "${PYTHON:-python3}" -B -m role_memory.ask "$@"
