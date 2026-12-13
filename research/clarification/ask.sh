#!/usr/bin/env bash
# Use a private study output, including its frozen decision thresholds.
set -euo pipefail
umask 077
here="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="$here" PYTHONSAFEPATH=1 PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 MKL_NUM_THREADS=2
: "${NERVA_LAB:?Absoluten Pfad zum Programm fast_memory setzen.}"
: "${NERVA_DIALOG:?Ordner application des Versuchs setzen.}"
(cd "$NERVA_DIALOG" && sha256sum --quiet -c SHA256SUMS)
exec "${PYTHON:-python3}" -B -m clarification.ask "$@"
