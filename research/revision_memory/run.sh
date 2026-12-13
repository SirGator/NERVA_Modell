#!/usr/bin/env bash
# Full CPU replay, starting from the previous frozen weights and raw SQuAD v2.
set -euo pipefail
umask 077
if [[ $# != 3 ]]; then
    echo "Usage: PYTHON=python3 NERVA_LAB=... bash $0 PREVIOUS_RESULTS SQUAD_DIR NEW_DIR" >&2
    exit 2
fi
root=$(cd "$(dirname "$0")/.." && pwd)
export PYTHONPATH="$root" PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=3 MKL_NUM_THREADS=3
python=${PYTHON:-python3}
bin=$(realpath -e "${NERVA_LAB:-$root/target/release/examples/fast_memory}")
old=$(realpath -e "$1")
raw=$(realpath -e "$2")
(cd "$old" && sha256sum --quiet -c SHA256SUMS)
mkdir -- "$3"
cd -- "$3"
mkdir data extract
run_module() {
    local module=$1
    shift
    "$python" -B -m "revision_memory.$module" "$@"
}
course() {
    local name=$1 source=$2
    shift 2
    local part
    mkdir "$name" "$name/tips" "$name/net" "$name/use" "$name/results"
    if [[ $name == paragraph ]]; then
        for part in second cal test; do
            run_module extract predict "$bin" data extract "$part" paragraph/tips
        done
    else
        run_module prior "$bin" "$old" "$name/tips" "$name"
    fi
    sha256sum "$name"/tips/*.gz >"$name/inputs.sha256"
    run_module course train "$bin" "$name" "$source" "$name/tips" "$name/net"
    sha256sum "$name"/net/*.json "$name"/net/*.gz >>"$name/inputs.sha256"
    for part in cal "$@"; do
        run_module course apply "$bin" "$source" "$name/tips" "$name/net" "$part" "$name/net"
    done
    sha256sum "$name"/net/*_reviews.json.gz >>"$name/inputs.sha256"
    run_module policy calibrate "$source" "$name/tips" "$name/net" "$name/use"
    sha256sum "$name/use/policy.json" >>"$name/inputs.sha256"
    for part; do
        run_module policy decide "$source" "$name/tips" "$name/net" "$name/use" "$part" "$name/use"
    done
    sha256sum "$name"/use/*.gz >>"$name/inputs.sha256"
    sha256sum -c --quiet "$name/inputs.sha256"
    if [[ $name == paragraph ]]; then
        run_module assessment review_passages data paragraph/tips paragraph/use "$raw" paragraph/results
    else
        for part; do
            run_module assessment review_sentences "$source" "$name/tips" "$name/use" "$part" "$name/results"
        done
    fi
}
passages() {
    run_module passages "$raw" data
    run_module extract train "$bin" data extract
    sha256sum data/* extract/* >passages.sha256
    course paragraph data test
}
passages >paragraph.log 2>&1 &
first=$!
course bank "$old/data" test gs >bank.log 2>&1 &
second=$!
course free "$old/free" test >free.log 2>&1 &
third=$!
status=0
for pid in "$first" "$second" "$third"; do
    wait "$pid" || status=1
done
if (( status )); then
    tail -n 8 bank.log free.log paragraph.log >&2
    exit 1
fi
sha256sum --quiet -c passages.sha256 */inputs.sha256
sha256sum data/* extract/* */*/*.json */*/*.gz *.sha256 */inputs.sha256 *.log >SHA256SUMS
