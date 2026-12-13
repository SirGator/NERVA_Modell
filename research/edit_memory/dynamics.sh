#!/usr/bin/env bash
# Changing reliability and adaptation to the unknown rate of change.
set -euo pipefail
umask 077
if (( $# != 1 )); then
    echo "Aufruf  $0 NEUES_ZIEL" >&2
    exit 2
fi
root="$(cd "$(dirname "$0")/.." && pwd)"
export PYTHONPATH="$root" PYTHONSAFEPATH=1
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false
py="${PASSAGE_PYTHON:-python3}"
trace="$(realpath -e "${EDIT_TRACE:?edit_trace fehlt.}")"
mkdir "$1"
cd "$1"
sha256sum "$trace" "$root/examples/edit_trace.rs" "$root"/{edit_memory,document_memory,passage_memory}/*.py \
    "$root"/edit_memory/{SHIFT.md,ADAPT.md,dynamics.sh} >inputs.sha256
for study in shift adapt; do
    mkdir "$study"
    run=("$py" -B -m "edit_memory.$study")
    "${run[@]}" prepare "$study"
    sha256sum "$study"/*.npy >>inputs.sha256
    result="$study"
    if [[ "$study" == shift ]]; then
        result="$study/predictions.npy"
    fi
    "${run[@]}" run "$trace" "$study/streams.npy" "$result"
    sha256sum "$study/predictions.npy" >>blind.sha256
    if [[ "$study" == adapt ]]; then
        sha256sum "$study"/{weights,losses}.npy >>blind.sha256
    fi
    sha256sum --quiet -c inputs.sha256 blind.sha256
    "${run[@]}" evaluate "$study" "$study/report.json"
done
sha256sum --quiet -c inputs.sha256 blind.sha256
sha256sum inputs.sha256 blind.sha256 {shift,adapt}/report.json >SHA256SUMS
sha256sum --quiet -c SHA256SUMS
