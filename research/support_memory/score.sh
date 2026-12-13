#!/usr/bin/env bash
# Evaluate previously frozen choices in a new directory.
set -euo pipefail
umask 077
if [[ $# != 8 ]]; then
    echo "Usage: bash $0 SECOND EXTRA SOURCES SQUAD RUN QWEN_SQUAD QWEN_REVIEWS NEW_DIR" >&2
    exit 2
fi
root=$(cd "$(dirname "$0")/.." && pwd)
export PYTHONPATH="$root" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
python=${PYTHON:-python3}
old=$(realpath -e "$1")
extra=$(realpath -e "$2")
src=$(realpath -e "$3")
squad=$(realpath -e "$4")
run=$(realpath -e "$5")
earlier=$(realpath -e "$6")
other=$(realpath -e "$7")
(cd "$run" && sha256sum --quiet -c SHA256SUMS)
mkdir "$8"
cd "$8"
mkdir grades
for name in old_values decisions regions joint; do ln -s "$run/$name" "$name"; done
grade_reader() {
    "$python" -B -m support_memory.assessment "$old" "$extra" "$run/data" old_values decisions "$1" decisions \
        "$src" "$squad" grades "${@:2}"
}
grade_reader wiki
grade_reader test --region regions --other "$earlier"
grade_reader reviews --region regions --other "$other"
"$python" -B -m support_memory.audit "$old" "$run/data" "$PWD" "$src" "$squad" "$other" "$earlier" "$PWD"
sha256sum grades/* *.json *.txt *.csv >SHA256SUMS
