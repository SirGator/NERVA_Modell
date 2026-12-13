#!/usr/bin/env bash
# Single-language baseline and out-of-fold context for the second lesson.
set -euo pipefail
umask 077
if [[ $# != 3 || ( "$2" != de && "$2" != en ) ]]; then
    echo "monolingual.sh MTOP_ZIP {de|en} NEUER_ORDNER" >&2
    exit 2
fi
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
data="$(realpath -e -- "$1")"
bin="$(realpath -e -- "${NERVA_LAB:?Bitte den Pfad zu fast_memory setzen.}")"
test -x "$bin"
lang="$2"
mkdir -- "$3"
cd "$3"
export PYTHONNOUSERSITE=1 PYTHONSAFEPATH=1 PYTHONDONTWRITEBYTECODE=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 MKL_NUM_THREADS=3 PYTHONPATH="$root"
sha256sum "$data" "$bin" "$root"/{allocation,clarification,capability_lab,corroboration,role_memory,role_feedback,segment_memory,category_memory,continual_reader}/*.py \
    "$root/continual_reader/monolingual.sh" >inputs.sha256
mkdir words contexts readers
py=("${PYTHON:-python3}" -B -m continual_reader.monolingual)
"${py[@]}" groups "$bin" "$data" "$lang" words &
pid=$!
if ! "${py[@]}" intent "$bin" "$data" "$lang" contexts; then
    wait "$pid" || true
    exit 1
fi
wait "$pid"
sha256sum words/* contexts/* >first.sha256
"${py[@]}" reader "$bin" "$data" "$lang" contexts words readers
sha256sum ./*.sha256 words/* contexts/* readers/* >SHA256SUMS
sha256sum --quiet -c SHA256SUMS ./*.sha256
