#!/usr/bin/env bash
# First stage, without access to the held-out answer keys in the span learners.
set -euo pipefail
umask 077
if [[ $# != 3 ]]; then
    echo "Usage: PYTHON=python3 NERVA_LAB=... bash $0 SECOND RAW NEW_DIR" >&2
    exit 2
fi
root=$(cd "$(dirname "$0")/.." && pwd)
export PYTHONPATH="$root" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2
python=${PYTHON:-python3}
bin=$(realpath -e "${NERVA_LAB:-$root/target/release/examples/fast_memory}")
old=$(realpath -e "$1")
raw=$(realpath -e "$2")
(cd "$old" && sha256sum --quiet -c SHA256SUMS)
mkdir "$3"
cd "$3"
mkdir data spans
"$python" -B -m quantity_memory.corpus "$raw" data >corpus.log 2>&1
jobs=()
for name in folds original adapted; do
    "$python" -B -m quantity_memory.spans "$bin" "$old" data "$name" spans \
        --workers "${FOLD_WORKERS:-1}" >"$name.log" 2>&1 &
    jobs+=("$!")
done
rc=0
for id in "${jobs[@]}"; do wait "$id" || rc=1; done
if (( rc )); then tail -n 10 ./*.log >&2; exit 1; fi
sha256sum data/* spans/* ./*.log >SHA256SUMS
