#!/usr/bin/env bash
# Offline nach dem Bau des Forschungsbeispiels. Das Ziel muss neu sein.
set -euo pipefail
umask 077
if [[ $# != 2 ]]; then
    echo "Aufruf  $0 FAST_MEMORY NEUES_ZIEL" >&2
    exit 2
fi
root="$(cd "$(dirname "$0")/.." && pwd)"
export PYTHONPATH="$root" PYTHONSAFEPATH=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1
export PASSAGE_BINARY="$(realpath -e "$1")"
py="${NERVA_PYTHON:-python3}"
mkdir "$2"
out="$(cd "$2" && pwd)"
cd "$out"
sha256sum "$PASSAGE_BINARY" "$root"/plastic_memory/*.{py,sh,md} >inputs.sha256
"$py" -B -m unittest -q plastic_memory.test_plastic
for study in experiment specialization transfer focus noise exploration; do
    mkdir -p "$study"/{raw,report.part}
    if [[ "$study" == experiment ]]; then
        "$py" -B -m plastic_memory.experiment "$PASSAGE_BINARY" "$study/raw" >"$study/run.log"
        "$py" -B -m plastic_memory.score "$study/raw" "$study/report.part" >>"$study/run.log"
    else
        "$py" -B -m "plastic_memory.$study" "$PASSAGE_BINARY" "$study/raw" "$study/report.part" >"$study/run.log"
    fi
    sha256sum --quiet -c inputs.sha256
    mv "$study/report.part" "$study/report"
    sha256sum "$study"/raw/*.json "$study"/report/*.json "$study/run.log" >"$study.sha256"
    printf 'Geprüft  %s\n' "$study/report/report.json"
done
sha256sum *.sha256 >SHA256SUMS
