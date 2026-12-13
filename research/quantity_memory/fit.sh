#!/usr/bin/env bash
# The new competition receives only the frozen proposals and training answers.
set -euo pipefail
umask 077
if [[ $# != 2 ]]; then
    echo "Usage: PYTHON=python3 NERVA_LAB=... bash $0 PROPOSALS NEW_DIR" >&2
    exit 2
fi
root=$(cd "$(dirname "$0")/.." && pwd)
export PYTHONPATH="$root" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2
python=${PYTHON:-python3}
bin=$(realpath -e "${NERVA_LAB:-$root/target/release/examples/fast_memory}")
src=$(realpath -e "$1")
(cd "$src" && sha256sum --quiet -c SHA256SUMS)
mkdir "$2"
cd "$2"
mkdir course net answers
stage() {
    local module=$1
    shift
    "$python" -B -m "quantity_memory.$module" "$@"
}
stage learn encode "$src/data" "$src/spans" "$src/spans" course \
    --workers "${ENCODE_WORKERS:-2}" >course.log 2>&1 || { tail -n 15 course.log >&2; exit 1; }
solve() {
    stage learn train "$bin" course "$1" net
    for part in contrast dev; do
        stage predict "$bin" "$src/data" "$src/spans" "$src/spans" net "$1" "$part" answers
    done
}
solve latent >latent.log 2>&1 &
first=$!
solve fixed >fixed.log 2>&1 &
second=$!
rc=0
for id in "$first" "$second"; do wait "$id" || rc=1; done
if (( rc )); then tail -n 12 ./*.log >&2; exit 1; fi
sha256sum course/* net/* answers/* ./*.log >SHA256SUMS
